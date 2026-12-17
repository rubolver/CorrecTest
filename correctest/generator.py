"""Generate new answer sheets ready to print and grade with the application."""
import json
import math
import os
import tempfile
from pathlib import Path

from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

from . import drawing
from . import design as d
from .i18n import t
from .resources import resource_path

LAYOUT_PREFIX = "CORRECTEST_LAYOUT_V1:"
A4_WIDTH = 595.28
A4_HEIGHT = 841.89
DEFAULT_ITEMS = 30
MAX_ITEMS = 50
MAX_PER_BLOCK = 10
LOGO_EXTENSIONS = {".png", ".jpg", ".jpeg"}
OPTIONS = "ABCD"
AVAILABLE_OPTIONS = "ABCDE"
MIN_OPTIONS = 2
MAX_OPTIONS = 5

X_START = 112.1
COLUMN_STEP = 19.3
BLOCK_GAP = 153.5
Y_FIRST_ROW = 253.4
QUESTION_STEP = 45.0
ROW_GAP = 14.7
BOX_SIDE = 8.5
Y_COLUMN_HEADER = 238.0
LOGO_X = 62.0
LOGO_Y = 18.0
LOGO_HEIGHT = 62.0
LOGO_MAX_WIDTH = 92.0
HEADER_WIDTH = 345.0

DEFAULT_INSTRUCTIONS = [
    "Rellena con negro la respuesta deseada.",
    "Si has rellenado una opción pero has cambiado de opinión, rellena la segunda fila de la pregunta.",
    "Si has rellenado una respuesta pero quieres invalidarla, rellena la columna X.",
]


def default_instructions():
    return [t(line) for line in DEFAULT_INSTRUCTIONS]


def normalize_instructions(instructions):
    if instructions is None:
        return default_instructions()
    if isinstance(instructions, str):
        lines = instructions.splitlines()
    else:
        lines = list(instructions)
    lines = [str(line).strip() for line in lines if str(line).strip()]
    return lines or default_instructions()


def _validate(model, block, items):
    model = str(model).strip().upper()
    if model not in list(d.MODELS):
        raise ValueError(t("El modelo debe ser una letra de {primera} a {ultima}.",
                           primera=d.MODELS[0], ultima=d.MODELS[-1]))
    if block in (None, ""):
        block = None
    else:
        try:
            block = int(block)
        except (TypeError, ValueError):
            raise ValueError(t("El bloque debe ser un número de 1 a {max}.", max=d.BLOCKS)) from None
        if not 1 <= block <= d.BLOCKS:
            raise ValueError(t("El bloque debe ser un número de 1 a {max}.", max=d.BLOCKS))
    try:
        items = int(items)
    except (TypeError, ValueError):
        raise ValueError(t("La cantidad de ítems debe ser un número de 1 a {max}.",
                           max=MAX_ITEMS)) from None
    if not 1 <= items <= MAX_ITEMS:
        raise ValueError(t("La cantidad de ítems debe estar entre 1 y {max}.", max=MAX_ITEMS))
    return model, block, items


def normalize_options(options):
    """Accept a number of options (2-5) or the letters (for example 'AB', 'ABCDE')."""
    if isinstance(options, int) and not isinstance(options, bool):
        number = options
    elif isinstance(options, str):
        text = options.strip().upper()
        if text.isdigit():
            number = int(text)
        else:
            if not MIN_OPTIONS <= len(text) <= MAX_OPTIONS or \
                    text != AVAILABLE_OPTIONS[:len(text)]:
                raise ValueError(t("Las opciones de respuesta deben ser entre 2 y 5 "
                                   "(A-B, A-C, A-D o A-E)."))
            number = len(text)
    else:
        raise ValueError(t("Las opciones de respuesta deben ser un número de 2 a 5."))
    if not MIN_OPTIONS <= number <= MAX_OPTIONS:
        raise ValueError(t("Las opciones de respuesta deben estar entre {min} y "
                           "{max} (A, B, C, D, E).", min=MIN_OPTIONS, max=MAX_OPTIONS))
    return AVAILABLE_OPTIONS[:number]


def distribution(items):
    """Split items into blocks of at most 10, as balanced as possible."""
    blocks = math.ceil(items / MAX_PER_BLOCK)
    base, extra = divmod(items, blocks)
    result, start = [], 0
    for index in range(blocks):
        count = base + (1 if index < extra else 0)
        result.append(list(range(start, start + count)))
        start += count
    return result


def _grid_geometry(n_blocks, columns_per_question):
    if n_blocks <= 3:
        return X_START, COLUMN_STEP, BLOCK_GAP
    left, right = 40.0, 555.0
    available = right - left
    minimum_gap = 24.0
    max_width = (available - n_blocks * BOX_SIDE
                 - (n_blocks - 1) * minimum_gap) / (n_blocks * max(columns_per_question - 1, 1))
    step = min(COLUMN_STEP, max_width)
    block_width = (columns_per_question - 1) * step + BOX_SIDE
    gap = (available - n_blocks * block_width) / (n_blocks - 1)
    return left, step, block_width + gap


