"""Generate summary workbooks and individual reports for each graded exam."""
import math
import os
import re
import shutil
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .i18n import t

MASTER_WORKBOOK_NAME = "Resultados_CorrecTest.xlsx"
NAVY = "1F3864"
LIGHT = "D9E2F3"
GREY = "F2F2F2"
GREEN_FILL = "C6EFCE"
GREEN_FONT = "006100"
RED_FILL = "FFC7CE"
RED_FONT = "9C0006"
ORANGE_FILL = "FFEB9C"
ORANGE_FONT = "9C5700"
BLUE_FILL = "DDEBF7"
BLUE_FONT = "1F4E79"

_SIDE = Side(style="thin", color="BFBFBF")
BORDER = Border(left=_SIDE, right=_SIDE, top=_SIDE, bottom=_SIDE)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)

STATUSES = {
    "ok": "Corregida",
    "pendiente": "Pendiente de revisión",
    "sin_clave": "Sin respuestas correctas",
}

WEIGHTINGS = ("igual", "preguntas", "manual")
_PAGE_SUFFIX = re.compile(r"^(.*)#(\d+)$", re.S)


def normalize_weighting(cfg, exams):
    """Validate the final-grade weighting and return (mode, {code: weight})."""
    cfg = cfg or {}
    mode = str(cfg.get("ponderacion") or "igual").strip().lower()
    if mode not in WEIGHTINGS:
        raise ValueError(t("La ponderación de la nota final debe ser «igual», «preguntas» "
                           "o «manual»."))
    weights = {}
    if mode == "manual":
        raw = cfg.get("pesos") or {}
        if not isinstance(raw, dict):
            raise ValueError(t("Los pesos personalizados deben ser una tabla código = peso."))
        for code in raw:
            if code not in exams:
                raise ValueError(t("El peso de {codigo} no corresponde a ningún examen configurado.",
                                   codigo=code or t("sin preparar")))
        for code in exams:
            value = raw.get(code, 1.0)
            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ValueError(t("El peso de {codigo} debe ser un número.",
                                   codigo=code or t("sin preparar"))) from None
            if not math.isfinite(value):
                raise ValueError(t("El peso de {codigo} no es un número válido.",
                                   codigo=code or t("sin preparar")))
            if value < 0:
                raise ValueError(t("El peso de {codigo} no puede ser negativo.",
                                   codigo=code or t("sin preparar")))
            weights[code] = value
        if weights and sum(weights.values()) <= 0:
            raise ValueError(t("Los pesos personalizados deben sumar más de cero."))
    return mode, weights


def exam_weight(code, info, mode, weights):
    if mode == "igual":
        return 1.0
    if mode == "preguntas":
        try:
            return max(0.0, float(info.get("items") or 0))
        except (TypeError, ValueError):
            return 0.0
    return float(weights.get(code, 1.0))


def student_final_grade(values, codes, exams, cfg):
    """Weighted final grade using the student's available numeric grades."""
    mode, weights = normalize_weighting(cfg, exams)
    total = weight = 0.0
    for code in codes:
        value = values.get(code)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        info = (exams or {}).get(code, {})
        current_weight = exam_weight(code, info, mode, weights)
        if current_weight <= 0:
            continue
        total += float(value) * current_weight
        weight += current_weight
    return round(total / weight, 2) if weight > 0 else ""


def weighting_description(data):
    cfg = data.get("config") or {}
    exams = data.get("examenes") or {}
    mode, weights = normalize_weighting(cfg, exams)
    if mode == "igual":
        return t("La nota final es la media aritmética de las notas disponibles del alumno "
                 "(igual peso para cada examen; si solo hay uno, coincide con esa nota).")
    if mode == "preguntas":
        return t("La nota final es la media ponderada por el número total de preguntas de cada "
                 "examen (solo se incluyen las notas disponibles).")
    detail = ", ".join(f"{code or t('sin preparar')}: {weights.get(code, 1.0):g}"
                       for code in sorted(exams))
    return t("La nota final es la media ponderada con pesos personalizados "
             "({detalle}); solo se incluyen las notas disponibles.", detalle=detail)


_RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL",
                   *{f"COM{i}" for i in range(1, 10)}, *{f"LPT{i}" for i in range(1, 10)}}


def _sanitize(text):
    clean = "".join(char if char.isalnum() or char in "-_." else "_" for char in str(text)).strip("._")
    if not clean:
        return "examen"
    if clean.split(".", 1)[0].upper() in _RESERVED_NAMES:
        clean = f"examen_{clean}"
    return clean


