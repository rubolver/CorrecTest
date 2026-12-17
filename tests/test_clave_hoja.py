import random

import cv2
import pytest
from PIL import Image

from correctest import generator, i18n, keys, template
from simular import rellenar


@pytest.fixture(autouse=True)
def _spanish():
    i18n.set_language("es")
    yield
    i18n.set_language("es")


def _sentinel_dni(template, image, digits="00000000", letter=False, nie=False):
    boxes_nie, digits_boxes, letter_boxes = template.dni
    if nie:
        x0, y0, x1, y1 = boxes_nie[0]
        cv2.rectangle(image, (round(x0 + 1), round(y0 + 1)),
                      (round(x1 - 1), round(y1 - 1)), 30, -1)
    for column, digit in zip(digits_boxes, digits):
        if digit is None:
            continue
        x0, y0, x1, y1 = column[int(digit)]
        cv2.rectangle(image, (round(x0 + 1), round(y0 + 1)),
                      (round(x1 - 1), round(y1 - 1)), 30, -1)
    if letter:
        x0, y0, x1, y1 = letter_boxes[0]
        cv2.rectangle(image, (round(x0 + 1), round(y0 + 1)),
                      (round(x1 - 1), round(y1 - 1)), 30, -1)
    return image


def _answers(n, text="ABCD"):
    return {(q, 0, "ABCD".index(ch)) for q, ch in enumerate(text[:n])}


def _filled_sheet(tmp_path, items=5, options="ABCD", answer="ABCDA", dni=None, widget=None):
    path = tmp_path / f"plantilla_{items}.pdf"
    layout = generator.generate_template(path, "A", 1, None, items, options=options)
    loaded = template.load(path)
    marks = {(q, 0, "ABCD".index(ch)): 30 for q, ch in enumerate(answer[:items])}
    if widget:
        marks.update(widget)
    image = rellenar(loaded, marks, random.Random(1))
    _sentinel_dni(loaded, image, **(dni or {}))
    return path, loaded, image, layout


@pytest.mark.parametrize("suffix", [".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"])
def test_read_key_from_image_formats(tmp_path, suffix):
    plantilla_path, _plantilla, image, _layout = _filled_sheet(tmp_path)
    sheet = tmp_path / f"sheet{suffix}"
    assert cv2.imwrite(str(sheet), image)
    assert keys.read_key_from_sheet(sheet, {"A1": plantilla_path}) == {"A1": "ABCDA"}


def test_read_key_from_single_page_pdf(tmp_path):
    plantilla_path, _plantilla, image, _layout = _filled_sheet(tmp_path)
    sheet = tmp_path / "sheet.pdf"
    Image.fromarray(image).save(sheet, "PDF", resolution=200)
    assert keys.read_key_from_sheet(sheet, {"A1": plantilla_path}) == {"A1": "ABCDA"}


def test_read_key_from_uppercase_extension(tmp_path):
    plantilla_path, _plantilla, image, _layout = _filled_sheet(tmp_path)
    sheet = tmp_path / "sheet.PNG"
    assert cv2.imwrite(str(tmp_path / "tmp.png"), image)
    (tmp_path / "tmp.png").rename(sheet)
    assert keys.read_key_from_sheet(sheet, {"A1": plantilla_path}) == {"A1": "ABCDA"}


def test_read_key_uses_the_matching_loaded_template(tmp_path):
    plantilla_path, _plantilla, image, _layout = _filled_sheet(tmp_path)
    other = tmp_path / "otra.pdf"
    generator.generate_template(other, "B", 1, None, 5, options="ABCD")
    sheet = tmp_path / "sheet.png"
    assert cv2.imwrite(str(sheet), image)
    assert keys.read_key_from_sheet(sheet, {"A1": plantilla_path, "B1": other}) == {"A1": "ABCDA"}


def test_invalid_sentinel_dni_is_rejected(tmp_path):
    plantilla_path, loaded, image, _layout = _filled_sheet(tmp_path)
    cases = [
        ("00000001", False, False),
        ("00000000", True, False),
        ("00000000", False, True),
        ("0000000", False, False),
    ]
    for digits, letter, nie in cases:
        path = tmp_path / f"bad_{digits}_{letter}_{nie}.png"
        image = rellenar(loaded, {(q, 0, 0): 30 for q in range(5)}, random.Random(1))
        _sentinel_dni(loaded, image, digits=digits, letter=letter, nie=nie)
        assert cv2.imwrite(str(path), image)
        with pytest.raises(ValueError):
            keys.read_key_from_sheet(path, {"A1": plantilla_path})


