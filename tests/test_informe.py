import json
import random
from pathlib import Path

import cv2
from openpyxl import load_workbook

from correctest import correction as correction, reports as reports, template as template
from correctest.cli import main
from simular import degradar, marcar_dni, rellenar

PDF = Path(__file__).parent.parent / "ejemplo" / "hoja_preparada.pdf"


def _escaneo(p, marcas, dni, rng):
    image = marcar_dni(p, rellenar(p, marcas, rng), dni)
    return degradar(image, rng)


def test_lote_sin_clave_y_notas_finales(tmp_path):
    plantilla_pdf = tmp_path / "B2.pdf"
    assert main(["generar", str(plantilla_pdf), "--modelo", "B", "--bloque", "2",
                 "--items", "12"]) == 0
    work = tmp_path / "examen"
    assert main(["init", str(plantilla_pdf), "-o", str(work)]) == 0
    cfg = work / "examen.toml"
    cfg.write_text(cfg.read_text(encoding="utf-8").replace("?" * 12, ""), encoding="utf-8")

    p = template.load(plantilla_pdf)
    rng = random.Random(4)
    # alumno 1: todo A; alumno 2: 6 aciertos, 3 fallos y 3 en blanco con clave A
    marcas1 = {(q, 0, 0): 25 for q in range(12)}
    marcas2 = {**{(q, 0, 0): 25 for q in range(6)}, **{(q, 0, 1): 25 for q in range(6, 9)}}
    for i, (marcas, dni) in enumerate([(marcas1, "12345678Z"), (marcas2, "X1234567L")]):
        cv2.imwrite(str(work / "escaneos" / f"hoja{i}.png"), _escaneo(p, marcas, dni, rng))

    output = tmp_path / "resultados"
    assert main(["grade", str(work / "escaneos"), "-c", str(cfg), "-o", str(output)]) == 2

    maestro = output / reports.MASTER_WORKBOOK_NAME
    assert maestro.exists()
    for name in ("resumen.xlsx", "notas.csv", "alumnos.csv", "respuestas.csv", "items.csv",
                   "errores.csv", "datos.json", "resumen.json", "correccion.toml",
                   "correcciones.csv", "control"):
        assert not (output / name).exists()
    for name in ("datos.json", "resumen.json", "control"):
        assert (output / ".correctest" / name).exists()
    for dni in ("12345678Z", "X1234567L"):
        assert (output / "examenes" / "bloque_2" / f"{dni}.xlsx").exists()
        assert not (output / "examenes" / "bloque_2" / f"{dni}.png").exists()
    wb = load_workbook(maestro)
    assert {"Resumen", "Alumnos", "Respuestas", "Análisis de ítems", "Incidencias"} <= \
        set(wb.sheetnames)
    filas = list(wb["Resumen"].iter_rows(min_row=5, max_row=6, values_only=True))
    assert [f[2] for f in filas] == ["12345678Z", "X1234567L"]
    assert all(f[7] == "Sin respuestas correctas" for f in filas)
    assert [f[9] for f in filas] == [
        "examenes/bloque_2/12345678Z.xlsx", "examenes/bloque_2/X1234567L.xlsx"]
    wb_ind = load_workbook(output / "examenes" / "bloque_2" / "12345678Z.xlsx")
    assert "Imagen corregida" in wb_ind.sheetnames
    assert len(wb_ind["Imagen corregida"]._images) == 1
    detalle = list(wb_ind["Respuestas"].iter_rows(min_row=4, max_row=7, values_only=True))
    assert detalle[0] == (1, "A", "—", "Sin respuestas correctas")

    resumen = correction.recalculate_and_export(
        output, {"B2": "A" * 12}, {"acierto": 1, "fallo": -1 / 3, "blanco": 0, "nota_sobre": 10})
    assert resumen["corregidas"] == 2 and resumen["sin_clave"] == 0

    wb = load_workbook(maestro)
    filas = list(wb["Resumen"].iter_rows(min_row=5, max_row=6, values_only=True))
    assert [f[6] for f in filas] == [10, 4.17]
    assert all(f[7] == "Corregida" for f in filas)
    alumnos = list(wb["Alumnos"].iter_rows(min_row=5, max_row=6, values_only=True))
    assert alumnos == [("12345678Z", 10, 10), ("X1234567L", 4.17, 4.17)]
    hoja_items = wb["Análisis de ítems"]
    assert [c.value for c in hoja_items[4]] == [
        "Examen", "Pregunta", "Respuestas correctas", "Dificultad (% aciertos)", "Discriminación",
        "A", "B", "C", "D", "En blanco", "Avisos"]
    items = list(hoja_items.iter_rows(min_row=5, max_row=16, values_only=True))
    assert items[0][:5] == ("B2", 1, "A", 100.0, None)
    assert items[0][5:10] == (2, 0, 0, 0, 0)
    # Pregunta 7: un alumno acierta y el otro falla; pregunta 10: uno acierta y el otro la deja en blanco.
    assert items[6][:5] == ("B2", 7, "A", 50.0, 1.0)
    assert items[6][5:10] == (1, 1, 0, 0, 0)
    assert items[9][:5] == ("B2", 10, "A", 50.0, 1.0)
    assert items[9][5:10] == (1, 0, 0, 0, 1)

    wb_ind = load_workbook(output / "examenes" / "bloque_2" / "X1234567L.xlsx")
    assert len(wb_ind["Imagen corregida"]._images) == 1
    detalle = list(wb_ind["Respuestas"].iter_rows(min_row=4, max_row=15, values_only=True))
    resultados = [f[3] for f in detalle]
    assert resultados == ["Acierto"] * 6 + ["Fallo"] * 3 + ["Blanco"] * 3