def _literal(value):
    """Write manually entered texts as literals, never as formulas."""
    if isinstance(value, str) and value.lstrip()[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def _document_stem(ident):
    match = _PAGE_SUFFIX.match(str(ident or ""))
    document = match.group(1) if match else str(ident or "")
    return Path(document).stem


def individual_names(sheets):
    """File name per sheet: DNI if known; if repeated, disambiguate."""
    bases = []
    for sheet in sheets:
        dni = (sheet.get("dni") or "").strip().upper()
        if dni:
            base = _sanitize(dni)
        else:
            base = "sin_dni_" + _sanitize(_document_stem(sheet.get("hoja", "examen")))
        bases.append(base)
    counts = Counter(bases)
    used, names = set(), []
    for sheet, base in zip(sheets, bases):
        name = base
        if counts[base] > 1 and sheet.get("codigo"):
            name = f"{base}_{_sanitize(sheet['codigo'])}"
        number = 2
        while name.lower() in used:
            name = f"{name}_{number}"
            number += 1
        used.add(name.lower())
        names.append(name)
    return names


def block_folder(sheet, exams):
    """Output folder by block: models of the same block go together."""
    code = sheet.get("codigo", "")
    info = exams.get(code, {}) or {}
    if "bloque" in info:
        block = info["bloque"]
    else:
        block = int(code[1:]) if code and code[1:].isdigit() else None
    return f"bloque_{int(block)}" if block is not None else "sin_bloque"


def _exam_label(code, info):
    if not code:
        return t("Sin preparar")
    parts = []
    if info.get("modelo"):
        parts.append(t("Modelo {modelo}", modelo=info["modelo"]))
    if info.get("bloque") is not None:
        parts.append(t("Bloque {bloque}", bloque=info["bloque"]))
    return f"{code} ({', '.join(parts)})" if parts else code


def _title(worksheet, text, columns, row=1):
    worksheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=columns)
    cell = worksheet.cell(row, 1, _literal(text))
    cell.font = Font(bold=True, size=14, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor=NAVY)
    cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    worksheet.row_dimensions[row].height = 28


def _paint_header(worksheet, row, values):
    for column, value in enumerate(values, 1):
        cell = worksheet.cell(row, column, value)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = CENTER
        cell.border = BORDER


def _item_result(answer, key, index):
    if answer is None:
        return "Revisar"
    if key is None:
        return "Sin respuestas correctas"
    expected = key[index] if index < len(key) else "?"
    if expected == "-":
        return "Anulada"
    if answer == "":
        return "Blanco"
    return "Acierto" if answer == expected else "Fallo"


def _result_colors(result):
    return {
        "Acierto": (GREEN_FILL, GREEN_FONT),
        "Fallo": (RED_FILL, RED_FONT),
        "Blanco": (GREY, "595959"),
        "Anulada": (GREY, "595959"),
        "Revisar": (ORANGE_FILL, ORANGE_FONT),
        "Sin respuestas correctas": (BLUE_FILL, BLUE_FONT),
    }.get(result, (None, None))


def _add_image_sheet(workbook, sheet, image):
    image_sheet = workbook.create_sheet(t("Imagen corregida"))
    image_sheet.sheet_view.showGridLines = False
    image_sheet.sheet_view.zoomScale = 70
    _title(image_sheet, t("Imagen corregida — {hoja}", hoja=sheet.get("hoja", "")), 8)
    if image is not None and Path(image).is_file():
        try:
            picture = XLImage(str(image))
            max_width = 800
            if picture.width and picture.width > max_width:
                picture.height = int(picture.height * max_width / picture.width)
                picture.width = max_width
            image_sheet.add_image(picture, "A3")
        except Exception as exc:
            image_sheet["A3"] = _literal(t("No se pudo incrustar la imagen: {error}", error=exc))
    else:
        image_sheet["A3"] = t("No hay imagen de control disponible para esta hoja.")


def _save_workbook_atomic(workbook, target):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=".ct-", suffix=".xlsx", dir=str(target.parent))
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        workbook.save(temporary)
        os.replace(temporary, target)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _incidence_text(incidence):
    reason = str(incidence.get("motivo", ""))
    if incidence.get("codigo") == "dni_repetido" and incidence.get("documentos"):
        reason += ": " + ", ".join(incidence["documentos"])
    elif incidence.get("valor"):
        reason += ": " + str(incidence["valor"])
    return reason


