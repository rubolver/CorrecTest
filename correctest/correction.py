"""Grade a batch of scans and write the results."""
import base64
import csv
import hashlib
import html
import json
import math
import re
import tomllib
from pathlib import Path

import cv2
import numpy as np
import pypdfium2 as pdfium

from . import internals, reading, reports, template
from .i18n import t

IGNORE = {"desktop.ini", "thumbs.db"}
IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
PAGE_SUFFIX_RE = re.compile(r"^(.*)#(\d+)$", re.S)
BLANK_VALUES = {"blanco", "blank", "zurian"}


def split_ident(ident):
    """Split a scan identifier such as 'lote.pdf#2' into (document, page)."""
    match = PAGE_SUFFIX_RE.match(ident)
    if match:
        return match.group(1), int(match.group(2))
    return ident, 1


def _normalize_options(options):
    if not isinstance(options, str):
        raise ValueError(t("Las opciones de respuesta deben ser un número de 2 a 5."))
    normalized = options.strip().upper()
    if len(normalized) < 2 or len(normalized) > 5 or normalized != "ABCDE"[:len(normalized)]:
        raise ValueError(t("Las opciones de respuesta deben ser entre 2 y 5 "
                           "(A-B, A-C, A-D o A-E)."))
    return normalized


def load_config(path):
    path = Path(path)
    cfg = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    cfg["opciones"] = _normalize_options(cfg.get("opciones", "ABCD"))
    cfg.setdefault("acierto", 1.0)
    cfg.setdefault("fallo", -1 / (len(cfg["opciones"]) - 1))
    cfg.setdefault("blanco", 0.0)
    cfg.setdefault("nota_sobre", 10.0)
    cfg.setdefault("ponderacion", "igual")
    cfg.setdefault("pesos", {})
    if cfg.get("plantillas"):
        names = cfg["plantillas"]
    elif cfg.get("plantilla"):
        names = [cfg["plantilla"]]
    else:
        raise ValueError(t("Falta la lista de plantillas en la configuración."))
    cfg["plantillas"] = [path.parent / name for name in names]
    _validate_numbers(cfg)
    return cfg


def _validate_numbers(cfg):
    for field in ("acierto", "fallo", "blanco", "nota_sobre"):
        value = cfg.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or not math.isfinite(float(value)):
            raise ValueError(t("El valor de {campo} debe ser un número.", campo=field))
    if cfg["acierto"] <= 0:
        raise ValueError(t("El acierto debe ser mayor que cero."))
    if cfg["nota_sobre"] <= 0:
        raise ValueError(t("La nota máxima debe ser mayor que cero."))


def _input_files(input_path):
    """Validate the input path and return the files to process."""
    input_path = Path(input_path)
    if not input_path.exists():
        raise ValueError(t("No existe: {ruta}", ruta=input_path))
    if not input_path.is_dir():
        return [input_path]
    files = []
    for path in sorted(input_path.iterdir()):
        try:
            if path.is_symlink() or not path.is_file():
                continue
            if path.name.startswith(".") or path.name.lower() in IGNORE:
                continue
            if hasattr(path.stat(), "st_file_attributes") and \
                    getattr(path.stat(), "st_file_attributes", 0) & 0x2:
                continue
        except OSError:
            continue
        files.append(path)
    admitted = [path for path in files if path.suffix.lower() in IMAGES | {".pdf"}]
    if not admitted:
        raise ValueError(t("No hay imágenes ni PDF en {entrada}", entrada=input_path))
    return files


def iter_pages(input_path):
    """Yield (identifier, grayscale image or None) from a folder or file."""
    files = _input_files(input_path)
    for path in files:
        extension = path.suffix.lower()
        if extension == ".pdf":
            try:
                pdf = pdfium.PdfDocument(str(path))
            except Exception:
                yield path.name, None
                continue
            for index in range(len(pdf)):
                try:
                    image = np.array(pdf[index].render(
                        scale=min(template.SCALE, 3000 / max(pdf[index].get_size())),
                        grayscale=True).to_numpy())
                    yield f"{path.name}#{index + 1}", image[:, :, 0] if image.ndim == 3 else image
                except Exception:
                    yield f"{path.name}#{index + 1}", None
        elif extension in IMAGES:
            # imdecode supports accented paths on Windows as well
            try:
                data = np.fromfile(path, dtype=np.uint8)
                image = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
                if image is None:
                    raise ValueError("unreadable image")
                yield path.name, image
            except Exception:
                yield path.name, None
        elif path.is_file():
            yield path.name, None  # unsupported format: report it as an error