def question_boxes(items, options=OPTIONS):
    options = normalize_options(options)
    n_columns = len(options) + 1
    blocks = distribution(items)
    x_start, column_step, block_gap = _grid_geometry(len(blocks), n_columns)
    questions = []
    for block_index, block_questions in enumerate(blocks):
        bx = x_start + block_index * block_gap
        for index in range(len(block_questions)):
            rows = []
            for row in range(2):
                y = Y_FIRST_ROW + index * QUESTION_STEP + row * ROW_GAP
                rows.append([
                    [round(bx + column * column_step, 3), round(y, 3),
                     round(bx + column * column_step + BOX_SIDE, 3), round(y + BOX_SIDE, 3)]
                    for column in range(n_columns)
                ])
            questions.append(rows)
    return questions


def _optional_text(text):
    return str(text or "").strip().upper()


def _validate_text(text, field):
    try:
        str(text).encode("cp1252")
    except UnicodeEncodeError:
        raise ValueError(t("El texto de {campo} contiene caracteres no admitidos.",
                           campo=t(field))) from None
    return text


def build_layout(model, block, items, options=OPTIONS, instructions=None,
                 subject=None, session=None):
    model, block, items = _validate(model, block, items)
    options = normalize_options(options)
    code_value = d.code(model, block if block is not None else 1)
    subject = _validate_text(_optional_text(subject), "asignatura")
    session = _validate_text(_optional_text(session), "convocatoria")
    instructions_norm = normalize_instructions(instructions)
    _validate_text("\n".join(instructions_norm), "instrucciones")
    return {
        "version": 1,
        "tipo": "examen-omr-plantilla",
        "modelo": model,
        "bloque": block,
        "codigo": d.name(code_value),
        "opciones": options,
        "items": items,
        "asignatura": subject,
        "convocatoria": session,
        "instrucciones": instructions_norm,
        "preguntas": question_boxes(items, options),
        "dni": {
            "nie": [list(box) for box in d.NIE_BOXES],
            "digitos": [[list(box) for box in col] for col in d.DIGIT_BOXES],
            "letra": [list(box) for box in d.LETTER_BOXES],
        },
        "zona_dni": list(d.DNI_ZONE),
    }


def _wrap(text, font, size, max_width):
    lines, current = [], ""
    for word in text.split():
        while pdfmetrics.stringWidth(word, font, size) > max_width:
            if current:
                lines.append(current)
                current = ""
            cut = len(word)
            while cut > 1 and pdfmetrics.stringWidth(word[:cut], font, size) > max_width:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        candidate = f"{current} {word}".strip()
        if current and pdfmetrics.stringWidth(candidate, font, size) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def _instruction_lines(instructions):
    lines = []
    for instruction in instructions:
        for index, part in enumerate(_wrap(instruction, "Times-Roman", 9.5, 430)):
            lines.append((index == 0, part))
    if len(lines) > 4:
        raise ValueError(t("Las instrucciones son demasiado largas: deben ocupar como máximo 4 líneas."))
    return lines


def _logo_path(logo=None):
    if logo:
        return Path(logo)
    return resource_path("logo_EHU.png")


def _validate_logo(logo=None):
    path = _logo_path(logo)
    if logo and path.suffix.lower() not in LOGO_EXTENSIONS:
        raise ValueError(t("El logo debe ser una imagen PNG, JPG o JPEG."))
    if not path.exists():
        if logo:
            raise ValueError(t("No se puede leer el logo: {error}", error=path))
        raise ValueError(t("No se encuentra el logo de la universidad: {ruta}", ruta=path))
    try:
        image = ImageReader(str(path))
        width_px, height_px = image.getSize()
    except Exception as exc:
        if logo:
            raise ValueError(t("No se puede leer el logo: {error}", error=exc)) from None
        raise ValueError(t("No se puede leer el logo de la universidad: {error}", error=exc)) from None
    if not width_px or not height_px:
        raise ValueError(t("No se puede leer el logo de la universidad: {error}", error="empty image"))
    return path, image, width_px, height_px


def validate_logo(logo=None):
    _validate_logo(logo)


def _draw_logo(canvas_obj, logo=None):
    _path, image, width_px, height_px = _validate_logo(logo)
    height = LOGO_HEIGHT
    width = height * width_px / height_px
    if width > LOGO_MAX_WIDTH:
        width = LOGO_MAX_WIDTH
        height = width * height_px / width_px
    canvas_obj.drawImage(image, LOGO_X, A4_HEIGHT - LOGO_Y - height, width=width, height=height, mask="auto")