def _write_individual(path, sheet, data, image=None):
    cfg = data["config"]
    info = data["examenes"].get(sheet.get("codigo", ""), {})
    key = sheet.get("clave")
    status = sheet.get("estado", "")
    answers = sheet.get("respuestas", [])

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = t("Resumen")
    worksheet.sheet_view.showGridLines = False
    _title(worksheet, t("Corrección de examen — {hoja}", hoja=sheet.get("hoja", "")), 2)
    rows = [
        (t("Archivo"), _literal(sheet.get("hoja", ""))),
        (t("Examen"), _exam_label(sheet.get("codigo", ""), info)),
    ]
    if info.get("asignatura"):
        rows.append((t("Asignatura"), _literal(info["asignatura"])))
    if info.get("convocatoria"):
        rows.append((t("Fecha o convocatoria"), _literal(info["convocatoria"])))
    rows += [
        ("DNI", _literal(sheet.get("dni") or t("No detectado"))),
        (t("Estado"), t(STATUSES.get(status, status))),
    ]
    if status == "ok":
        rows += [
            (t("Aciertos"), sheet.get("aciertos")),
            (t("Fallos"), sheet.get("fallos")),
            (t("Blancos"), sheet.get("blancos")),
            (t("Nota (sobre {max})", max=f"{cfg['nota_sobre']:g}"), sheet.get("nota")),
            (t("Puntuación"), t("acierto {acierto:+g} · fallo {fallo:g} · blanco {blanco:g}",
                                acierto=cfg["acierto"], fallo=cfg["fallo"], blanco=cfg["blanco"])),
        ]
    else:
        rows += [
            (t("Aciertos"), "—"),
            (t("Fallos"), "—"),
            (t("Blancos"), "—"),
            (t("Nota (sobre {max})", max=f"{cfg['nota_sobre']:g}"), "—"),
        ]
    for incidence in sheet.get("incidencias", []):
        rows.append((t("Incidencia"), _literal(_incidence_text(incidence))))
    doubts = sheet.get("dudas") or []
    if status == "pendiente" and doubts:
        rows.append((t("Observaciones"),
                     t("Preguntas por revisar: {dudas}", dudas=", ".join(map(str, doubts)))))
    elif status == "sin_clave":
        rows.append((t("Observaciones"),
                     t("Sin respuestas correctas: solo se han leído las respuestas.")))
    elif status == "ok" and any(answer is None for answer in answers):
        rows.append((t("Observaciones"), t("Hay respuestas pendientes de revisión.")))
    row = 3
    for name, value in rows:
        label_cell = worksheet.cell(row, 1, name)
        label_cell.font = Font(bold=True)
        label_cell.fill = PatternFill("solid", fgColor=LIGHT)
        label_cell.border = BORDER
        label_cell.alignment = LEFT
        value_cell = worksheet.cell(row, 2, value)
        value_cell.border = BORDER
        value_cell.alignment = LEFT
        if isinstance(value, float):
            value_cell.number_format = "0.00"
        row += 1
    worksheet.column_dimensions["A"].width = 30
    worksheet.column_dimensions["B"].width = 62

    answers_sheet = workbook.create_sheet(t("Respuestas"))
    answers_sheet.sheet_view.showGridLines = False
    _title(answers_sheet, t("Respuestas — {hoja}", hoja=sheet.get("hoja", "")), 4)
    _paint_header(answers_sheet, 3, [t("Pregunta"), t("Respuesta"), t("Correcta"), t("Resultado")])
    for index, answer in enumerate(answers, 1):
        if answer is None:
            answer_text = "?"
        elif answer == "":
            answer_text = "—"
        else:
            answer_text = answer
        if key is None:
            correct = "—"
        elif index - 1 < len(key):
            correct = t("Anulada") if key[index - 1] == "-" else key[index - 1]
        else:
            correct = "?"
        result = _item_result(answer, key, index - 1)
        row = 3 + index
        values = [index, answer_text, correct, t(result)]
        for column, value in enumerate(values, 1):
            cell = answers_sheet.cell(row, column, value)
            cell.border = BORDER
            cell.alignment = CENTER
        answers_sheet.cell(row, 2).font = Font(bold=True)
        fill, font = _result_colors(result)
        if fill and result not in ("Sin respuestas correctas",):
            answers_sheet.cell(row, 2).fill = PatternFill("solid", fgColor=fill)
            answers_sheet.cell(row, 2).font = Font(bold=True, color=font)
            answers_sheet.cell(row, 4).fill = PatternFill("solid", fgColor=fill)
            answers_sheet.cell(row, 4).font = Font(color=font)
        elif fill:
            answers_sheet.cell(row, 4).fill = PatternFill("solid", fgColor=fill)
            answers_sheet.cell(row, 4).font = Font(color=font)
    answers_sheet.column_dimensions["A"].width = 11
    answers_sheet.column_dimensions["B"].width = 13
    answers_sheet.column_dimensions["C"].width = 13
    answers_sheet.column_dimensions["D"].width = 14
    answers_sheet.freeze_panes = "A4"

    _add_image_sheet(workbook, sheet, image)
    _save_workbook_atomic(workbook, path)