def read_corrections_detail(path):
    """Read correcciones.csv and return {(sheet, field): {value, ...metadata}}."""
    if not path.exists():
        return {}
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, delimiter=";")
            fields = reader.fieldnames or []
            if any(field not in fields for field in ("hoja", "campo", "valor")):
                raise ValueError(t("El archivo de correcciones no tiene la cabecera esperada "
                                   "(hoja;campo;valor)."))
            result = {}
            for number, row in enumerate(reader, 2):
                if None in row:
                    raise ValueError(t("El archivo de correcciones tiene una fila mal formada "
                                       "en la línea {n}.", n=number))
                value = row.get("valor")
                sheet = row.get("hoja")
                field = row.get("campo")
                if sheet is None or field is None or value is None:
                    raise ValueError(t("El archivo de correcciones tiene una fila mal formada "
                                       "en la línea {n}.", n=number))
                trimmed = value.strip()
                if not trimmed:
                    # An empty value means that the manual correction is withdrawn.
                    continue
                result[(sheet.strip(), field.strip())] = {
                    "valor": trimmed,
                    "documento": (row.get("documento") or "").strip(),
                    "pagina": (row.get("pagina") or "").strip(),
                    "examen": (row.get("examen") or "").strip(),
                    "huella": (row.get("huella") or "").strip(),
                }
            return result
    except UnicodeDecodeError as exc:
        raise ValueError(t("El archivo de correcciones no tiene una codificación válida: {error}",
                           error=exc)) from None
    except csv.Error as exc:
        raise ValueError(t("El archivo de correcciones está mal formado: {error}", error=exc)) from None


def read_corrections(path):
    detail = read_corrections_detail(path)
    return {key: value["valor"] for key, value in detail.items()}


def score(answers, key, cfg):
    correct = wrong = blank = 0
    points = 0.0
    valid = 0
    for answer, expected in zip(answers, key):
        if expected == "-":          # question voided by the teacher
            continue
        valid += 1
        if answer == "":
            blank += 1
            points += cfg["blanco"]
        elif answer == expected:
            correct += 1
            points += cfg["acierto"]
        else:
            wrong += 1
            points += cfg["fallo"]
    if valid == 0:
        raise ValueError(t("Las respuestas correctas anulan todas las preguntas."))
    grade = min(float(cfg["nota_sobre"]),
                max(0.0, points) / (valid * cfg["acierto"]) * cfg["nota_sobre"])
    return correct, wrong, blank, round(grade, 2)


def _exam_group(code, exams=None):
    info = (exams or {}).get(code, {}) or {}
    if "bloque" in info:
        block = info["bloque"]
    else:
        block = int(code[1:]) if code and code[1:].isdigit() else None
    return f"bloque_{int(block)}" if block is not None else "sin_bloque"


def _mark_duplicate_dnis(sheets, exams=None):
    for sheet in sheets:
        sheet["incidencias"] = [incidence for incidence in sheet.get("incidencias", [])
                                if incidence.get("codigo") != "dni_repetido"]
    groups = {}
    for sheet in sheets:
        dni = (sheet.get("dni") or "").strip().upper()
        if not dni:
            continue
        group = _exam_group(sheet.get("codigo", ""), exams)
        groups.setdefault((dni, group), []).append(sheet)
    repeated = set()
    for (dni, group), items in groups.items():
        if len(items) > 1:
            repeated.add(dni)
            for sheet in items:
                sheet.setdefault("incidencias", []).append({
                    "codigo": "dni_repetido",
                    "motivo": t("DNI repetido en el bloque"),
                    "bloque": group,
                    "documentos": [item.get("hoja", "") for item in items],
                    "bloqueante": True,
                })
    return sorted(repeated)


def _png(image):
    return "data:image/png;base64," + base64.b64encode(cv2.imencode(".png", image)[1]).decode()


def _safe_name(ident):
    base = "".join(char if char.isalnum() or char in "-_." else "_" for char in ident)
    digest = hashlib.sha256(ident.encode("utf-8")).hexdigest()[:8]
    return f"{base}_{digest}"


