"""Load answer keys from Excel (.xlsx/.xlsm), CSV, text or a filled answer sheet."""
import csv
import re
import unicodedata
from pathlib import Path

from . import correction, reading, template
from .correction import normalize_answer_key
from .i18n import t
from .reading import FILLED

SHEET_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}

FORMATS_HELP = """\
El archivo debe contener las respuestas correctas de cada examen: una letra por pregunta \
(las opciones de su plantilla, de A-B a A-E) y «-» para anular una pregunta.

Se admite Excel (.xlsx o .xlsm), CSV o texto (.txt/.tsv). En CSV el separador puede ser «;», \
coma, tabulador o «|». Mayúsculas y minúsculas dan igual, y los espacios, comas o «;» entre \
respuestas se ignoran.

1) UNA COLUMNA POR EXAMEN (recomendado)
   El código de cada examen va en la cabecera y cada fila es una pregunta.

   Pregunta | A1 | B1
   ---------+----+----
      1     | A  | D
      2     | B  | -
      3     | C  | B

2) COLUMNA DE EXAMEN Y COLUMNA DE RESPUESTA
   Si la celda del examen está vacía, se entiende que sigue el examen anterior.

   Examen | Pregunta | Respuesta correcta
   -------+----------+------------------
   A1     |    1     | A
   A1     |    2     | B
   B1     |    1     | D

3) UNA FILA POR EXAMEN CON LA SECUENCIA COMPLETA
   Examen | Respuestas correctas
   A1     | ABCDABCD...
   También sin cabecera:   A1;ABCDABCD...

4) UNA SOLA COLUMNA O FILA DE RESPUESTAS
   Solo si hay una única plantilla cargada; se aplica a ese examen.
   Con cabecera «Respuesta» o «Correcta» y una letra por fila, o en una fila: A,B,C,D

5) EXCEL CON UNA HOJA POR EXAMEN
   El nombre de la hoja es el código del examen (A1, B1...) y contiene una columna con \
sus respuestas.

6) HOJA DE RESPUESTAS RELLENADA (SOLO APLICACIÓN)
   Elige el botón «Leer respuestas correctas de una hoja…» y selecciona un PDF de una página \
o una imagen PNG, JPG, JPEG, TIFF o BMP. La hoja debe haberse generado con una plantilla \
cargada en la aplicación, llevar el DNI 00000000 SIN letra y tener una única opción marcada \
en cada pregunta. Si hay una pregunta en blanco, marcada con X, con varias opciones o con \
una marca dudosa, se indica la pregunta y no se carga ninguna respuesta hasta corregirla.

REGLAS IMPORTANTES
- Debes tener añadida la plantilla PDF de cada examen (código) que aparezca en el archivo.
- El número de respuestas debe coincidir con el de ítems de esa plantilla.
- Letras válidas: solo las opciones de la plantilla (A-B, A-C, A-D o A-E). «-» = anulada.
- Tras cargar el archivo se revisan las respuestas correctas y se rellenan los campos; si algo no cuadra, \
se indica el examen y el motivo sin modificar los campos.
"""

HEADER_WORDS = (
    "PREGUNTA", "RESPUESTA", "CORRECTA", "CLAVE", "MODELO", "EXAMEN", "CODIGO",
    "BLOQUE", "OPCION", "NUMERO", "SOLUCION", "ITEM", "HOJA", "VERSION",
)
CODE_WORDS = (
    "MODELO", "EXAMEN", "CODIGO", "CLAVE", "HOJA", "VERSION", "BLOQUE", "NUMERO",
)


def formats_help():
    return t(FORMATS_HELP)


def _as_text(value):
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def _normalize(text):
    value = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def _clean(text):
    """Keep only letters (answers) and '-' (voided question)."""
    value = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii")
    return "".join(char for char in value.upper() if char == "-" or "A" <= char <= "Z")


def _resolve_code(token, codes, permissive=False):
    normalized = _normalize(token)
    if not normalized:
        return None
    clean = normalized
    for word in CODE_WORDS:
        clean = clean.replace(word, "")
    if not clean:
        return None
    for code in codes:
        norm = _normalize(code)
        if norm and clean == norm:
            return code
    if permissive and len(clean) == 1:
        candidates = [code for code in codes if _normalize(code)[:1] == clean]
        if len(candidates) == 1:
            return candidates[0]
    return None


def _looks_like_code(token):
    """Whether the cell looks like an exam code (A1...F4), even if not loaded."""
    clean = _normalize(token)
    for word in CODE_WORDS:
        clean = clean.replace(word, "")
    return bool(re.fullmatch(r"[A-F][1-4]", clean))