def _kr20(ok):
    """Return KR-20 reliability rounded to two decimals for a binary matrix, or None."""
    matrix = np.asarray(ok, dtype=float)
    if matrix.ndim != 2:
        return None
    n_sheets, n_items = matrix.shape
    if n_sheets < 2 or n_items < 2:
        return None
    total = matrix.sum(axis=1)
    total_variance = float(total.var())
    if total_variance <= 0:
        return None
    p = matrix.mean(axis=0)
    sum_pq = float((p * (1 - p)).sum())
    reliability = (n_items / (n_items - 1)) * (1 - sum_pq / total_variance)
    return round(float(reliability), 2)


def _write_items_sheet(workbook, data):
    cfg = data["config"]
    sheets = data["hojas"]
    exams = data["examenes"]
    worksheet = workbook.create_sheet(t("Análisis de ítems"))
    worksheet.sheet_view.showGridLines = False
    matrices = {}
    for sheet in sheets:
        if sheet.get("estado") == "ok" and not any(
                incidence.get("bloqueante") for incidence in sheet.get("incidencias", [])):
            matrices.setdefault(sheet.get("codigo", ""), []).append(sheet.get("respuestas", []))
    options = [option for option in "ABCDE"
               if any(option in (info.get("opciones") or cfg.get("opciones", "ABCD"))
                      for info in exams.values())]
    if not options:
        options = list(cfg.get("opciones", "ABCD"))
    header = [t("Examen"), t("Pregunta"), t("Respuestas correctas"),
              t("Dificultad (% aciertos)"), t("Discriminación"), *options,
              t("En blanco"), t("Avisos")]
    _title(worksheet, t("Análisis de ítems"), len(header))
    worksheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(header))
    worksheet.cell(2, 1, t("Dificultad = porcentaje de aciertos. Discriminación = correlación entre acertar "
                           "esta pregunta y acertar el resto. Avisos: discriminación baja (< 0,20) y "
                           "distractores sin elecciones. Fiabilidad = KR-20 por examen. Solo se incluyen "
                           "exámenes con respuestas correctas y sin respuestas pendientes.")).alignment = LEFT
    _paint_header(worksheet, 4, header)
    row = 5
    reliabilities = []
    for code in sorted(matrices):
        matrix = matrices[code]
        if not matrix:
            continue
        info = exams.get(code, {})
        key = info.get("clave_texto") or ("".join(info.get("clave") or []))
        if not key:
            continue
        valid = [index for index, expected in enumerate(key) if expected != "-"]
        if not valid:
            continue
        exam_options = info.get("opciones") or cfg.get("opciones", "ABCD")
        ok = np.array([[row_data[index] == key[index] for index in valid]
                       for row_data in matrix], dtype=float)
        total = ok.sum(axis=1)
        for position, index in enumerate(valid):
            rest = total - ok[:, position]
            discrimination_value = None
            discrimination = ""
            if ok[:, position].std() > 0 and rest.std() > 0:
                discrimination_value = float(np.corrcoef(ok[:, position], rest)[0, 1])
                discrimination = round(discrimination_value, 2)
            column = [row_data[index] for row_data in matrix]
            warnings = []
            if discrimination_value is not None and discrimination_value < 0.20:
                warnings.append(t("Discriminación baja (< 0,20)"))
            unchosen = [option for option in exam_options
                        if option != key[index] and column.count(option) == 0]
            if unchosen:
                template_key = ("Distractor sin elecciones: {opciones}" if len(unchosen) == 1
                                else "Distractores sin elecciones: {opciones}")
                warnings.append(t(template_key, opciones=", ".join(unchosen)))
            values = [code or "", index + 1, key[index],
                      round(float(ok[:, position].mean() * 100), 1), discrimination,
                      *(column.count(option) for option in options), column.count(""),
                      "; ".join(warnings)]
            for column_index, value in enumerate(values, 1):
                cell = worksheet.cell(row, column_index, value)
                cell.border = BORDER
                cell.alignment = LEFT if column_index in (1, len(header)) else CENTER
                if column_index == 4:
                    cell.number_format = "0.0"
            row += 1
        reliabilities.append((code or "", len(matrix), len(valid), _kr20(ok)))
    if row == 5:
        worksheet.cell(5, 1, t("No hay exámenes corregidos con respuestas correctas para analizar ítems."))
    else:
        row += 1
        worksheet.cell(row, 1, t("Fiabilidad por examen (KR-20)")).font = Font(bold=True, color=NAVY)
        worksheet.cell(row, 1).alignment = LEFT
        row += 1
        _paint_header(worksheet, row, [t("Examen"), t("Hojas evaluadas"), t("Ítems válidos"),
                                       t("Fiabilidad (KR-20)")])
        row += 1
        for code, n_sheets, n_items, reliability in reliabilities:
            values = [code, n_sheets, n_items,
                      reliability if reliability is not None else t("No calculable")]
            for column_index, value in enumerate(values, 1):
                cell = worksheet.cell(row, column_index, value)
                cell.border = BORDER
                cell.alignment = LEFT if column_index == 1 else CENTER
                if reliability is not None and column_index == 4:
                    cell.number_format = "0.00"
            row += 1
        worksheet.cell(row + 1, 1, t("La fiabilidad KR-20 usa la varianza poblacional de las puntuaciones "
                                     "totales y solo se calcula con al menos 2 ítems y 2 hojas con varianza "
                                     "no nula.")).alignment = LEFT
    worksheet.column_dimensions["A"].width = 14
    worksheet.column_dimensions["B"].width = 10
    worksheet.column_dimensions["C"].width = 8
    worksheet.column_dimensions["D"].width = 23
    worksheet.column_dimensions["E"].width = 14
    for index in range(6, 6 + len(options) + 1):
        worksheet.column_dimensions[get_column_letter(index)].width = 8
    worksheet.column_dimensions[get_column_letter(7 + len(options))].width = 42
    worksheet.freeze_panes = "A5"


