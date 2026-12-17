"""Align each scan with the template and measure the fill of each box."""
import cv2
import numpy as np

from . import design
from .i18n import t
from .template import detect_marks

EMPTY = 0.10      # up to here: unmarked
FILLED = 0.45     # from here: marked. Between both: doubtful.
BLOCK_QUALITY = 0.40  # minimum similarity of each question to the template


class NotAligned(Exception):
    pass


def _marks_homography(scan, template):
    seen, _ = detect_marks(scan)
    common = sorted(set(seen) & set(template.marks))
    if len(common) < 3:
        return None
    origin = np.concatenate([seen[i] for i in common])
    destination = np.concatenate([template.marks[i] for i in common])
    return cv2.findHomography(origin, destination, cv2.RANSAC, 4.0)[0]


def _text_homography(scan, template):
    """Fallback when the marks are not visible: compare page content."""
    orb = cv2.ORB_create(8000)
    kp_t, des_t = orb.detectAndCompute(template.image, None)
    kp_s, des_s = orb.detectAndCompute(scan, None)
    if des_s is None:
        raise NotAligned(t("imagen sin contenido reconocible"))
    matches = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(des_s, des_t, k=2)
    good = [m[0] for m in matches if len(m) == 2 and m[0].distance < 0.8 * m[1].distance]
    if len(good) < 25:
        raise NotAligned(t("no se parece a la plantilla"))
    origin = np.float32([kp_s[m.queryIdx].pt for m in good])
    destination = np.float32([kp_t[m.trainIdx].pt for m in good])
    homography, _ = cv2.findHomography(origin, destination, cv2.RANSAC, 4.0)
    if homography is None:
        raise NotAligned(t("no se puede enderezar"))
    return homography


def align(scan, template):
    # downscale very large photos to avoid aliasing when straightening
    factor = 3000 / max(scan.shape)
    if factor < 1:
        scan = cv2.resize(scan, None, fx=factor, fy=factor, interpolation=cv2.INTER_AREA)
    homography = _marks_homography(scan, template)
    if homography is None:
        homography = _text_homography(scan, template)
    height, width = template.image.shape
    straighten = lambda matrix: cv2.warpPerspective(scan, matrix, (width, height), borderValue=255)

    # second pass: refine using the boxes of all questions
    first_pass = straighten(homography)
    seen_positions, real_positions = [], []
    for rows in template.questions:
        boxes = [box for row in rows for box in row]
        dx, dy, quality = _local_fit(first_pass, template, boxes, margin=30)
        if quality >= BLOCK_QUALITY:
            cx = np.mean([box[0] for box in boxes])
            cy = np.mean([box[1] for box in boxes])
            real_positions.append((cx, cy))
            seen_positions.append((cx + dx, cy + dy))
    if len(seen_positions) >= 8:
        refined, _ = cv2.findHomography(np.float32(seen_positions), np.float32(real_positions),
                                        cv2.RANSAC, 3.0)
        if refined is not None:
            return straighten(refined @ homography)
    return first_pass


def _local_fit(image, template, boxes, margin=10):
    """Offset (dx, dy) that best fits the box block of a question."""
    x0 = int(min(box[0] for box in boxes)) - 4
    y0 = int(min(box[1] for box in boxes)) - 4
    x1 = int(max(box[2] for box in boxes)) + 5
    y1 = int(max(box[3] for box in boxes)) + 5
    model = template.image[y0:y1, x0:x1]
    zone = image[y0 - margin:y1 + margin, x0 - margin:x1 + margin]
    match = cv2.matchTemplate(zone, model, cv2.TM_CCOEFF_NORMED)
    _, quality, _, (mx, my) = cv2.minMaxLoc(match)
    return mx - margin, my - margin, quality


def _fill(image, box, dx, dy):
    x0, y0, x1, y1 = box
    side = x1 - x0
    paper = np.percentile(
        image[int(y0 + dy - side):int(y1 + dy + side), int(x0 + dx - side):int(x1 + dx + side)], 90
    )
    margin = side * 0.2
    inside = image[round(y0 + dy + margin):round(y1 + dy - margin),
                   round(x0 + dx + margin):round(x1 + dx - margin)]
    strong = float(np.mean(inside < paper * 0.72))
    if strong <= EMPTY and np.mean(inside < paper * 0.88) >= FILLED:
        return (EMPTY + FILLED) / 2  # very light pencil: leave it to a person
    return strong


