"""Drawing helpers shared by sheet preparation and generation."""
import io

import cv2
from reportlab.lib.utils import ImageReader

from . import design as d
from .i18n import t as translate


def draw_text(canvas, x, y, text, height, size=8, font="Times-Roman"):
    canvas.setFont(font, size)
    canvas.drawString(x, height - y, text)


def draw_box(canvas, box, height):
    x0, y0, x1, y1 = box
    canvas.rect(x0, height - y1, x1 - x0, y1 - y0)


def draw_marks(canvas, width, height, code):
    for ident, x, y in d.marks(width, height, code):
        mark = cv2.aruco.generateImageMarker(d.MARK_DICTIONARY, ident, 240)
        png = io.BytesIO(cv2.imencode(".png", mark)[1].tobytes())
        canvas.drawImage(ImageReader(png), x, height - y - d.MARK_SIDE, d.MARK_SIDE, d.MARK_SIDE)


def draw_dni(canvas, height):
    canvas.setLineWidth(0.7)
    draw_text(canvas, 84, 695, translate("DNI / NIE: escríbelo arriba y rellena una casilla por columna y la letra."),
              height, 9, "Times-Bold")
    for x in [d.NIE_BOXES[0][0]] + [col[0][0] for col in d.DIGIT_BOXES]:
        canvas.rect(x - 2, height - 713, 12.5, 13)
    for box, letter in zip(d.NIE_BOXES, "XYZ"):
        draw_box(canvas, box, height)
        draw_text(canvas, box[0] - 9, box[3] - 1, letter, height)
    for col in d.DIGIT_BOXES:
        for box in col:
            draw_box(canvas, box, height)
    for number, box in enumerate(d.DIGIT_BOXES[-1]):
        draw_text(canvas, box[2] + 6, box[3] - 1, str(number), height)
    draw_text(canvas, 300, 711, translate("Letra"), height, 9, "Times-Bold")
    for box, letter in zip(d.LETTER_BOXES, d.DNI_LETTERS_ORDER):
        draw_box(canvas, box, height)
        draw_text(canvas, box[2] + 3, box[3] - 1, letter, height)
