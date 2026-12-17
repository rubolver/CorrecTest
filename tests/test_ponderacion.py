import json

import pytest

from correctest import correction as correction, gui, reports as reports
from correctest.cli import main


def _datos(weighting="igual", weights=None):
    exams = {
        "A1": {"codigo": "A1", "modelo": "A", "bloque": 1, "items": 10, "opciones": "ABCD"},
        "A2": {"codigo": "A2", "modelo": "A", "bloque": 2, "items": 30, "opciones": "ABCD"},
        "B1": {"codigo": "B1", "modelo": "B", "bloque": 1, "items": 20, "opciones": "ABCD"},
    }
    hojas = [
        {"hoja": "h1.jpg", "codigo": "A1", "dni": "11111111H", "estado": "ok", "nota": 5.0},
        {"hoja": "h2.jpg", "codigo": "A2", "dni": "11111111H", "estado": "ok", "nota": 9.0},
        {"hoja": "h3.jpg", "codigo": "A1", "dni": "22222222J", "estado": "ok", "nota": 6.5},
        {"hoja": "h4.jpg", "codigo": "A1", "dni": "33333333P", "estado": "ok", "nota": 5.0},
        {"hoja": "h5.jpg", "codigo": "A2", "dni": "33333333P", "estado": "pendiente", "nota": None},
        {"hoja": "h6.jpg", "codigo": "A1", "dni": "44444444A", "estado": "sin_clave", "nota": None},
    ]
    config = {"opciones": "ABCD", "acierto": 1.0, "fallo": -1 / 3, "blanco": 0.0,
              "nota_sobre": 10.0, "ponderacion": weighting, "pesos": weights or {}}
    return {"version": 1, "config": config, "examenes": exams, "hojas": hojas,
            "errores": [], "pendientes": [], "dni_repetidos": []}


def _finales(data):
    _, filas = reports.student_table(data)
    return {fila[0]: fila[-1] for fila in filas}


def test_media_simple_por_defecto():
    assert _finales(_datos()) == {"11111111H": 7.0, "22222222J": 6.5, "33333333P": 5.0,
                                  "44444444A": ""}
    data = _datos()
    del data["config"]["ponderacion"]
    assert _finales(data)["11111111H"] == 7.0


def test_ponderacion_por_numero_de_preguntas():
    finales = _finales(_datos("preguntas"))
    # A1 (10 preguntas) = 5 y A2 (30 preguntas) = 9 -> (50 + 270) / 40 = 8
    assert finales["11111111H"] == 8.0
    assert finales["22222222J"] == 6.5  # solo un examen disponible: no cambia
    assert finales["33333333P"] == 5.0  # A2 pendiente no cuenta


def test_pesos_personalizados():
    assert _finales(_datos("manual", {"A1": 1, "A2": 3}))["11111111H"] == 8.0
    assert _finales(_datos("manual", {"A1": 3, "A2": 1}))["11111111H"] == 6.0
    assert _finales(_datos("manual", {"A1": 2, "A2": 1}))["11111111H"] == 6.33
    assert _finales(_datos("manual", {"A1": 0, "A2": 5}))["11111111H"] == 9.0
    assert _finales(_datos("manual", {"A1": 0}))["22222222J"] == ""


def test_pesos_invalidos():
    exams = {"A1": _datos()["examenes"]["A1"]}
    with pytest.raises(ValueError, match="negativo"):
        reports.student_final_grade({"A1": 5.0}, ["A1"], exams,
                                  {"ponderacion": "manual", "pesos": {"A1": -1}})
    with pytest.raises(ValueError, match="sumar más de cero"):
        reports.student_final_grade({"A1": 5.0}, ["A1"], exams,
                                  {"ponderacion": "manual", "pesos": {"A1": 0}})
    with pytest.raises(ValueError, match="número"):
        reports.student_final_grade({"A1": 5.0}, ["A1"], exams,
                                  {"ponderacion": "manual", "pesos": {"A1": "abc"}})
    with pytest.raises(ValueError, match="ponderación"):
        reports.student_final_grade({"A1": 5.0}, ["A1"], exams, {"ponderacion": "otra"})


def test_descripcion_ponderacion():
    assert "media aritmética" in reports.weighting_description(_datos())
    assert "número total de preguntas" in reports.weighting_description(_datos("preguntas"))
    assert "A1: 2" in reports.weighting_description(_datos("manual", {"A1": 2, "A2": 1}))


def test_recalcular_guarda_y_aplica_ponderacion(tmp_path):
    data = _datos()
    for hoja in data["hojas"]:
        items = data["examenes"][hoja["codigo"]]["items"]
        hoja["clave"] = ["A"] * items
        hoja["respuestas"] = [None] * items if hoja["estado"] == "pendiente" else ["A"] * items
    (tmp_path / "datos.json").write_text(json.dumps(data), encoding="utf-8")
    correction.recalculate_and_export(tmp_path, {"A1": "A" * 10, "A2": "A" * 30, "B1": "A" * 20},
                                     {"ponderacion": "manual", "pesos": {"A1": 3, "A2": 1}})
    assert not (tmp_path / "datos.json").exists()
    assert (tmp_path / ".correctest" / "datos.json").is_file()
    guardado = correction.load_data(tmp_path)
    assert guardado["config"]["ponderacion"] == "manual"
    assert guardado["config"]["pesos"] == {"A1": 3.0, "A2": 1.0}
    from openpyxl import load_workbook
    _, filas = reports.student_table(guardado)
    finales = {fila[0]: fila[-1] for fila in filas}
    assert finales["22222222J"] == 10.0
    libro = load_workbook(tmp_path / reports.MASTER_WORKBOOK_NAME)
    assert "pesos personalizados" in libro["Alumnos"].cell(2, 1).value


def test_config_toml_y_cli_ponderacion(tmp_path):
    plantillas = []
    for code, model, block, items in (("A1", "A", 1, 4), ("A2", "A", 2, 6)):
        pdf = tmp_path / f"{code}.pdf"
        assert main(["generar", str(pdf), "--modelo", model, "--bloque", str(block),
                     "--items", str(items)]) == 0
        plantillas.append((pdf, code, items, "ABCD"))
    scoring = dict(gui.DEFAULT_SCORING, ponderacion="manual", pesos={"A1": 2, "A2": 1})
    text = gui._config_toml([p for p, *_ in plantillas], plantillas, {"A1": "", "A2": ""},
                             scoring)
    cfg = tmp_path / "correccion.toml"
    cfg.write_text(text, encoding="utf-8")
    loaded = correction.load_config(cfg)
    assert loaded["ponderacion"] == "manual"
    assert loaded["pesos"] == {"A1": 2.0, "A2": 1.0}