def _write_summary(path, data, destinations):
    cfg = data["config"]
    sheets = data["hojas"]
    exams = data["examenes"]
    workbook = Workbook()

    # ---------- Summary ----------
    worksheet = workbook.active
    worksheet.title = t("Resumen")
    worksheet.sheet_view.showGridLines = False
    headers = [t("Hoja"), t("Examen"), "DNI", t("Aciertos"), t("Fallos"), t("Blancos"),
               t("Nota"), t("Estado"), t("Incidencias"), t("Informe individual")]
    _title(worksheet, t("Corrección de exámenes — resumen"), len(headers))
    worksheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    worksheet.cell(2, 1, t("Entrada: {entrada}  ·  acierto {acierto:+g} · fallo {fallo:g} · "
                           "blanco {blanco:g} · nota sobre {nota_sobre:g}  ·  la imagen corregida está "
                           "en la hoja «Imagen corregida» de cada informe individual.",
                           entrada=data.get("entrada", ""), acierto=cfg["acierto"],
                           fallo=cfg["fallo"], blanco=cfg["blanco"],
                           nota_sobre=cfg["nota_sobre"])).alignment = LEFT
    _paint_header(worksheet, 4, headers)
    for row_index, (sheet, destination) in enumerate(zip(sheets, destinations), 5):
        status = sheet.get("estado", "")
        ok = status == "ok"
        info = exams.get(sheet.get("codigo", ""), {})
        if isinstance(destination, (tuple, list)):
            relative_xlsx = destination[0]
        else:
            relative_xlsx = destination if str(destination).startswith("examenes/") \
                else f"examenes/{destination}.xlsx"
        incidence_text = "; ".join(_incidence_text(incidence)
                                   for incidence in sheet.get("incidencias", []))
        row_values = [
            _literal(sheet.get("hoja", "")),
            _exam_label(sheet.get("codigo", ""), info),
            _literal(sheet.get("dni") or t("Sin DNI")),
            sheet.get("aciertos") if ok else "",
            sheet.get("fallos") if ok else "",
            sheet.get("blancos") if ok else "",
            sheet.get("nota") if ok else "",
            t(STATUSES.get(status, status)),
            _literal(incidence_text),
            relative_xlsx,
        ]
        for column, value in enumerate(row_values, 1):
            cell = worksheet.cell(row_index, column, value)
            cell.border = BORDER
            cell.alignment = CENTER if column in (2, 3, 4, 5, 6, 7, 8) else LEFT
            if column == 7 and ok:
                cell.number_format = "0.00"
        status_cell = worksheet.cell(row_index, 8)
        fill, font = {"ok": (GREEN_FILL, GREEN_FONT), "pendiente": (ORANGE_FILL, ORANGE_FONT),
                      "sin_clave": (BLUE_FILL, BLUE_FONT)}.get(status, (None, None))
        if fill:
            status_cell.fill = PatternFill("solid", fgColor=fill)
            status_cell.font = Font(color=font, bold=True)
        link_cell = worksheet.cell(row_index, 10)
        link_cell.hyperlink = link_cell.value
        link_cell.font = Font(color="0563C1", underline="single")
    widths = [24, 28, 13, 10, 10, 10, 9, 24, 44, 48]
    for index, width in enumerate(widths, 1):
        worksheet.column_dimensions[get_column_letter(index)].width = width
    worksheet.freeze_panes = "A5"
    worksheet.auto_filter.ref = f"A4:J{max(4, 4 + len(sheets))}"

    # ---------- Students / final grades ----------
    student_sheet = workbook.create_sheet(t("Alumnos"))
    student_sheet.sheet_view.showGridLines = False
    codes = sorted({sheet.get("codigo", "") for sheet in sheets})
    labels = []
    for code in codes:
        info = exams.get(code, {})
        label = _exam_label(code, info)
        labels.append(t("Nota {etiqueta}", etiqueta=label) if code else t("Nota"))
    student_headers = ["DNI", *labels, t("Nota final")]
    _title(student_sheet, t("Notas finales por alumno"), len(student_headers))
    student_sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(student_headers))
    student_sheet.cell(2, 1, weighting_description(data))
    _paint_header(student_sheet, 4, student_headers)

    students = {}
    repeated_by_dni = {}
    for sheet in sheets:
        dni = (sheet.get("dni") or "").strip().upper()
        if not dni:
            continue
        if any(incidence.get("codigo") == "dni_repetido" for incidence in sheet.get("incidencias", [])):
            repeated_by_dni.setdefault(dni, set()).add(sheet.get("codigo", ""))
    for sheet in sheets:
        dni = (sheet.get("dni") or "").strip().upper()
        if not dni:
            continue
        code = sheet.get("codigo", "")
        status = sheet.get("estado", "")
        if code in repeated_by_dni.get(dni, set()):
            value = "REPETIDO"
        elif any(incidence.get("bloqueante") for incidence in sheet.get("incidencias", [])):
            value = "Pendiente"
        elif status == "ok":
            value = sheet.get("nota")
        elif status == "pendiente":
            value = "Pendiente"
        else:
            value = "Sin respuestas correctas"
        record = students.setdefault(dni, {})
        if code in record:
            record[code] = "REPETIDO"
        else:
            record[code] = value
    row = 5
    for dni in sorted(students):
        student_row = students[dni]
        final = student_final_grade(student_row, codes, exams, cfg)
        dni_cell = student_sheet.cell(row, 1, _literal(dni))
        dni_cell.border = BORDER
        dni_cell.alignment = CENTER
        dni_cell.font = Font(bold=True)
        for column, code in enumerate(codes, 2):
            value = student_row.get(code, "")
            cell = student_sheet.cell(row, column, t(value) if isinstance(value, str) and value else value)
            cell.border = BORDER
            cell.alignment = CENTER
            if isinstance(value, (int, float)):
                cell.number_format = "0.00"
            elif value == "REPETIDO":
                cell.fill = PatternFill("solid", fgColor=RED_FILL)
                cell.font = Font(color=RED_FONT, bold=True)
        final_cell = student_sheet.cell(row, len(codes) + 2, final)
        final_cell.border = BORDER
        final_cell.alignment = CENTER
        final_cell.font = Font(bold=True)
        if isinstance(final, (int, float)):
            final_cell.number_format = "0.00"
        row += 1
    student_sheet.column_dimensions["A"].width = 16
    for index in range(2, len(student_headers) + 1):
        student_sheet.column_dimensions[get_column_letter(index)].width = 26
    if row > 5:
        student_sheet.freeze_panes = "B5"

    # ---------- Answers ----------
    answer_sheet = workbook.create_sheet(t("Respuestas"))
    answer_sheet.sheet_view.showGridLines = False
    max_items = max((len(sheet.get("respuestas", [])) for sheet in sheets),
                    default=max((info.get("items", 0) for info in exams.values()), default=0))
    answer_headers = [t("Hoja"), t("Examen"), "DNI", *range(1, max_items + 1)]
    _title(answer_sheet, t("Respuestas leídas por examen"), len(answer_headers))
    _paint_header(answer_sheet, 3, answer_headers)
    for row_index, sheet in enumerate(sheets, 4):
        answers = sheet.get("respuestas", [])
        cells = [_literal(sheet.get("hoja", "")), sheet.get("codigo", ""),
                 _literal(sheet.get("dni") or "")]
        for index in range(max_items):
            if index >= len(answers):
                cells.append("")
            elif answers[index] is None:
                cells.append("?")
            elif answers[index] == "":
                cells.append("—")
            else:
                cells.append(answers[index])
        for column, value in enumerate(cells, 1):
            cell = answer_sheet.cell(row_index, column, value)
            cell.border = BORDER
            cell.alignment = CENTER if column >= 2 else LEFT
            if value == "?":
                cell.fill = PatternFill("solid", fgColor=ORANGE_FILL)
                cell.font = Font(color=ORANGE_FONT, bold=True)
    answer_sheet.column_dimensions["A"].width = 24
    answer_sheet.column_dimensions["B"].width = 10
    answer_sheet.column_dimensions["C"].width = 14
    for index in range(4, 4 + max_items):
        answer_sheet.column_dimensions[get_column_letter(index)].width = 4.5
    answer_sheet.freeze_panes = "D4"

    # ---------- Item analysis ----------
    _write_items_sheet(workbook, data)

    # ---------- Incidents ----------
    incident_sheet = workbook.create_sheet(t("Incidencias"))
    incident_sheet.sheet_view.showGridLines = False
    _title(incident_sheet, t("Incidencias de la corrección"), 3)
    _paint_header(incident_sheet, 3, [t("Hoja"), t("Campo"), t("Motivo")])
    row = 4
    seen = set()

    def add_incident(sheet_name, field, reason, fill_color, font_color=None):
        nonlocal row
        key = (str(sheet_name), str(field), str(reason))
        if key in seen:
            return
        seen.add(key)
        values = [_literal(sheet_name), field, _literal(reason)]
        for column, value in enumerate(values, 1):
            cell = incident_sheet.cell(row, column, value)
            cell.border = BORDER
            cell.alignment = LEFT if column != 2 else CENTER
            cell.fill = PatternFill("solid", fgColor=fill_color)
            if font_color:
                cell.font = Font(color=font_color)
        row += 1

    for item in data.get("pendientes", []):
        field = "DNI" if item.get("campo") == "dni" else t("Pregunta {n}", n=item.get("campo"))
        add_incident(item.get("hoja", ""), field, item.get("motivo", ""), ORANGE_FILL, ORANGE_FONT)
    for sheet in sheets:
        for incidence in sheet.get("incidencias", []):
            field_name = str(incidence.get("campo", ""))
            if field_name == "dni":
                field = "DNI"
            elif field_name.isdigit():
                field = t("Pregunta {n}", n=field_name)
            else:
                field = t("Examen")
            add_incident(sheet.get("hoja", ""), field, _incidence_text(incidence),
                         ORANGE_FILL, ORANGE_FONT)
    for error in data.get("errores", []):
        add_incident(error.get("hoja", ""), t("Hoja"), error.get("error", ""), RED_FILL, RED_FONT)
    incident_sheet.column_dimensions["A"].width = 28
    incident_sheet.column_dimensions["B"].width = 14
    incident_sheet.column_dimensions["C"].width = 70
    if row == 4:
        incident_sheet.cell(4, 1, t("Sin incidencias"))

    _save_workbook_atomic(workbook, path)


