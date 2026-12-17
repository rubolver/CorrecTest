"""Add corner marks and DNI boxes to an existing sheet."""
import io
import re

import numpy as np
import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from . import drawing
from . import design as d
from .i18n import t


def _free_zones(path):
    page = pdfium.PdfDocument(str(path))[0]
    image = np.array(page.render(scale=1, grayscale=True).to_numpy()).squeeze()
    height, width = image.shape
    zones = [d.DNI_ZONE] + [(x - 4, y - 4, x + d.MARK_SIDE + 4, y + d.MARK_SIDE + 4)
                            for _, x, y in d.marks(width, height)]
    return all(image[int(y0):int(y1), int(x0):int(x1)].min(initial=255) > 200
               for x0, y0, x1, y1 in zones)


def _read_header(path):
    """Return (model, block, "DNI:" label box or None) based on the page text."""
    text_page = pdfium.PdfDocument(str(path))[0].get_textpage()
    content = "".join(chr(pdfium.raw.FPDFText_GetUnicode(text_page, i))
                      for i in range(text_page.count_chars()))
    match = re.search(r"MODELO\s+([A-Z])\b.{0,15}?BLOQUE\s+(\d+)", content, re.I | re.S)
    label = None
    position = content.find("DNI:")
    if position >= 0:
        boxes = [text_page.get_charbox(i, loose=True) for i in range(position, position + 4)]
        label = (min(c[0] for c in boxes), min(c[1] for c in boxes),
                 max(c[2] for c in boxes), max(c[3] for c in boxes))
    return (match[1].upper(), int(match[2])) if match else (None, None), label


def prepare(input_path, output_path, model=None, block=None):
    """Return the code (for example "A1") written in the marks."""
    reader = PdfReader(str(input_path))
    page = reader.pages[0]
    width, height = float(page.mediabox.width), float(page.mediabox.height)
    if abs(width - 595) > 5 or abs(height - 842) > 5:
        raise ValueError(t("La hoja debe ser A4 vertical."))
    if not _free_zones(input_path):
        raise ValueError(t("No hay sitio libre en las esquinas o al pie de la hoja "
                           "(o la hoja ya está preparada)."))

    (read_model, read_block), label = _read_header(input_path)
    model, block = (model or read_model), (block or read_block)
    if not model or not block:
        raise ValueError(t("No encuentro 'MODELO X – BLOQUE N' en la hoja: usa --modelo y --bloque."))
    code = d.code(model.upper(), int(block))

    buffer = io.BytesIO()
    canvas_obj = canvas.Canvas(buffer, pagesize=(width, height))
    if label:  # the DNI boxes are already at the bottom
        left, bottom, right, top = label
        canvas_obj.setFillColorRGB(1, 1, 1)
        canvas_obj.rect(left - 2, bottom - 2, right - left + 4, top - bottom + 4, stroke=0, fill=1)
        canvas_obj.setFillColorRGB(0, 0, 0)
    drawing.draw_marks(canvas_obj, width, height, code)
    drawing.draw_dni(canvas_obj, height)
    canvas_obj.save()

    writer = PdfWriter()
    writer.add_page(page)
    buffer.seek(0)
    writer.pages[0].merge_page(PdfReader(buffer).pages[0])
    with open(output_path, "wb") as handle:
        writer.write(handle)
    return d.name(code)