def _read_csv(path):
    data = Path(path).read_bytes()
    text = None
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return []
    first = lines[0]
    delimiter = next((char for char in (";", "\t", "|", ",") if char in first), ";")
    return [[cell.strip() for cell in row] for row in csv.reader(lines, delimiter=delimiter)]


def _read_xlsx(path):
    from openpyxl import load_workbook

    workbook = load_workbook(Path(path), read_only=True, data_only=True)
    sheets = []
    try:
        for sheet in workbook.worksheets:
            rows = [[_as_text(value) for value in row] for row in sheet.iter_rows(values_only=True)]
            rows = [row for row in rows if any(cell != "" for cell in row)]
            if rows:
                sheets.append((sheet.title or "", rows))
    finally:
        workbook.close()
    return sheets


def load_sheets(path):
    """Return [(sheet_name, rows)] from an Excel file (one entry per sheet) or CSV/TXT."""
    path = Path(path)
    extension = path.suffix.lower()
    if extension in (".xlsx", ".xlsm"):
        return _read_xlsx(path)
    if extension in (".csv", ".txt", ".tsv"):
        rows = _read_csv(path)
        return [("", rows)] if rows else []
    if extension == ".xls":
        raise ValueError(t("El formato .xls antiguo no se admite: guárdalo como .xlsx o .csv."))
    raise ValueError(t("Formato no admitido: usa un archivo .xlsx, .csv o .txt."))


def _is_header(row, codes):
    content = [cell for cell in row if cell]
    if not content:
        return False
    for cell in content:
        if _resolve_code(cell, codes, permissive=False) is not None or \
                _looks_like_code(cell):
            continue
        normalized = _normalize(cell)
        if not any(word in normalized for word in HEADER_WORDS):
            return False
    return True


def _column_kind(token):
    normalized = _normalize(token)
    if not normalized:
        return None
    if any(part in normalized for part in ("RESPUESTA", "CORRECTA", "SOLUCION", "CLAVE", "OPCION")):
        return "answer"
    if any(part in normalized for part in ("EXAMEN", "MODELO", "CODIGO", "VERSION", "HOJA", "BLOQUE")):
        return "code"
    if normalized in {"N", "NO", "NUM", "NUMERO", "PREGUNTA", "PREGUNTAS", "ITEM", "ITEMS", "ORDEN"} \
            or any(part in normalized for part in ("PREGUNTA", "NUMERO", "ITEM")):
        return "question"
    return None


def _single_code(codes, reason):
    if len(codes) == 1:
        return codes[0]
    listing = ", ".join(code or t("sin preparar") for code in codes)
    raise ValueError(t("{motivo}. Indica el código de examen (disponibles: {lista}).",
                       motivo=reason, lista=listing))


def _sequence(values, code):
    values = [value.strip() for value in values if value.strip()]
    if not values:
        raise ValueError(t("No hay respuestas en la columna indicada."))
    if len(values) == 1:
        return {code: _clean(values[0])}
    letters = []
    for value in values:
        clean = _clean(value)
        if len(clean) != 1:
            raise ValueError(t("«{valor}» no es una única respuesta.", valor=value))
        letters.append(clean)
    return {code: "".join(letters)}


def _columns_by_code(data, columns):
    result = {}
    for column, code in columns.items():
        indices = [index for index, row in enumerate(data) if row[column].strip()]
        if not indices:
            continue
        if indices != list(range(indices[0], indices[-1] + 1)):
            raise ValueError(t("Falta alguna respuesta del examen {codigo} (hay huecos en su columna).",
                               codigo=code))
        cells = [data[index][column].strip() for index in indices]
        clean = _clean(cells[0])
        if len(cells) == 1 and len(clean) > 1:
            result[code] = clean
            continue
        letters = []
        for cell in cells:
            clean = _clean(cell)
            if len(clean) != 1:
                raise ValueError(t("Examen {codigo}: «{celda}» no es una única respuesta.",
                                   codigo=code, celda=cell))
            letters.append(clean)
        result[code] = "".join(letters)
    return result