def _header_lines(layout):
    first = f"{t('MODELO')} {layout['modelo']}"
    if layout["bloque"] is not None:
        first += f" – {t('BLOQUE')} {layout['bloque']}"
    lines = [first]
    subject_lines = []
    if layout.get("asignatura"):
        subject_lines = _wrap(layout["asignatura"], "Times-Roman", 10.5, HEADER_WIDTH)
        lines += subject_lines
    convocatoria_lines = []
    if layout.get("convocatoria"):
        convocatoria_lines = _wrap(layout["convocatoria"], "Times-Roman", 10.5, HEADER_WIDTH)
        lines += convocatoria_lines
    if len(lines) > 5:
        field = "asignatura" if 1 + len(subject_lines) > 5 else "convocatoria"
        raise ValueError(t("El texto de {campo} es demasiado largo para el encabezado "
                           "(máximo 5 líneas).", campo=t(field)))
    return lines


def _draw_header(canvas_obj, layout):
    lines = _header_lines(layout)
    canvas_obj.setFont("Times-Roman", 10.5)
    y = 46.0
    for line in lines:
        canvas_obj.drawRightString(510, A4_HEIGHT - y, line)
        y += 13.0

    canvas_obj.setFont("Times-Bold", 24)
    canvas_obj.drawCentredString(A4_WIDTH / 2, A4_HEIGHT - 128, t("Hoja de respuestas"))

    canvas_obj.setFont("Times-Bold", 10)
    canvas_obj.drawString(80, A4_HEIGHT - 172, t("Instrucciones"))
    canvas_obj.setFont("Times-Roman", 9.5)
    y = 190.0
    for is_first, line in _instruction_lines(layout["instrucciones"]):
        if is_first:
            canvas_obj.drawString(82, A4_HEIGHT - y, "•")
        canvas_obj.drawString(94, A4_HEIGHT - y, line)
        y += 12.0


def _draw_questions(canvas_obj, layout):
    letters = layout["opciones"] + "X"
    blocks = distribution(layout["items"])
    x_start, column_step, block_gap = _grid_geometry(len(blocks), len(letters))
    canvas_obj.setLineWidth(0.7)
    for block_index, _block_questions in enumerate(blocks):
        bx = x_start + block_index * block_gap
        canvas_obj.setFont("Times-Bold", 10)
        for column, letter in enumerate(letters):
            canvas_obj.drawCentredString(bx + column * column_step + BOX_SIDE / 2,
                                         A4_HEIGHT - Y_COLUMN_HEADER, letter)
    for question, rows in enumerate(layout["preguntas"]):
        first = rows[0][0]
        canvas_obj.setFont("Times-Roman", 11)
        canvas_obj.drawRightString(first[0] - 8, A4_HEIGHT - (first[1] + BOX_SIDE - 1), str(question + 1))
        for row in rows:
            for x0, y0, x1, y1 in row:
                canvas_obj.rect(x0, A4_HEIGHT - y1, x1 - x0, y1 - y0)


def generate_template(output, model="A", block=None, instructions=None, items=DEFAULT_ITEMS,
                      options=OPTIONS, subject=None, session=None, logo=None):
    """Write an A4 PDF answer sheet and return its layout metadata."""
    if isinstance(output, str):
        if not output.strip():
            raise ValueError(t("Elige dónde guardar la plantilla PDF."))
        if output.rstrip().endswith(("/", "\\")):
            raise ValueError(t("La ruta de salida no puede ser una carpeta."))
    model, block, items = _validate(model, block, items)
    layout = build_layout(model, block, items, options, instructions, subject, session)
    output = Path(output)
    if str(output).strip() in ("", "."):
        raise ValueError(t("Elige dónde guardar la plantilla PDF."))
    if output.exists() and output.is_dir():
        raise ValueError(t("La ruta de salida no puede ser una carpeta."))
    _header_lines(layout)
    _instruction_lines(layout["instrucciones"])
    _validate_logo(logo)
    output.parent.mkdir(parents=True, exist_ok=True)
    code_value = d.code(model, block if block is not None else 1)

    descriptor, temporary_name = tempfile.mkstemp(prefix=".correctest-", suffix=".tmp",
                                                   dir=str(output.parent))
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        canvas_obj = canvas.Canvas(str(temporary), pagesize=(A4_WIDTH, A4_HEIGHT))
        canvas_obj.setTitle(t("Hoja de respuestas"))
        canvas_obj.setCreator("CorrecTest")
        canvas_obj.setSubject(LAYOUT_PREFIX + json.dumps(layout, ensure_ascii=True, separators=(",", ":")))
        canvas_obj.setFillColorRGB(0, 0, 0)

        drawing.draw_marks(canvas_obj, A4_WIDTH, A4_HEIGHT, code_value)
        _draw_logo(canvas_obj, logo)
        _draw_header(canvas_obj, layout)
        _draw_questions(canvas_obj, layout)
        drawing.draw_dni(canvas_obj, A4_HEIGHT)
        canvas_obj.showPage()
        canvas_obj.save()
        os.replace(temporary, output)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return layout
