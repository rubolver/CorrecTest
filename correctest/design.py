"""Elements added to the sheet: corner marks and DNI/NIE boxes.
Measurements are in PDF points, with the origin at the top left."""
import cv2

MARK_DICTIONARY = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_100)
MARK_SIDE = 28
MARK_MARGIN = 20

DNI_LETTERS = "TRWAGMYFPDXBNJZSQVHLCKE"
BOX_SIDE = 8.5

MODELS = "ABCDEF"
BLOCKS = 4


def code(model, block):
    """Number that identifies a model and block; encoded in the four marks."""
    if model not in list(MODELS) or not 1 <= block <= BLOCKS:
        raise ValueError(f"Model from {MODELS[0]} to {MODELS[-1]} and block from 1 to {BLOCKS}.")
    return MODELS.index(model) * BLOCKS + block - 1


def name(code_value):
    return f"{MODELS[code_value // BLOCKS]}{code_value % BLOCKS + 1}"


def marks(width, height, code_value=0):
    """(id, x, y) of the four marks. id = 4 * code + corner."""
    a, b = MARK_MARGIN, MARK_MARGIN + MARK_SIDE
    positions = [(a, a), (width - b, a), (width - b, height - b), (a, height - b)]
    return [(4 * code_value + i, x, y) for i, (x, y) in enumerate(positions)]


def box(x, y):
    return (x, y, x + BOX_SIDE, y + BOX_SIDE)


# Grid columns: NIE prefix, 8 digits and check letter
NIE_BOXES = [box(100, 717 + 10.5 * i) for i in range(3)]
DIGIT_BOXES = [[box(124 + 17 * c, 717 + 10.5 * d) for d in range(10)] for c in range(8)]
LETTER_BOXES = [box(300 + 30 * (i % 6), 717 + 16 * (i // 6)) for i in range(23)]
DNI_LETTERS_ORDER = sorted(DNI_LETTERS)
DNI_ZONE = (80, 683, 500, 828)