def _long_columns(data, code_column, answer_column, codes):
    partial, complete = {}, {}
    current = None
    with_code = [code for code in codes if code]
    for row in data:
        token = row[code_column].strip()
        value = row[answer_column].strip()
        if token:
            current = _resolve_code(token, with_code, permissive=True)
            if current is None:
                continue
        elif not value:
            continue
        elif current is None:
            raise ValueError(t("Hay una respuesta sin indicar a qué examen pertenece."))
        if not value:
            continue
        clean = _clean(value)
        if not clean:
            continue
        if len(clean) == 1:
            partial.setdefault(current, []).append(clean)
        else:
            if current in complete or current in partial:
                raise ValueError(t("El examen {codigo} aparece repetido o mezclado en el archivo.",
                                   codigo=current))
            complete[current] = clean
    result = dict(complete)
    for code, letters in partial.items():
        if code in result:
            raise ValueError(t("El examen {codigo} aparece repetido o mezclado en el archivo.",
                               codigo=code))
        result[code] = "".join(letters)
    if not result:
        raise ValueError(t("No hay respuestas en el archivo."))
    return result


def _loose_answers(rows, code):
    cells = [row[index].strip() for row in rows for index in range(len(row)) if row[index].strip()]
    if not cells:
        raise ValueError(t("No hay respuestas en el archivo."))
    if len(cells) == 1:
        return {code: _clean(cells[0])}
    complete, letters = [], []
    for cell in cells:
        clean = _clean(cell)
        if len(clean) == 1:
            letters.append(clean)
        elif len(clean) > 1:
            complete.append(clean)
    if complete and (letters or len(complete) > 1):
        raise ValueError(t("No sé si el archivo contiene respuestas sueltas o secuencias completas."))
    if complete:
        return {code: complete[0]}
    if not letters:
        raise ValueError(t("No encuentro respuestas (letras de opción) en el archivo."))
    return {code: "".join(letters)}


def parse_table(rows, codes):
    """Extract {code: answer_key_text} from a table. Raise ValueError if not understood."""
    rows = [[_as_text(cell) for cell in row] for row in rows]
    rows = [row for row in rows if any(cell != "" for cell in row)]
    if not rows:
        raise ValueError(t("La tabla está vacía."))
    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]
    with_code = [code for code in codes if code]

    if _is_header(rows[0], with_code):
        header, data = rows[0], rows[1:]
        columns, unknown = {}, []
        for index, cell in enumerate(header):
            code = _resolve_code(cell, with_code, permissive=False)
            if code is not None:
                columns[index] = code
            elif _looks_like_code(cell):
                clean = _normalize(cell)
                for word in CODE_WORDS:
                    clean = clean.replace(word, "")
                unknown.append(clean)
        if columns:
            return _columns_by_code(data, columns)
        if unknown and not columns:
            raise ValueError(t("No reconozco el examen «{token}»: añade su plantilla o revisa el código "
                               "(plantillas cargadas: {visibles}).",
                               token=unknown[0], visibles=", ".join(with_code) or t("ninguna")))
        kinds = [_column_kind(cell) for cell in header]
        answer_column = next((index for index, kind in enumerate(kinds) if kind == "answer"), None)
        code_column = next((index for index, kind in enumerate(kinds) if kind == "code"), None)
        if answer_column is not None:
            if code_column is not None:
                return _long_columns(data, code_column, answer_column, codes)
            code = _single_code(
                codes, t("La tabla no indica a qué examen pertenecen las respuestas"))
            return _sequence([row[answer_column] for row in data], code)
        raise ValueError(t("No encuentro una columna de respuestas (Respuesta, Correcta, "
                           "Respuestas correctas…) ni columnas con el código de cada examen."))

    code_columns = []
    for index in range(width):
        tokens = [row[index].strip() for row in rows if row[index].strip()]
        # A code column: all its values are codes and some is not a simple letter
        # (otherwise an answers column "A", "B"... would be confused with model codes).
        if tokens and any(len(_normalize(token)) > 1 for token in tokens) and \
                all(_resolve_code(token, with_code, permissive=True) is not None for token in tokens):
            code_columns.append(index)
    if code_columns:
        code_column = code_columns[0]
        others = [index for index in range(width) if index != code_column
                  and any(row[index].strip() for row in rows)]
        if len(others) == 1:
            return _long_columns(rows, code_column, others[0], codes)
        valid = [index for index in others
                 if all(_clean(row[index]) and len(_clean(row[index])) >= 1
                        for row in rows if row[index].strip())]
        if len(valid) == 1:
            return _long_columns(rows, code_column, valid[0], codes)
        raise ValueError(t("El archivo tiene códigos de examen pero no sé qué columna contiene las "
                           "respuestas."))

    code = _single_code(
        codes, t("El archivo no indica a qué examen pertenecen las respuestas"))
    return _loose_answers(rows, code)


