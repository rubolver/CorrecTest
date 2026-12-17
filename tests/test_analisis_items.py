import numpy as np
import pytest
from openpyxl import Workbook

from correctest import i18n, reports as reports


@pytest.fixture(autouse=True)
def _idioma_castellano():
    i18n.set_language("es")
    yield
    i18n.set_language("es")


def _datos(answers, key="ABCD", options="ABCD", code="A1"):
    return {
        "config": {"opciones": options},
        "examenes": {
            code: {
                "codigo": code,
                "opciones": options,
                "clave": list(key),
                "clave_texto": key,
            }
        },
        "hojas": [
            {
                "codigo": code,
                "estado": "ok",
                "incidencias": [],
                "respuestas": fila,
            }
            for fila in answers
        ],
    }


def _hoja_items(data):
    wb = Workbook()
    wb.remove(wb.active)
    reports._write_items_sheet(wb, data)
    return wb["Análisis de ítems"]


def _valores(ws):
    return [fila for fila in ws.iter_rows(values_only=True)]


def _resumen_fiabilidad(ws):
    values = _valores(ws)
    indice = next(i for i, fila in enumerate(values)
                  if fila and fila[0] == "Fiabilidad por examen (KR-20)")
    return values[indice + 1][:4], values[indice + 2][:4]


def test_kr20_valor_conocido_y_casos_no_calculables():
    matriz = np.array([
        [1, 1, 1, 1],
        [1, 1, 1, 0],
        [1, 1, 0, 0],
        [1, 0, 0, 0],
        [0, 0, 0, 0],
    ], dtype=float)
    assert reports._kr20(matriz) == 0.8
    assert reports._kr20(np.array([[1], [0]], dtype=float)) is None
    assert reports._kr20(np.array([[1, 0, 1]], dtype=float)) is None
    assert reports._kr20(np.array([[1, 1], [1, 1]], dtype=float)) is None


def test_informe_incluye_fiabilidad_y_avisos_de_distractores():
    ws = _hoja_items(_datos([
        ["A", "B", "C", "D"],
        ["A", "B", "C", "A"],
        ["A", "B", "A", "A"],
        ["A", "C", "B", "A"],
        ["B", "A", "A", "B"],
    ]))
    assert [celda.value for celda in ws[4]] == [
        "Examen", "Pregunta", "Respuestas correctas", "Dificultad (% aciertos)",
        "Discriminación", "A", "B", "C", "D", "En blanco", "Avisos"]

    items = list(ws.iter_rows(min_row=5, max_row=8, values_only=True))
    assert items[0] == ("A1", 1, "A", 80.0, 0.51, 4, 1, 0, 0, 0,
                        "Distractores sin elecciones: C, D")
    assert items[1] == ("A1", 2, "B", 60.0, 0.72, 1, 3, 1, 0, 0,
                        "Distractor sin elecciones: D")
    assert items[2] == ("A1", 3, "C", 40.0, 0.72, 2, 1, 2, 0, 0,
                        "Distractor sin elecciones: D")
    assert items[3] == ("A1", 4, "D", 20.0, 0.51, 3, 1, 0, 1, 0,
                        "Distractor sin elecciones: C")

    cabecera, fila = _resumen_fiabilidad(ws)
    assert cabecera == ("Examen", "Hojas evaluadas", "Ítems válidos", "Fiabilidad (KR-20)")
    assert fila == ("A1", 5, 4, 0.8)


def test_informe_avisa_de_discriminacion_baja():
    ws = _hoja_items(_datos([
        ["B", "B", "C", "D"],
        ["B", "B", "C", "A"],
        ["A", "A", "A", "A"],
        ["B", "B", "A", "A"],
    ], code="B1"))
    items = list(ws.iter_rows(min_row=5, max_row=8, values_only=True))
    assert items[0][10] == "Discriminación baja (< 0,20); Distractores sin elecciones: C, D"
    assert items[1][10] == "Discriminación baja (< 0,20); Distractores sin elecciones: C, D"
    assert items[2][10] == "Distractores sin elecciones: B, D"
    assert items[3][10] == "Distractores sin elecciones: B, C"


def test_informe_muestra_no_calculable_si_no_hay_fiabilidad():
    ws = _hoja_items(_datos([["A", "B"]], key="AB", options="AB"))
    cabecera, fila = _resumen_fiabilidad(ws)
    assert cabecera == ("Examen", "Hojas evaluadas", "Ítems válidos", "Fiabilidad (KR-20)")
    assert fila == ("A1", 1, 2, "No calculable")


def test_traducciones_nuevas_en_tres_idiomas():
    keys = [
        "Avisos",
        "Dificultad = porcentaje de aciertos. Discriminación = correlación entre acertar esta pregunta y acertar el resto. Avisos: discriminación baja (< 0,20) y distractores sin elecciones. Fiabilidad = KR-20 por examen. Solo se incluyen exámenes con respuestas correctas y sin respuestas pendientes.",
        "Discriminación baja (< 0,20)",
        "Distractor sin elecciones: {opciones}",
        "Distractores sin elecciones: {opciones}",
        "Fiabilidad por examen (KR-20)",
        "Hojas evaluadas",
        "Ítems válidos",
        "Fiabilidad (KR-20)",
        "No calculable",
        "La fiabilidad KR-20 usa la varianza poblacional de las puntuaciones totales y solo se calcula con al menos 2 ítems y 2 hojas con varianza no nula.",
    ]
    assert i18n.t("Avisos") == "Avisos"
    i18n.set_language("en")
    assert i18n.t("Avisos") == "Warnings"
    assert i18n.t("Discriminación baja (< 0,20)") == "Low discrimination (< 0.20)"
    assert i18n.t("Distractor sin elecciones: {opciones}", opciones="D") == \
        "Distractor with no selections: D"
    for key in keys:
        assert i18n.t(key) != key
    i18n.set_language("eu")
    assert i18n.t("Avisos") == "Oharrak"
    for key in keys:
        assert i18n.t(key) != key