def test_correccion_con_opciones_personalizadas(tmp_path):
    plantilla_pdf = tmp_path / "C1.pdf"
    assert main(["generar", str(plantilla_pdf), "--modelo", "C", "--bloque", "1",
                 "--items", "4", "--opciones", "3"]) == 0
    p = template.load(plantilla_pdf)
    assert p.layout["opciones"] == "ABC"
    assert all(len(fila) == 4 for pregunta in p.questions for fila in pregunta)

    work = tmp_path / "examen"
    assert main(["init", str(plantilla_pdf), "-o", str(work)]) == 0
    cfg = work / "examen.toml"
    # El TOML conserva la opción global ABCD, pero la plantilla generada manda: ABC.
    cfg.write_text(cfg.read_text(encoding="utf-8").replace("?" * 4, "ABCA"), encoding="utf-8")

    image = p.image.copy()
    for q, col in enumerate([0, 1, 2, 0]):
        x0, y0, x1, y1 = p.questions[q][0][col]
        cv2.rectangle(image, (int(x0 + 1), int(y0 + 1)), (int(x1 - 1), int(y1 - 1)), 20, -1)
    cv2.imwrite(str(work / "escaneos" / "opciones3.png"), image)

    output = tmp_path / "resultados"
    assert main(["grade", str(work / "escaneos"), "-c", str(cfg), "-o", str(output)]) == 2
    libro = load_workbook(output / reports.MASTER_WORKBOOK_NAME)
    fila = list(libro["Resumen"].iter_rows(min_row=5, max_row=5, values_only=True))[0]
    assert (fila[1].split()[0], fila[3], fila[4], fila[6]) == ("C1", 4, 0, 10)
    data = json.loads((output / ".correctest" / "datos.json").read_text(encoding="utf-8"))
    assert data["examenes"]["C1"]["opciones"] == "ABC"
    assert data["hojas"][0]["control"].startswith(".correctest/control/")
    assert not (output / "notas.csv").exists()
    assert not (output / "datos.json").exists()


def test_nombres_individuales():
    hojas = [
        {"hoja": "uno.jpg", "dni": "12345678Z", "codigo": "A1"},
        {"hoja": "dos.jpg", "dni": "12345678Z", "codigo": "A2"},
        {"hoja": "tres.jpg", "dni": "", "codigo": "A1"},
        {"hoja": "cuatro.pdf#1", "dni": "", "codigo": "A1"},
    ]
    assert reports.individual_names(hojas) == [
        "12345678Z_A1", "12345678Z_A2", "sin_dni_tres", "sin_dni_cuatro"]


