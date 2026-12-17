import json
import random
from pathlib import Path

import cv2
from openpyxl import load_workbook
from reportlab.pdfgen import canvas  # noqa: F401  (dependencia de preparar)

from correctest import reports as reports, template as template
from correctest.cli import main
from simular import foto_movil, marcar_dni, rellenar

PDF = Path(__file__).parent.parent / "ejemplo" / "hoja.pdf"


def test_lote_mezclado(tmp_path):
    hojas = {}
    for code, model, block in [("A1", None, None), ("B1", "B", 1), ("A2", "A", 2)]:
        destino = tmp_path / f"{code}.pdf"
        widget = ["--modelo", model, "--bloque", str(block)] if model else []
        assert main(["preparar", str(PDF), str(destino), *widget]) == 0
        hojas[code] = template.load(destino)
        assert hojas[code].code == code
    folder = tmp_path / "ex"
    assert main(["init", *(str(tmp_path / f"{c}.pdf") for c in hojas), "-o", str(folder)]) == 0
    cfg = folder / "examen.toml"
    text = cfg.read_text(encoding="utf-8")
    for code, letra in [("A1", "A"), ("B1", "B"), ("A2", "C")]:
        text = text.replace(f'{code} = "{"?" * 30}"', f'{code} = "{letra * 30}"')
    cfg.write_text(text, encoding="utf-8")

    # cada hoja marca "B" en las 30 preguntas
    todas_b = {(q, 0, 1): 20 for q in range(30)}
    for i, (code, dni) in enumerate([("A1", "12345678Z"), ("B1", "X1234567L"), ("A2", "12345678Z")]):
        p = hojas[code]
        image = marcar_dni(p, rellenar(p, todas_b, random.Random(i)), dni)
        cv2.imwrite(str(folder / "escaneos" / f"{i}.jpg"), foto_movil(image, random.Random(i), giro=i))

    output = tmp_path / "res"
    assert main(["grade", str(folder / "escaneos"), "-c", str(cfg), "-o", str(output)]) == 0
    libro = load_workbook(output / reports.MASTER_WORKBOOK_NAME)
    filas = list(libro["Resumen"].iter_rows(min_row=5, max_row=7, values_only=True))
    notas = [(f[1].split()[0], f[2], round(float(f[6]), 1)) for f in filas]
    assert notas == [("A1", "12345678Z", 0.0), ("B1", "X1234567L", 10.0),
                     ("A2", "12345678Z", 0.0)]
    assert not (output / "notas.csv").exists()
    # el mismo DNI en dos bloques distintos no es un repetido
    assert json.loads((output / ".correctest" / "resumen.json").read_text(encoding="utf-8"))[
        "dni_repetidos"] == []
    assert not (output / "resumen.json").exists()
    # una carpeta por bloque: los modelos A1 y B1 (mismo bloque) comparten bloque_1
    assert (output / "examenes" / "bloque_1" / "12345678Z.xlsx").exists()
    assert not (output / "examenes" / "bloque_1" / "12345678Z.png").exists()
    assert (output / "examenes" / "bloque_1" / "X1234567L.xlsx").exists()
    assert (output / "examenes" / "bloque_2" / "12345678Z.xlsx").exists()
    assert not (output / "examenes" / "bloque_2" / "12345678Z.png").exists()
    assert not (output / "examenes" / "12345678Z.xlsx").exists()
    assert not (output / "examenes" / "bloque_1" / "12345678Z_A1.xlsx").exists()
    for relativa in (("bloque_1", "12345678Z.xlsx"), ("bloque_1", "X1234567L.xlsx"),
                     ("bloque_2", "12345678Z.xlsx")):
        libro = load_workbook(output / "examenes" / relativa[0] / relativa[1])
        assert "Imagen corregida" in libro.sheetnames
        assert len(libro["Imagen corregida"]._images) == 1