def _mark_image(image, template_obj, offsets, answers, key, options):
    """Control image: green correct, red wrong, blue read, orange to review."""
    color = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    for index, (rows, (dx, dy), answer) in enumerate(zip(template_obj.questions, offsets, answers)):
        x0, y0 = int(rows[0][0][0]) + dx - 8, int(rows[0][0][1]) + dy - 8
        x1, y1 = int(rows[1][-1][2]) + dx + 8, int(rows[1][-1][3]) + dy + 8
        if answer is None:
            tone = (0, 140, 255)
        elif not key:
            tone = (180, 90, 0) if answer else (150, 150, 150)
        else:
            expected = key[index]
            tone = (150, 150, 150) if answer == "" or expected == "-" else \
                (0, 160, 0) if answer == expected else (0, 0, 220)
        cv2.rectangle(color, (x0, y0), (x1, y1), tone, 2)
        text = "?" if answer is None else answer or "-"
        cv2.putText(color, text, (x1 + 6, (y0 + y1) // 2 + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.8, tone, 2)
    return color


def _review_page(path, pending, options, *, sheets=None, corrections=None):
    sheets = sheets or []
    corrections = corrections or {}
    blocks = []
    pending_keys = set()
    for item in pending:
        sheet = html.escape(item["hoja"])
        pending_keys.add((item["hoja"], str(item["campo"])))
        invalid = item.get("valor_invalido")
        invalid_html = ""
        if invalid:
            invalid_html = (f'<div class="invalido">{html.escape(t("Valor guardado no válido: {valor}", valor=invalid))}</div>')
        if item["campo"] == "dni":
            control = f'<input placeholder="{html.escape(t("DNI o código"))}">'
        else:
            ops = "".join(f'<option value="{html.escape(option)}">{html.escape(option)}</option>'
                          for option in item.get("opciones", options))
            control = (f'<select><option value="">{html.escape(t("elegir…"))}</option>{ops}'
                       f'<option value="blanco">{html.escape(t("blanco"))}</option></select>')
        label = "DNI" if item["campo"] == "dni" else t("pregunta {n}", n=item["campo"])
        blocks.append(
            f'<div class="c" data-hoja="{sheet}" data-campo="{html.escape(str(item["campo"]))}">'
            f'<b>{sheet} · {html.escape(label)}</b> '
            f'<small>{html.escape(str(item["motivo"]))}</small><br>'
            f'{invalid_html}<img src="{item["recorte"]}"><br>{control}</div>'
        )

    # Other sheet-level incidents (duplicate DNI, document changes, out-of-range corrections).
    repeated_seen = set()
    other_incidents = []
    for sheet in sheets:
        ident = sheet.get("hoja", "")
        for incidence in sheet.get("incidencias", []):
            code = incidence.get("codigo")
            field = str(incidence.get("campo", ""))
            if code == "dni_repetido":
                key = (ident, "dni")
                if key in repeated_seen:
                    continue
                repeated_seen.add(key)
                blocked = ", ".join(incidence.get("documentos") or [])
                blocks.append(
                    f'<div class="c" data-hoja="{html.escape(ident)}" data-campo="dni">'
                    f'<b>{html.escape(ident)} · DNI</b> '
                    f'<small>{html.escape(incidence.get("motivo", ""))} ({html.escape(blocked)})</small><br>'
                    f'<input placeholder="{html.escape(t("Nuevo DNI o código"))}"></div>'
                )
            elif code in ("documento_cambiado", "correccion_manual_invalida") and (ident, field) not in pending_keys:
                if field == "dni":
                    if (ident, "dni") in repeated_seen:
                        continue
                    repeated_seen.add((ident, "dni"))
                    blocks.append(
                        f'<div class="c" data-hoja="{html.escape(ident)}" data-campo="dni">'
                        f'<b>{html.escape(ident)} · DNI</b> '
                        f'<small>{html.escape(incidence.get("motivo", ""))}</small><br>'
                        f'<input placeholder="{html.escape(t("DNI o código"))}"></div>'
                    )
                elif code == "documento_cambiado" and field.isdigit():
                    pending_keys.add((ident, field))
                    values = incidence.get("opciones", options)
                    ops = "".join(f'<option value="{html.escape(option)}">{html.escape(option)}</option>'
                                  for option in values)
                    blocks.append(
                        f'<div class="c" data-hoja="{html.escape(ident)}" data-campo="{html.escape(field)}">'
                        f'<b>{html.escape(ident)} · {html.escape(t("pregunta {n}", n=field))}</b> '
                        f'<small>{html.escape(incidence.get("motivo", ""))}</small><br>'
                        f'<select><option value="">{html.escape(t("elegir…"))}</option>{ops}'
                        f'<option value="blanco">{html.escape(t("blanco"))}</option></select></div>'
                    )
                else:
                    detail = field
                    if incidence.get("valor"):
                        detail = f"{field}: {incidence['valor']}"
                    other_incidents.append(
                        f'<li><b>{html.escape(ident)}</b>: {html.escape(incidence.get("motivo", ""))}'
                        f' ({html.escape(str(detail))})</li>'
                    )
            elif code == "falta_clave":
                other_incidents.append(
                    f'<li><b>{html.escape(ident)}</b>: {html.escape(incidence.get("motivo", ""))}</li>'
                )

    saved_rows = []
    for (sheet_key, field), meta in sorted(corrections.items()):
        value = meta.get("valor", "")
        saved_rows.append(
            f'<li><label><input type="checkbox" class="retirar" '
            f'data-hoja="{html.escape(sheet_key)}" data-campo="{html.escape(field)}"> '
            f'{html.escape(t("Retirar"))}</label> '
            f'<b>{html.escape(sheet_key)} · {html.escape("DNI" if field == "dni" else t("pregunta {n}", n=field))}</b>: '
            f'<code>{html.escape(value)}</code></li>'
        )
    saved_section = ""
    if saved_rows:
        saved_section = (
            f'<h2>{html.escape(t("Correcciones manuales guardadas"))}</h2>'
            f'<ul class="guardadas">{"".join(saved_rows)}</ul>'
        )
    other_section = ""
    if other_incidents:
        other_section = (
            f'<h2>{html.escape(t("Otras incidencias"))}</h2>'
            f'<ul>{"".join(other_incidents)}</ul>'
        )

    intro = html.escape(t("Completa lo que puedas y pulsa el botón para guardar "
                          "correcciones.csv en la subcarpeta .correctest de esta carpeta de "
                          "resultados (sustituye al anterior). Después vuelve a ejecutar la "
                          "corrección."))
    intro = intro.replace("correcciones.csv", "<code>correcciones.csv</code>").replace(
        ".correctest", "<code>.correctest</code>", 1)
    js_intro = json.dumps(t("Completa lo que puedas y pulsa el botón: <code>correcciones.csv</code> "
                            "se guardará automáticamente en los archivos internos de esta carpeta "
                            "de resultados (sustituye al anterior). Después pulsa «Corregir "
                            "exámenes» en CorrecTest."))
    js_save = json.dumps(t("Guardar en la carpeta de resultados"))
    js_saving = json.dumps(t("Guardando…"))
    js_default_error = json.dumps(t("no se pudo guardar"))
    js_saved_1 = json.dumps(t("Guardado correcciones.csv en los archivos internos de resultados ("))
    js_saved_2 = json.dumps(t(" correcciones). Ya puedes pulsar «Corregir exámenes» en CorrecTest."))
    js_error_1 = json.dumps(t("No se pudo guardar: "))
    js_error_2 = json.dumps(t(". Comprueba que CorrecTest sigue abierto."))
    js_downloaded = json.dumps(t("Descargado. Muévelo a la subcarpeta .correctest de la carpeta de "
                                 "resultados."))
    page = """<!doctype html><meta charset="utf-8"><title>__TITLE__</title>
<style>body{font-family:sans-serif;margin:2em}.c{border-bottom:1px solid #ccc;padding:1em 0}img{max-width:100%}
.invalido{color:#9C0006;font-weight:bold}.guardadas{list-style:none;padding-left:0}.guardadas li{margin:.4em 0}
#estado{font-weight:bold;color:#1F4E79}</style>
<h1>__HEADING__</h1><p id="intro">__INTRO__</p>
__BLOCKS__<p><button id="btn" onclick="guardar()">__DOWNLOAD__</button>
<span id="estado"></span></p>__SAVED__ __OTHER__
<script>
const enApp = location.protocol === 'http:' || location.protocol === 'https:';
const previas = PREVIAS;
const metadataActual = METADATA_ACTUAL;
const metaGuardada = META_GUARDADA;
const cabecera = 'hoja;campo;valor;documento;pagina;examen;huella';
const btn = document.getElementById('btn');
const estado = document.getElementById('estado');
if (enApp) {
  btn.textContent = __JS_SAVE__;
  document.getElementById('intro').innerHTML = __JS_INTRO__;
}
function clave(d) { return d.dataset.hoja + '\\u0000' + d.dataset.campo; }
function recoger() {
  const t = {...previas};
  const m = {...metaGuardada};
  document.querySelectorAll('.retirar').forEach(cb => {
    if (cb.checked) { delete t[clave(cb)]; delete m[clave(cb)]; }
  });
  document.querySelectorAll('.c').forEach(d => {
    const control = d.querySelector('input,select');
    if (!control) return;
    const v = control.value.trim();
    if (v) { const k = clave(d); t[k] = v; m[k] = metadataActual[d.dataset.hoja] || {}; }
  });
  return {valores: t, metadatos: m};
}
function aCsv(t, m) {
  const q = s => '"' + String(s ?? '').replaceAll('"','""') + '"';
  const filas = Object.entries(t).map(([k,v]) => {
    const [hoja, campo] = k.split('\\u0000');
    const meta = m[k] || metaGuardada[k] || metadataActual[hoja] || {};
    return [hoja, campo, v, meta.documento || '', meta.pagina || '', meta.examen || '', meta.huella || ''].map(q).join(';');
  });
  return '\\ufeff' + cabecera + '\\n' + filas.join('\\n');
}
async function guardar(){
  const datos = recoger();
  const t = datos.valores;
  const m = datos.metadatos;
  if (enApp) {
    estado.textContent = __JS_SAVING__;
    try {
      const resp = await fetch('guardar', {method: 'POST',
        headers: {'Content-Type': 'text/csv; charset=utf-8'}, body: aCsv(t, m)});
      const d = await resp.json();
      if (!d.ok) throw new Error(d.error || __JS_ERROR_DEFAULT__);
      Object.keys(t).forEach(k => { previas[k] = t[k]; });
      Object.keys(previas).forEach(k => { if (!(k in t)) delete previas[k]; });
      Object.keys(m).forEach(k => { metaGuardada[k] = m[k]; });
      estado.textContent = __JS_SAVED_1__ + d.guardadas + __JS_SAVED_2__;
    } catch (e) {
      estado.textContent = __JS_ERROR_1__ + e.message + __JS_ERROR_2__;
    }
    return;
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([aCsv(t, m)], {type:'text/csv'}));
  a.download = 'correcciones.csv'; a.click();
  estado.textContent = __JS_DOWNLOADED__;
}
</script>"""
    previous_values = {}
    saved_metadata = {}
    for (sheet_key, field), meta in corrections.items():
        previous_values[f"{sheet_key}\u0000{field}"] = meta.get("valor", "")
        saved_metadata[f"{sheet_key}\u0000{field}"] = {
            "documento": meta.get("documento", ""),
            "pagina": meta.get("pagina", ""),
            "examen": meta.get("examen", ""),
            "huella": meta.get("huella", ""),
        }
    current_metadata = {}
    for sheet in sheets:
        ident = sheet.get("hoja", "")
        if ident:
            current_metadata[ident] = {
                "documento": sheet.get("documento", ""),
                "pagina": sheet.get("pagina", ""),
                "examen": sheet.get("codigo", ""),
                "huella": sheet.get("huella", ""),
            }

    def script_json(value):
        return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")

    replacements = {
        "__TITLE__": html.escape(t("Revisión")),
        "__HEADING__": html.escape(t("Revisión manual")),
        "__INTRO__": intro,
        "__BLOCKS__": "".join(blocks),
        "__DOWNLOAD__": html.escape(t("Descargar correcciones.csv")),
        "__JS_SAVE__": js_save,
        "__JS_INTRO__": js_intro,
        "__JS_SAVING__": js_saving,
        "__JS_ERROR_DEFAULT__": js_default_error,
        "__JS_SAVED_1__": js_saved_1,
        "__JS_SAVED_2__": js_saved_2,
        "__JS_ERROR_1__": js_error_1,
        "__JS_ERROR_2__": js_error_2,
        "__JS_DOWNLOADED__": js_downloaded,
        "PREVIAS": script_json(previous_values),
        "METADATA_ACTUAL": script_json(current_metadata),
        "META_GUARDADA": script_json(saved_metadata),
    }
    # HTML placeholder names use double underscores to avoid colliding with i18n markers.
    page = page.replace("__SAVED__", saved_section).replace("__OTHER__", other_section)
    for marker, value in replacements.items():
        page = page.replace(marker, value)
    path.write_text(page, encoding="utf-8")


def normalize_answer_key(text, n_items, options):
    """Return the clean key or None if empty. Raise ValueError if invalid."""
    key = str(text or "").replace(" ", "").upper()
    if key in ("", "?" * n_items):
        return None
    if len(key) != n_items or any(char not in options + "-" for char in key):
        raise ValueError(t(
            "Las respuestas correctas deben tener {n} caracteres ({opciones} o - para anulada); "
            "ahora es '{clave}'.", n=n_items, opciones=options, clave=key))
    if set(key) == {"-"}:
        raise ValueError(t("Las respuestas correctas anulan todas las preguntas."))
    return key


def load_exams(cfg):
    """{code: (template, key, options)} for configured prepared templates."""
    exams = {}
    for path in cfg["plantillas"]:
        loaded = template.load(path, len(cfg["opciones"]) + 1)
        if loaded.code is None:
            raise ValueError(t("{nombre}: la plantilla no está preparada; usa una hoja preparada.",
                               nombre=path.name))
        if loaded.code in exams:
            raise ValueError(t("{nombre}: ya hay otra plantilla para el examen {codigo}.",
                               nombre=path.name, codigo=loaded.code))
        options = (loaded.layout or {}).get("opciones") or cfg["opciones"]
        raw = cfg.get("claves", {}).get(loaded.code) if loaded.code else None
        raw = raw or cfg.get("clave", "")
        key = normalize_answer_key(raw, len(loaded.questions), options)
        exams[loaded.code] = (loaded, key, options)
    return exams


def choose_exam(scan, exams):
    if None in exams:
        return None
    _, code = template.detect_marks(scan)
    if code is None:
        raise reading.NotAligned(t("no se ven las marcas de las esquinas: no sé qué modelo es"))
    if code not in exams:
        raise reading.NotAligned(t("es el examen {codigo}, que no está en la configuración",
                                   codigo=code))
    return code


def _exam_info(code, template_obj, key, options):
    layout = template_obj.layout
    if layout is not None:
        model = layout.get("modelo", "")
        block = layout.get("bloque")
    else:
        model = code[:1] if code else ""
        block = int(code[1:]) if code and code[1:].isdigit() else None
    return {
        "codigo": code or "",
        "modelo": model,
        "bloque": block,
        "items": len(template_obj.questions),
        "opciones": options,
        "asignatura": (layout or {}).get("asignatura", ""),
        "convocatoria": (layout or {}).get("convocatoria", ""),
        "clave": list(key) if key else None,
        "clave_texto": key or "",
    }


def _metadata_changed(meta, ident, code, fingerprint):
    document, page = split_ident(ident)
    if meta.get("documento") and meta["documento"] != document:
        return True
    if meta.get("pagina") and str(meta["pagina"]) != str(page):
        return True
    if meta.get("examen") and meta["examen"] != (code or ""):
        return True
    if meta.get("huella") and meta["huella"] != fingerprint:
        return True
    return False


def _add_incidence(items, incidence):
    if incidence not in items:
        items.append(incidence)


def write_config_snapshot(target, cfg, exams=None):
    """Write a portable TOML snapshot of the configuration used in this run."""
    def toml_string(value):
        return json.dumps(str(value), ensure_ascii=False)

    lines = [
        "plantillas = [" + ", ".join(toml_string(Path(path).resolve()) for path in cfg["plantillas"]) + "]",
        f'opciones = {toml_string(cfg["opciones"])}',
        f'acierto = {float(cfg["acierto"])!r}',
        f'fallo = {float(cfg["fallo"])!r}',
        f'blanco = {float(cfg["blanco"])!r}',
        f'nota_sobre = {float(cfg["nota_sobre"])!r}',
        f'ponderacion = {toml_string(cfg.get("ponderacion", "igual"))}',
    ]
    if cfg.get("clave"):
        lines.append(f'clave = {toml_string(cfg["clave"])}')
    lines += ["", "[claves]"]
    keys = dict(cfg.get("claves") or {})
    for code, (loaded, key, _options) in (exams or {}).items():
        if code:
            keys.setdefault(code, key or "")
    for code in sorted(keys):
        lines.append(f'{code} = {toml_string(keys[code])}')
    if str(cfg.get("ponderacion", "")).lower() == "manual":
        lines += ["", "[pesos]"]
        for code, weight in sorted((cfg.get("pesos") or {}).items()):
            lines.append(f"{code} = {float(weight)!r}")
    internals.atomic_write_text(target, "\n".join(lines) + "\n")


def needs_review(summary):
    return bool(summary.get("respuestas_por_revisar") or summary.get("hojas_con_error")
                or summary.get("dni_repetidos") or summary.get("dni_por_completar")
                or summary.get("sin_clave", 0) or any(
                    incidence.get("bloqueante") for incidence in summary.get("incidencias", [])))


def grade(config_path, input_path, output_path):
    cfg = load_config(config_path)
    _validate_numbers(cfg)
    exams = load_exams(cfg)
    reports.normalize_weighting(cfg, {
        code or "": {"items": len(loaded.questions)}
        for code, (loaded, _key, _options) in exams.items()})

    output_path = Path(output_path)
    input_path = Path(input_path)
    _input_files(input_path)
    if input_path.is_dir():
        try:
            output_path.resolve().relative_to(input_path.resolve())
        except ValueError:
            pass
        else:
            raise ValueError(t("La carpeta de resultados no puede estar dentro de la de escaneos."))
    with internals.output_lock(output_path):
        migrated = internals.migrate_legacy(output_path)
        internal = internals.prepare(output_path)
        corrections_detail = read_corrections_detail(internal / internals.CORRECTIONS)
        corrections = {key: meta["valor"] for key, meta in corrections_detail.items()}
        pending, errors, records = [], [], []

        for ident, scan in iter_pages(input_path):
            try:
                if scan is None:
                    raise reading.NotAligned(
                        t("formato no admitido o archivo dañado (usa JPG, PNG o PDF)"))
                code = choose_exam(scan, exams)
                template_obj, key, options = exams[code]
                image, fills, offsets, quality = reading.read(scan, template_obj)
            except reading.NotAligned as exc:
                errors.append({"hoja": ident, "error": str(exc)})
                continue

            fingerprint = hashlib.sha256(scan.tobytes()).hexdigest()
            document, page = split_ident(ident)
            incidences = []
            answers = []
            sheet_pending = []

            def question_crop(rows, dx, dy):
                x0, y0 = int(rows[0][0][0]) + dx - 90, int(rows[0][0][1]) + dy - 45
                x1, y1 = int(rows[1][-1][2]) + dx + 15, int(rows[1][-1][3]) + dy + 12
                return _png(image[y0:y1, x0:x1])

            # Manual corrections pointing to out-of-range questions.
            for (correction_sheet, correction_field), meta in corrections_detail.items():
                if correction_sheet != ident or not str(correction_field).isdigit():
                    continue
                if not 1 <= int(correction_field) <= len(template_obj.questions):
                    _add_incidence(incidences, {
                        "codigo": "correccion_manual_invalida", "campo": str(correction_field),
                        "motivo": t("corrección manual inválida"),
                        "valor": meta.get("valor", ""), "bloqueante": True,
                    })

            for number, (question_fills, rows, (dx, dy)) in enumerate(
                    zip(fills, template_obj.questions, offsets), 1):
                answer, reason = reading.decide(question_fills, options)
                manual_entry = corrections_detail.get((ident, str(number)))
                manual = manual_entry["valor"] if manual_entry else ""
                pending_entry = None
                if manual_entry and _metadata_changed(manual_entry, ident, code, fingerprint):
                    _add_incidence(incidences, {
                        "codigo": "documento_cambiado", "campo": str(number),
                        "motivo": t("documento cambiado"), "opciones": options,
                        "bloqueante": True,
                    })
                    pending_entry = {
                        "hoja": ident, "campo": str(number),
                        "motivo": t("documento cambiado"), "opciones": options,
                        "recorte": question_crop(rows, dx, dy),
                        "valor_invalido": manual,
                    }
                    manual = ""
                if manual:
                    if manual.lower() in BLANK_VALUES:
                        answer = ""
                    elif manual.upper() in list(options):
                        answer = manual.upper()
                    else:
                        _add_incidence(incidences, {
                            "codigo": "correccion_manual_invalida", "campo": str(number),
                            "motivo": t("corrección manual inválida"), "valor": manual,
                            "opciones": options, "bloqueante": True,
                        })
                        pending_entry = {
                            "hoja": ident, "campo": str(number),
                            "motivo": t("corrección manual inválida"), "opciones": options,
                            "recorte": question_crop(rows, dx, dy), "valor_invalido": manual,
                        }
                if pending_entry is None and answer is None:
                    pending_entry = {
                        "hoja": ident, "campo": str(number), "motivo": reason,
                        "opciones": options, "recorte": question_crop(rows, dx, dy),
                    }
                if pending_entry is not None:
                    sheet_pending.append(pending_entry)
                answers.append(answer)

            entry_dni = corrections_detail.get((ident, "dni"))
            manual_dni = entry_dni["valor"] if entry_dni else ""
            dni = manual_dni.strip()
            reason_dni = t("escrito a mano")
            dni_changed = False
            if entry_dni and _metadata_changed(entry_dni, ident, code, fingerprint):
                _add_incidence(incidences, {
                    "codigo": "documento_cambiado", "campo": "dni",
                    "motivo": t("documento cambiado"), "bloqueante": True,
                })
                dni = ""
                dni_changed = True
            if not dni and template_obj.dni:
                read_value, reason_dni = reading.read_dni(image, template_obj)
                dni = read_value or ""
            if not dni:
                sheet_pending.append({
                    "hoja": ident, "campo": "dni", "motivo": reason_dni,
                    "recorte": _png(image[template_obj.dni_zone[1]:template_obj.dni_zone[3],
                                          template_obj.dni_zone[0]:template_obj.dni_zone[2]]),
                })
            # A changed manual DNI remains visible for review even if automatic reading succeeds.
            if dni_changed and not any(p["campo"] == "dni" for p in sheet_pending):
                pass  # handled by the incidences section of the review page
            pending.extend(sheet_pending)

            if key is None:
                _add_incidence(incidences, {
                    "codigo": "falta_clave", "motivo": t("faltan las respuestas correctas"),
                    "bloqueante": True,
                })

            control = internals.control_relative(_safe_name(ident) + ".png")
            internals.atomic_write_bytes(
                output_path / control,
                cv2.imencode(".png", _mark_image(image, template_obj, offsets, answers, key, options))[1].tobytes())

            doubts = sum(answer is None for answer in answers)
            correct = wrong = blank = grade_value = None
            if doubts:
                status = "pendiente"
            elif key is None:
                status = "sin_clave"
            else:
                status = "ok"
                correct, wrong, blank, grade_value = score(answers, key, cfg)
            records.append({
                "hoja": ident,
                "documento": document,
                "pagina": page,
                "huella": fingerprint,
                "codigo": code or "",
                "dni": dni,
                "respuestas": answers,
                "clave": list(key) if key else None,
                "aciertos": correct,
                "fallos": wrong,
                "blancos": blank,
                "nota": grade_value,
                "estado": status,
                "incidencias": incidences,
                "control": str(control).replace("\\", "/"),
                "dudas": [index for index, answer in enumerate(answers, 1) if answer is None],
            })

        if not records and not errors:
            raise ValueError(t("No hay imágenes ni PDF en {entrada}", entrada=input_path))

        repeated = _mark_duplicate_dnis(records, exams)
        review_path = output_path / "revision.html"
        _review_page(review_path, pending, cfg["opciones"], sheets=records,
                     corrections=corrections_detail)

        all_incidences = []
        for record in records:
            for incidence in record.get("incidencias", []):
                all_incidences.append({"hoja": record["hoja"], **incidence})
        for error in errors:
            all_incidences.append({"hoja": error.get("hoja", ""), "codigo": "error",
                                   "motivo": error.get("error", ""), "bloqueante": True})
        summary = {
            "migracion": migrated,
            "dni_repetidos": repeated,
            "hojas_leidas": len(records),
            "corregidas": sum(record["estado"] == "ok" for record in records),
            "respuestas_por_revisar": sum(item["campo"] != "dni" for item in pending),
            "dni_por_completar": sum(item["campo"] == "dni" for item in pending),
            "hojas_con_error": errors,
            "sin_clave": sum(record["estado"] == "sin_clave" for record in records),
            "incidencias": all_incidences,
        }
        internals.atomic_write_text(internal / internals.SUMMARY,
                                   json.dumps(summary, ensure_ascii=False, indent=2))

        data = {
            "version": 2,
            "entrada": str(input_path),
            "config": {
                **{key: cfg[key] for key in ("opciones", "acierto", "fallo", "blanco", "nota_sobre")},
                "ponderacion": cfg["ponderacion"],
                "pesos": dict(cfg["pesos"]),
            },
            "examenes": {code or "": _exam_info(code, loaded, key, options)
                         for code, (loaded, key, options) in exams.items()},
            "hojas": records,
            "errores": errors,
            "pendientes": [{key: value for key, value in item.items() if key != "recorte"}
                           for item in pending],
            "dni_repetidos": repeated,
        }
        internals.atomic_write_text(internal / internals.DATA,
                                    json.dumps(data, ensure_ascii=False, indent=2))
        write_config_snapshot(internal / internals.CONFIG, cfg, exams)
        reports.export_results(output_path, data)
        return summary


def load_data(output):
    output = Path(output)
    internals.migrate_legacy(output)
    path = internals.path(output, internals.DATA)
    if not path.exists():
        raise ValueError(t("No hay datos de corrección en {salida}: ejecuta primero la corrección "
                           "del lote.", salida=output))
    return json.loads(path.read_text(encoding="utf-8"))


def recalculate_scores(data, keys=None, scoring=None):
    """Update keys and scoring on already read results without reading images again."""
    data = json.loads(json.dumps(data))
    cfg = dict(data["config"])
    if scoring:
        for field in ("acierto", "fallo", "blanco", "nota_sobre"):
            if field in scoring and scoring[field] is not None:
                cfg[field] = float(scoring[field])
        if cfg["nota_sobre"] <= 0:
            raise ValueError(t("La nota máxima debe ser mayor que cero."))
        if scoring.get("ponderacion") is not None:
            cfg["ponderacion"] = str(scoring["ponderacion"]).strip().lower()
        if scoring.get("pesos") is not None:
            try:
                cfg["pesos"] = {str(key): float(value) for key, value in dict(scoring["pesos"]).items()}
            except (TypeError, ValueError):
                raise ValueError(t("Los pesos personalizados deben ser números.")) from None
    cfg.setdefault("ponderacion", "igual")
    cfg.setdefault("pesos", {})
    _validate_numbers(cfg)
    reports.normalize_weighting(cfg, data.get("examenes") or {})
    data["config"] = cfg
    keys = keys or {}
    for code in keys:
        if code not in data.get("examenes", {}):
            raise ValueError(t("El examen {codigo} no está configurado en esta corrección.",
                               codigo=code or t("sin preparar")))

    for code, info in data.get("examenes", {}).items():
        options = info.get("opciones") or cfg.get("opciones", "ABCD")
        info["opciones"] = options
        if code in keys:
            raw = keys[code]
        else:
            raw = info.get("clave_texto") or (
                "".join(info["clave"]) if info.get("clave") else "")
        try:
            key = normalize_answer_key(raw, info.get("items", 0), options)
        except ValueError as exc:
            raise ValueError(t("Examen {codigo}: {error}",
                               codigo=code or t("sin preparar"), error=exc)) from None
        info["clave"] = list(key) if key else None
        info["clave_texto"] = key or ""

    for sheet in data.get("hojas", []):
        code = sheet.get("codigo", "")
        info = data.get("examenes", {}).get(code, {})
        key = info.get("clave_texto") or None
        sheet["clave"] = list(key) if key else None
        sheet["incidencias"] = [incidence for incidence in sheet.get("incidencias", [])
                                if incidence.get("codigo") != "falta_clave"]
        if key is None:
            sheet["incidencias"].append({
                "codigo": "falta_clave", "motivo": t("faltan las respuestas correctas"),
                "bloqueante": True,
            })
        answers = sheet.get("respuestas", [])
        if any(answer is None for answer in answers):
            sheet.update(estado="pendiente", aciertos=None, fallos=None, blancos=None, nota=None)
        elif key is None:
            sheet.update(estado="sin_clave", aciertos=None, fallos=None, blancos=None, nota=None)
        else:
            correct, wrong, blank, grade_value = score(answers, key, cfg)
            sheet.update(estado="ok", aciertos=correct, fallos=wrong, blancos=blank, nota=grade_value)
    data["dni_repetidos"] = _mark_duplicate_dnis(data.get("hojas", []), data.get("examenes"))
    return data


def _duplicate_dnis(sheets, exams=None):
    return _mark_duplicate_dnis(sheets, exams)


def save_results(output, data):
    """Rewrite internal JSON files and the master Excel from already read data."""
    output = Path(output)
    with internals.output_lock(output):
        migrated = internals.migrate_legacy(output)
        internal = internals.prepare(output)
        sheets = data.get("hojas", [])
        errors = data.get("errores", [])
        data["dni_repetidos"] = _mark_duplicate_dnis(sheets, data.get("examenes"))
        internals.atomic_write_text(internal / internals.DATA,
                                    json.dumps(data, ensure_ascii=False, indent=2))

        pending = data.get("pendientes", [])
        incidences = []
        for sheet in sheets:
            for incidence in sheet.get("incidencias", []):
                incidences.append({"hoja": sheet.get("hoja", ""), **incidence})
        for error in errors:
            incidences.append({"hoja": error.get("hoja", ""), "codigo": "error",
                               "motivo": error.get("error", ""), "bloqueante": True})
        summary = {
            "migracion": migrated,
            "dni_repetidos": data["dni_repetidos"],
            "hojas_leidas": len(sheets),
            "corregidas": sum(sheet.get("estado") == "ok" for sheet in sheets),
            "respuestas_por_revisar": sum(item.get("campo") != "dni" for item in pending),
            "dni_por_completar": sum(item.get("campo") == "dni" for item in pending),
            "hojas_con_error": errors,
            "sin_clave": sum(sheet.get("estado") == "sin_clave" for sheet in sheets),
            "incidencias": incidences,
        }
        internals.atomic_write_text(internal / internals.SUMMARY,
                                    json.dumps(summary, ensure_ascii=False, indent=2))
        snapshot_path = internal / internals.CONFIG
        if snapshot_path.exists():
            try:
                base = tomllib.loads(snapshot_path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                base = {}
            if base.get("plantillas"):
                snapshot = dict(base)
                for field in ("opciones", "acierto", "fallo", "blanco", "nota_sobre",
                              "ponderacion", "pesos"):
                    if field in data.get("config", {}):
                        snapshot[field] = data["config"][field]
                snapshot["claves"] = {
                    code: info.get("clave_texto", "")
                    for code, info in (data.get("examenes") or {}).items() if code
                }
                snapshot.pop("clave", None)
                write_config_snapshot(snapshot_path, snapshot)
        reports.export_results(output, data)
        return summary


def recalculate_and_export(output, keys=None, scoring=None):
    output = Path(output)
    with internals.output_lock(output):
        data = recalculate_scores(load_data(output), keys, scoring)
        return save_results(output, data)