def test_carpeta_por_bloque():
    exams = {
        "A1": {"bloque": 1}, "B1": {"bloque": 1},
        "A2": {"bloque": 2}, "C1": {"bloque": None},
    }
    assert reports.block_folder({"codigo": "A1"}, exams) == "bloque_1"
    assert reports.block_folder({"codigo": "B1"}, exams) == "bloque_1"
    assert reports.block_folder({"codigo": "A2"}, exams) == "bloque_2"
    assert reports.block_folder({"codigo": "C1"}, exams) == "sin_bloque"
    assert reports.block_folder({"codigo": ""}, {}) == "sin_bloque"


def test_plantilla_original_sigue_cargando():
    p = template.load(PDF)
    assert len(p.questions) == 30 and p.layout is None


def test_master_escapes_formulas_and_lists_every_incidence(tmp_path):
    data = {
        "version": 2,
        "entrada": "lote",
        "config": {"opciones": "ABCD", "acierto": 1.0, "fallo": -1 / 3, "blanco": 0.0,
                   "nota_sobre": 10.0, "ponderacion": "igual", "pesos": {}},
        "examenes": {"A1": {"codigo": "A1", "modelo": "A", "bloque": 1, "items": 1,
                            "opciones": "ABCD", "clave": ["A"], "clave_texto": "A"}},
        "hojas": [
            {"hoja": "=evil.png", "documento": "=evil.png", "pagina": 1, "huella": "h1",
             "codigo": "A1", "dni": "=1+1", "respuestas": ["A"], "aciertos": 1, "fallos": 0,
             "blancos": 0, "nota": 10.0, "estado": "ok", "incidencias": []},
            {"hoja": "b.png", "documento": "b.png", "pagina": 1, "huella": "h2",
             "codigo": "A1", "dni": "+2+2", "respuestas": ["A"], "aciertos": 1, "fallos": 0,
             "blancos": 0, "nota": 10.0, "estado": "ok", "incidencias": [
                 {"codigo": "correccion_manual_invalida", "campo": "1",
                  "motivo": "corrección manual inválida", "valor": "=SUM(A1)", "bloqueante": True},
             ]},
        ],
        "errores": [{"hoja": "roto.pdf", "error": "formato no admitido"}],
        "pendientes": [],
        "dni_repetidos": [],
    }
    reports.export_results(tmp_path, data)
    workbook = load_workbook(tmp_path / reports.MASTER_WORKBOOK_NAME)
    summary = workbook["Resumen"]
    headers = [cell.value for cell in summary[4]]
    assert headers == [
        "Hoja", "Examen", "DNI", "Aciertos", "Fallos", "Blancos", "Nota", "Estado",
        "Incidencias", "Informe individual",
    ]
    row = [cell for cell in summary[5]]
    assert not row[8].value and row[9].value == "examenes/bloque_1/1_1.xlsx"
    for column in (1, 3):
        cell = summary.cell(5, column)
        assert cell.data_type == "s" and not str(cell.value).startswith("=")
    assert "corrección manual inválida: =SUM(A1)" in str(summary.cell(6, 9).value)
    assert "formato no admitido" not in str(summary.cell(6, 9).value)
    incidents = workbook["Incidencias"]
    incident_text = "\n".join(str(cell.value) for row_values in incidents.iter_rows()
                              for cell in row_values if cell.value is not None)
    assert "formato no admitido" in incident_text
    assert "corrección manual inválida: =SUM(A1)" in incident_text
    assert not any(cell.data_type == "f" for sheet in workbook.worksheets
                   for row_values in sheet.iter_rows() for cell in row_values)


def test_sanitize_removes_path_traversal_and_reserved_names():
    assert reports._sanitize("CON") != "CON"
    assert reports._sanitize("..") == "examen"
    assert reports._sanitize("a/b\\c") == "a_b_c"
