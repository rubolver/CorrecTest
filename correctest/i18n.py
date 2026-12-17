"""Interface texts in Spanish (base language), Basque and English."""
LANGUAGES = ("es", "eu", "en")
NAMES = {"es": "Castellano", "eu": "Euskara", "en": "English"}

_language = "es"


def language():
    return _language


def set_language(code):
    global _language
    if code not in LANGUAGES:
        raise ValueError(f"Unsupported language: {code}")
    _language = code


def next_language(code=None):
    current = code or _language
    return LANGUAGES[(LANGUAGES.index(current) + 1) % len(LANGUAGES)]


def t(text, **values):
    """Return the translated text; Spanish is the key and the default language."""
    if _language != "es":
        text = TRANSLATIONS.get(_language, {}).get(text, text)
    if values:
        text = text.format(**values)
    return text


from .i18n_eu import TEXTOS as _EU
from .i18n_en import TEXTOS as _EN

TRANSLATIONS = {
    "eu": _EU,
    "en": _EN,
}