def student_table(data):
    """Return (headers, rows) with grades per DNI and the mean final grade."""
    sheets = data.get("hojas", [])
    codes = sorted({sheet.get("codigo", "") for sheet in sheets})
    headers = ["DNI", *[code or t("Sin preparar") for code in codes], t("Nota final")]
    students = {}
    repeated_by_dni = {}
    counts = {}
    for sheet in sheets:
        dni = (sheet.get("dni") or "").strip().upper()
        if not dni:
            continue
        code = sheet.get("codigo", "")
        if any(incidence.get("codigo") == "dni_repetido" for incidence in sheet.get("incidencias", [])):
            repeated_by_dni.setdefault(dni, set()).add(code)
        counts[(dni, code)] = counts.get((dni, code), 0) + 1
    for (dni, code), count in counts.items():
        if count > 1:
            repeated_by_dni.setdefault(dni, set()).add(code)
    for sheet in sheets:
        dni = (sheet.get("dni") or "").strip().upper()
        if not dni:
            continue
        code = sheet.get("codigo", "")
        status = sheet.get("estado", "")
        if code in repeated_by_dni.get(dni, set()):
            value = "REPETIDO"
        elif any(incidence.get("bloqueante") for incidence in sheet.get("incidencias", [])):
            value = "Pendiente"
        elif status == "ok":
            value = sheet.get("nota")
        elif status == "pendiente":
            value = "Pendiente"
        else:
            value = "Sin respuestas correctas"
        record = students.setdefault(dni, {})
        record[code] = value
    rows = []
    exams = data.get("examenes") or {}
    cfg = data.get("config") or {}
    for dni in sorted(students):
        values = [students[dni].get(code, "") for code in codes]
        values = [t(value) if isinstance(value, str) and value else value for value in values]
        final = student_final_grade(students[dni], codes, exams, cfg)
        rows.append([dni, *values, final])
    return headers, rows