def read(scan, template):
    """Return (aligned image, fills[i][row][col], offsets, quality)."""
    image = align(scan, template)
    fills, offsets, qualities = [], [], []
    for rows in template.questions:
        boxes = [box for row in rows for box in row]
        dx, dy, quality = _local_fit(image, template, boxes)
        qualities.append(quality)
        offsets.append((dx, dy))
        fills.append([[_fill(image, box, dx, dy) for box in row] for row in rows])
    worst = min(qualities)
    if worst < BLOCK_QUALITY or any(max(abs(a), abs(b)) >= 10 for a, b in offsets):
        raise NotAligned(t("alineación deficiente ({calidad:.2f}); vuelve a escanear la hoja",
                           calidad=worst))
    quality = float(np.median(qualities))
    return image, fills, offsets, quality


def decide(fills, options):
    """Apply the sheet rules. Return (answer, doubt reason).

    answer: letter, "" (blank) or None (must be reviewed).
    The second row prevails if it has any mark; X alone in the governing row = blank.
    """
    letters = options + "X"
    for row in (fills[1], fills[0]):
        if any(EMPTY < value < FILLED for value in row):
            return None, t("marca débil o parcial")
        marked = [letters[i] for i, value in enumerate(row) if value >= FILLED]
        if not marked:
            continue
        options_marked = [m for m in marked if m != "X"]
        if "X" in marked:
            if options_marked:
                return None, t("marcas incompatibles")
            return "", None
        if len(options_marked) > 1:
            return None, t("varias opciones en la misma fila")
        return options_marked[0], None
    return "", None


def read_dni(image, template):
    """Return (dni, doubt reason). dni is None if it must be reviewed."""
    nie, digits, letter = template.dni
    all_boxes = nie + [box for col in digits for box in col] + letter
    dx, dy, quality = _local_fit(image, template, all_boxes)
    if quality < BLOCK_QUALITY:
        return None, t("no se distinguen las casillas")

    def column(boxes):
        values = [_fill(image, box, dx, dy) for box in boxes]
        if any(EMPTY < value < FILLED for value in values):
            return None
        return [i for i, value in enumerate(values) if value >= FILLED]

    marked_nie, marked_letter, marked_digits = column(nie), column(letter), [column(col) for col in digits]
    if any(value is None or len(value) > 1 for value in [marked_nie, marked_letter, *marked_digits]):
        return None, t("marca débil o varias en una columna")
    if not marked_letter:
        return None, t("falta la letra")
    # DNI: 8 digits. NIE: X/Y/Z + 7 digits, with the first column empty.
    used = marked_digits[1:] if marked_nie else marked_digits
    if not all(used) or (marked_nie and marked_digits[0]):
        return None, t("número incompleto")
    number = "".join(str(value[0]) for value in used)
    check = design.DNI_LETTERS_ORDER[marked_letter[0]]
    expected = int((str(marked_nie[0]) if marked_nie else "") + number) % 23
    if design.DNI_LETTERS[expected] != check:
        return None, t("la letra no cuadra con el número")
    return ("XYZ"[marked_nie[0]] if marked_nie else "") + number + check, None


def read_sentinel_dni(image, template):
    """Return (True, None) only if the DNI is 00000000 without NIE or letter."""
    if not template.dni:
        return False, t("la plantilla no tiene casillas de DNI")
    nie, digits, letter = template.dni
    all_boxes = nie + [box for col in digits for box in col] + letter
    dx, dy, quality = _local_fit(image, template, all_boxes)
    if quality < BLOCK_QUALITY:
        return False, t("no se distinguen las casillas del DNI")

    def column(boxes):
        values = [_fill(image, box, dx, dy) for box in boxes]
        if any(EMPTY < value < FILLED for value in values):
            return None
        return [i for i, value in enumerate(values) if value >= FILLED]

    marked_nie = column(nie)
    marked_letter = column(letter)
    marked_digits = [column(col) for col in digits]
    if any(value is None or len(value) > 1 for value in [marked_nie, marked_letter, *marked_digits]):
        return False, t("marca débil o varias en una columna del DNI")
    if marked_nie:
        return False, t("el DNI debe ser 00000000 sin NIE ni letra")
    if marked_letter:
        return False, t("el DNI debe ser 00000000 sin letra")
    if not all(value and len(value) == 1 and value[0] == 0 for value in marked_digits):
        return False, t("el DNI debe ser exactamente 00000000 sin letra")
    return True, None