def load_keys(path, exams):
    """Read path and return {code: normalized_key} for the given exams.

    exams: {code: (n_items, options)}; code "" represents an unprepared sheet.
    """
    try:
        sheets = load_sheets(path)
    except OSError as exc:
        raise ValueError(t("No se puede abrir el archivo: {error}", error=exc)) from None
    if not sheets:
        raise ValueError(t("El archivo está vacío."))
    with_code = [code for code in exams if code]
    result = {}
    for name, rows in sheets:
        sheet_code = _resolve_code(name, with_code, permissive=False) if name else None
        codes = [sheet_code] if sheet_code is not None else list(exams)
        try:
            partial = parse_table(rows, codes)
        except ValueError as exc:
            prefix = t("Hoja «{nombre}»:", nombre=name) + " " if name else ""
            raise ValueError(prefix + str(exc)) from None
        for code, text in partial.items():
            if code in result:
                if result[code] != text:
                    raise ValueError(t("El examen {codigo} aparece más de una vez "
                                       "en el archivo con valores distintos.",
                                       codigo=code or t("sin preparar")))
                continue
            result[code] = text
    keys = {}
    for code, text in result.items():
        n_items, options = exams[code]
        try:
            key = normalize_answer_key(text, n_items, options)
        except ValueError as exc:
            raise ValueError(t("Examen {codigo}: {error}",
                               codigo=code or t("sin preparar"), error=exc)) from None
        if key:
            keys[code] = key
    if not keys:
        raise ValueError(t("El archivo no contiene ninguna respuesta."))
    return keys


def _empty_reason(fills, options):
    letters = options + "X"
    for row in (fills[1], fills[0]):
        marked = [index for index, value in enumerate(row) if value >= FILLED]
        if marked:
            return t("marcada con X") if letters[marked[0]] == "X" else t("en blanco")
    return t("en blanco")


def read_key_from_sheet(path, templates):
    """Read correct answers from a valid filled sheet and return {code: key}.

    templates: {code: pdf_path}. The sheet must be a one-page PDF or supported image,
    identified by marks of a loaded template, carry DNI 00000000 without a letter and
    have exactly one valid option marked for each question.
    """
    path = Path(path)
    if path.suffix.lower() not in SHEET_EXTENSIONS:
        raise ValueError(t("Formato no admitido: usa una hoja PDF, PNG, JPG, JPEG, TIFF o BMP."))
    if not any(code for code in templates):
        raise ValueError(t("Añade primero al menos una plantilla PDF preparada."))
    try:
        pages = list(correction.iter_pages(path))
    except ValueError:
        raise
    if len(pages) != 1:
        raise ValueError(t("La hoja de respuestas correctas debe contener una sola página."))
    _ident, scan = pages[0]
    if scan is None:
        raise ValueError(t("No se puede leer la hoja: formato no admitido o archivo dañado."))

    exams = {}
    for code, template_path in templates.items():
        if not code:
            continue
        loaded = template.load(template_path)
        options = (loaded.layout or {}).get("opciones") or "ABCD"
        exams[loaded.code] = (loaded, None, options)
    try:
        code = correction.choose_exam(scan, exams)
    except reading.NotAligned as exc:
        raise ValueError(str(exc)) from None
    if code is None or code not in exams:
        raise ValueError(t("No se reconoce el examen de la hoja entre las plantillas cargadas."))
    loaded, _key, options = exams[code]
    try:
        image, fills, _offsets, _quality = reading.read(scan, loaded)
    except reading.NotAligned as exc:
        raise ValueError(str(exc)) from None
    valid, dni_reason = reading.read_sentinel_dni(image, loaded)
    if not valid:
        raise ValueError(dni_reason)

    answers, incidents = [], []
    for number, question_fills in enumerate(fills, 1):
        letter, reason = reading.decide(question_fills, options)
        if letter is None:
            incidents.append((number, reason))
        elif letter == "":
            incidents.append((number, _empty_reason(question_fills, options)))
        elif letter not in options:
            incidents.append((number, t("respuesta no válida")))
        else:
            answers.append(letter)
    if incidents:
        detail = "; ".join(t("Pregunta {n}: {motivo}", n=number, motivo=reason)
                            for number, reason in incidents)
        raise ValueError(t("No se pueden cargar las respuestas correctas: corrige estas preguntas "
                           "antes de calcular notas ({detalle}).", detalle=detail))
    key = normalize_answer_key("".join(answers), len(loaded.questions), options) or ""
    if not key:
        raise ValueError(t("La hoja no contiene respuestas correctas válidas."))
    return {code: key}