def test_blank_question_is_an_incidence_with_number(tmp_path):
    plantilla_path, _plantilla, image, _layout = _filled_sheet(tmp_path)
    sheet = tmp_path / "blank.png"
    # Remove the mark of question 2 by rebuilding with an empty answer there.
    loaded = template.load(plantilla_path)
    marks = {(0, 0, 0): 30, (2, 0, 2): 30, (3, 0, 3): 30, (4, 0, 0): 30}
    image = rellenar(loaded, marks, random.Random(1))
    _sentinel_dni(loaded, image)
    assert cv2.imwrite(str(sheet), image)
    with pytest.raises(ValueError) as exc:
        keys.read_key_from_sheet(sheet, {"A1": plantilla_path})
    assert "Pregunta 2" in str(exc.value)
    assert "blanco" in str(exc.value)


def test_x_double_mark_and_x_with_option_are_incidencias(tmp_path):
    plantilla_path, loaded, _image, _layout = _filled_sheet(tmp_path)
    cases = [
        ("x", {(1, 0, 4): 30}, "marcada con X"),
        ("doble", {(1, 0, 0): 30, (1, 0, 1): 30}, "varias opciones"),
        ("incompatible", {(1, 0, 0): 30, (1, 0, 4): 30}, "marcas incompatibles"),
        ("debil", {(1, 0, 0): 190}, "marca débil"),
    ]
    for name, widget, expected in cases:
        sheet = tmp_path / f"{name}.png"
        marks = {(0, 0, 0): 30, (2, 0, 2): 30, (3, 0, 3): 30, (4, 0, 0): 30}
        marks.update(widget)
        image = rellenar(loaded, marks, random.Random(1))
        _sentinel_dni(loaded, image)
        assert cv2.imwrite(str(sheet), image)
        with pytest.raises(ValueError) as exc:
            keys.read_key_from_sheet(sheet, {"A1": plantilla_path})
        assert "Pregunta 2" in str(exc.value)
        assert expected in str(exc.value)


def test_key_sheet_rejections(tmp_path):
    plantilla_path, _plantilla, image, _layout = _filled_sheet(tmp_path)
    sheet = tmp_path / "sheet.png"
    assert cv2.imwrite(str(sheet), image)
    with pytest.raises(ValueError):
        keys.read_key_from_sheet(sheet, {})
    with pytest.raises(ValueError):
        keys.read_key_from_sheet(tmp_path / "no_existe.png", {"A1": plantilla_path})
    bad = tmp_path / "sheet.gif"
    bad.write_bytes(b"GIF89a")
    with pytest.raises(ValueError):
        keys.read_key_from_sheet(bad, {"A1": plantilla_path})
    corrupt = tmp_path / "roto.png"
    corrupt.write_bytes(b"no es imagen")
    with pytest.raises(ValueError):
        keys.read_key_from_sheet(corrupt, {"A1": plantilla_path})

    # A different exam than the only loaded template.
    other = tmp_path / "B1.pdf"
    generator.generate_template(other, "B", 1, None, 5)
    other_plantilla = template.load(other)
    other_image = rellenar(other_plantilla, {(q, 0, 0): 30 for q in range(5)}, random.Random(1))
    _sentinel_dni(other_plantilla, other_image)
    other_sheet = tmp_path / "B.png"
    assert cv2.imwrite(str(other_sheet), other_image)
    with pytest.raises(ValueError):
        keys.read_key_from_sheet(other_sheet, {"A1": plantilla_path})


def test_multi_page_pdf_is_rejected(tmp_path):
    plantilla_path, _plantilla, image, _layout = _filled_sheet(tmp_path)
    pdf = tmp_path / "dos.pdf"
    image = Image.fromarray(image)
    image.save(pdf, "PDF", resolution=200, save_all=True, append_images=[image])
    with pytest.raises(ValueError) as exc:
        keys.read_key_from_sheet(pdf, {"A1": plantilla_path})
    assert "una sola página" in str(exc.value)
