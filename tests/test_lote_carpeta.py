import json
import random

import cv2
from PIL import Image

from correctest import correction, design, generator, template
from simular import marcar_dni, rellenar


def _dni(number):
    digits = str(number).zfill(8)
    return digits + design.DNI_LETTERS[int(digits) % 23]


def _filled_sheet(template, seed, dni):
    marks = {(q, 0, 0): 25 for q in range(len(template.questions))}
    return marcar_dni(template, rellenar(template, marks, random.Random(seed)), dni)


def test_folder_accepts_individual_and_batch_pdf_and_photos(tmp_path):
    plantilla_pdf = tmp_path / "A1.pdf"
    generator.generate_template(plantilla_pdf, "A", 1, None, 4)
    loaded = template.load(plantilla_pdf)
    config = tmp_path / "examen.toml"
    config.write_text(
        'plantillas = ["A1.pdf"]\n'
        'opciones = "ABCD"\n'
        "acierto = 1.0\nfallo = -0.3333333333\nblanco = 0.0\nnota_sobre = 10.0\n"
        '[claves]\nA1 = "AAAA"\n', encoding="utf-8")

    escaneos = tmp_path / "escaneos"
    escaneos.mkdir()
    images = [_filled_sheet(loaded, i, _dni(12345670 + i)) for i in range(5)]

    # Un PDF de dos páginas: cada página es una hoja independiente del lote.
    Image.fromarray(images[0]).save(
        escaneos / "lote.pdf", "PDF", resolution=200, save_all=True,
        append_images=[Image.fromarray(images[1])])
    # Un documento PDF individual de una página.
    Image.fromarray(images[2]).save(escaneos / "individual.pdf", "PDF", resolution=200)
    # Fotos individuales, con extensiones distintas.
    assert cv2.imwrite(str(escaneos / "foto.jpg"), images[3])
    assert cv2.imwrite(str(escaneos / "foto.png"), images[4])

    output = tmp_path / "resultados"
    resumen = correction.grade(config, escaneos, output)
    assert resumen["hojas_leidas"] == 5
    assert resumen["corregidas"] == 5
    assert resumen["hojas_con_error"] == []
    assert resumen["sin_clave"] == 0

    data = json.loads((output / ".correctest" / "datos.json").read_text(encoding="utf-8"))
    documentos = {(h["documento"], h["pagina"]) for h in data["hojas"]}
    assert documentos == {
        ("lote.pdf", 1), ("lote.pdf", 2), ("individual.pdf", 1),
        ("foto.jpg", 1), ("foto.png", 1),
    }
    assert all(h["estado"] == "ok" and h["nota"] == 10.0 for h in data["hojas"])