def export_results(output, data):
    """Write the master workbook and examenes/<block>/ with one workbook per sheet.

    All tabular information goes into Resultados_CorrecTest.xlsx; no standalone CSVs are generated.
    Models of the same block share a folder; duplicate DNIs are disambiguated within each block.
    """
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    # Clean generated files from older versions (standalone CSVs and resumen.xlsx).
    for old_name in ("resumen.xlsx", "notas.csv", "alumnos.csv", "respuestas.csv",
                     "items.csv", "errores.csv"):
        try:
            (output / old_name).unlink(missing_ok=True)
        except OSError:
            pass
    sheets = data["hojas"]
    exams = data.get("examenes", {})
    groups = {}
    for index, sheet in enumerate(sheets):
        groups.setdefault(block_folder(sheet, exams), []).append((index, sheet))

    destinations = [None] * len(sheets)
    temporary_folder = Path(tempfile.mkdtemp(prefix=".examenes-", dir=str(output)))
    old_folder = None
    try:
        for folder_name, items in groups.items():
            subfolder = temporary_folder / folder_name
            subfolder.mkdir(parents=True, exist_ok=True)
            names = individual_names([sheet for _index, sheet in items])
            for (index, sheet), name in zip(items, names):
                control_name = sheet.get("control")
                control = output / control_name if control_name else None
                image = control if control is not None and control.exists() else None
                _write_individual(subfolder / f"{name}.xlsx", sheet, data, image=image)
                destinations[index] = f"examenes/{folder_name}/{name}.xlsx"
        master_fd, master_name = tempfile.mkstemp(prefix=".ct-", suffix=".xlsx", dir=str(output))
        os.close(master_fd)
        master_temporary = Path(master_name)
        try:
            _write_summary(master_temporary, data, destinations)
            os.replace(master_temporary, output / MASTER_WORKBOOK_NAME)
        except Exception:
            master_temporary.unlink(missing_ok=True)
            raise
        target_folder = output / "examenes"
        if target_folder.exists():
            old_folder = output / f".examenes-old-{os.getpid()}-{id(temporary_folder)}"
            os.replace(target_folder, old_folder)
        os.replace(temporary_folder, target_folder)
        temporary_folder = None
        if old_folder is not None and old_folder.exists():
            shutil.rmtree(old_folder, ignore_errors=True)
            old_folder = None
    finally:
        if temporary_folder is not None and temporary_folder.exists():
            shutil.rmtree(temporary_folder, ignore_errors=True)
        if old_folder is not None and old_folder.exists():
            try:
                if not (output / "examenes").exists():
                    os.replace(old_folder, output / "examenes")
            except OSError:
                pass
    return destinations
