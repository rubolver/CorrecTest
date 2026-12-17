import pytest
from openpyxl import Workbook

from correctest import keys as keys


def _xlsx(path, hojas):
    libro = Workbook()
    libro.remove(libro.active)
    for name, filas in hojas.items():
        hoja = libro.create_sheet(name)
        for fila in filas:
            hoja.append(fila)
    libro.save(path)
    return path


def test_xlsx_columnas_por_examen(tmp_path):
    path = _xlsx(tmp_path / "claves.xlsx", {"Claves": [
        ["Pregunta", "A1", "B1"],
        [1, "A", "D"],
        [2, "B", "-"],
        [3, "c", "B"],
        [4, "D", "a"],
    ]})
    result = keys.load_keys(path, {"A1": (4, "ABCD"), "B1": (4, "ABCD")})
    assert result == {"A1": "ABCD", "B1": "D-BA"}


def test_csv_largo_con_codigo_y_celdas_vacias(tmp_path):
    path = tmp_path / "claves.csv"
    path.write_text(
        "Examen;Pregunta;Respuesta correcta\n"
        "A1;1;A\n;2;B\n;3;C\n"
        "B1;1;b\n;2;a\n;3;d\n",
        encoding="utf-8-sig")
    result = keys.load_keys(path, {"A1": (3, "ABCD"), "B1": (3, "ABCD")})
    assert result == {"A1": "ABC", "B1": "BAD"}


def test_csv_una_fila_por_examen(tmp_path):
    path = tmp_path / "claves.csv"
    path.write_text("A1;ABCD\nB1;-BCA\n", encoding="utf-8")
    result = keys.load_keys(path, {"A1": (4, "ABCD"), "B1": (4, "ABCD")})
    assert result == {"A1": "ABCD", "B1": "-BCA"}


def test_csv_columna_unica_y_fila_horizontal(tmp_path):
    vertical = tmp_path / "vertical.csv"
    vertical.write_text("A\nB\n-\nD\n", encoding="utf-8")
    assert keys.load_keys(vertical, {"A1": (4, "ABCD")}) == {"A1": "AB-D"}

    horizontal = tmp_path / "horizontal.csv"
    horizontal.write_text("A,B,C,D\n", encoding="utf-8")
    assert keys.load_keys(horizontal, {"A1": (4, "ABCD")}) == {"A1": "ABCD"}


def test_xlsx_una_hoja_por_examen(tmp_path):
    path = _xlsx(tmp_path / "libro.xlsx", {
        "A1": [["Respuesta"], ["A"], ["B"], ["C"]],
        "B1": [["Respuesta"], ["d"], ["c"], ["b"]],
    })
    result = keys.load_keys(path, {"A1": (3, "ABCD"), "B1": (3, "ABCD")})
    assert result == {"A1": "ABC", "B1": "DCB"}


def test_falta_plantilla_de_una_columna(tmp_path):
    path = _xlsx(tmp_path / "claves.xlsx", {"Hoja1": [
        ["Pregunta", "A1", "B1"],
        [1, "A", "D"],
        [2, "B", "-"],
    ]})
    assert keys.load_keys(path, {"A1": (2, "ABCD")}) == {"A1": "AB"}


def test_errores_de_clave(tmp_path):
    path = tmp_path / "claves.csv"
    path.write_text("Examen;Respuesta\nA1;ABCD\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Examen A1: Las respuestas correctas deben tener 6 caracteres"):
        keys.load_keys(path, {"A1": (6, "ABCD")})

    path.write_text("Examen;Respuesta\nC9;ABCD\n", encoding="utf-8")
    with pytest.raises(ValueError):
        keys.load_keys(path, {"A1": (4, "ABCD")})

    path.write_text("A\nB\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no indica a qué examen"):
        keys.load_keys(path, {"A1": (2, "ABCD"), "B1": (2, "ABCD")})
