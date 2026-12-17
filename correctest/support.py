"""Local support content, form links and diagnostics for the Help and feedback tab."""

from __future__ import annotations

import platform
import re
import sys
from pathlib import Path
from typing import Any

from . import __version__, i18n

FORM_PROBLEM_URL = (
    "https://docs.google.com/forms/d/e/"
    "1FAIpQLSfHYKVoF9sYplj-dAGNpHDXcugCD20VJ3lp12Yfp7ZHRx_QKw/viewform"
)
FORM_SUGGESTION_URL = (
    "https://docs.google.com/forms/d/e/"
    "1FAIpQLSeBbt3iyAhOmtImXmSU9widoFybr1kcfk8OySPzl987H5vpRw/viewform"
)
RELEASES_URL = "https://github.com/rubolver/CorrecTest/releases"

_FORM_URLS = {
    "problem": FORM_PROBLEM_URL,
    "suggestion": FORM_SUGGESTION_URL,
}

_DIAGNOSTIC_TEMPLATES = (
    "Versión de CorrecTest: {version}",
    "Sistema operativo: {os}",
    "Versión de Python: {python}",
    "Idioma: {language}",
    "Orden ejecutada: {command}",
    "Mensaje de error: {error}",
)

_USER_SEGMENT_RE = re.compile(
    r"(?i)((?:[A-Za-z]:[\\/]Users[\\/])|/(?:home|Users)/)([^\\/\s]+)"
)
_INTERNAL_PATH_RE = re.compile(r"(?i)(resultados|\.correctest)([\\/])([^\s,;:]*)")
_FILE_SEGMENT_RE = re.compile(r"(?<=[\\/])[^\\/:*?\"<>|\r\n]+\.[A-Za-z][A-Za-z0-9]{0,7}(?=$|[\s,;:)\]}'\"])")
_QUOTED_FILE_RE = re.compile(r"(['\"])([^'\"\\/:*?<>|\r\n]+\.[A-Za-z][A-Za-z0-9]{0,7})\1")
_FILE_NAME_RE = re.compile(r"[^\s\\/:*?\"<>|]+\.[A-Za-z][A-Za-z0-9]{0,7}(?!\w)")
_NIE_RE = re.compile(r"(?i)(?<![A-Z0-9])[XYZ]\d{7}[A-Z](?![A-Z0-9])")
_DNI_RE = re.compile(r"(?i)(?<![A-Z0-9])\d{8}[A-Z]?(?![A-Z0-9])")


def current_version() -> str:
    """Return the single application version."""
    return __version__


def form_url(kind: str) -> str:
    """Return the approved public form URL for ``problem`` or ``suggestion``."""
    try:
        return _FORM_URLS[kind]
    except KeyError as exc:
        raise ValueError(f"Unknown support form: {kind}") from exc


def detect_os(unavailable: str | None = None) -> str:
    """Return OS name and version without hostname or username."""
    fallback = unavailable if unavailable is not None else i18n.t("No disponible")
    system = platform.system()
    if system == "Windows":
        build = platform.version() or ""
        release = platform.release() or ""
        base = f"Windows {release}".strip()
        if build.startswith("10.0"):
            parts = build.split(".")
            try:
                build_number = int(parts[2]) if len(parts) > 2 else 0
            except ValueError:
                build_number = 0
            if build_number >= 22000:
                base = "Windows 11"
            elif build_number > 0:
                base = "Windows 10"
        if not base:
            return fallback
        return f"{base} ({build})" if build else base
    if system == "Darwin":
        version = platform.mac_ver()[0] or platform.release()
        return f"macOS ({version})" if version else "macOS"
    if system == "Linux":
        release = platform.release()
        return f"Linux ({release})" if release else "Linux"
    if system:
        release = platform.release()
        return f"{system} ({release})" if release else system
    return fallback


def _replace_home(text: str, home: str | Path | None) -> str:
    if home is None:
        return text
    home_text = str(home).rstrip("\\/")
    if not home_text:
        return text
    variants = {
        home_text,
        home_text.replace("\\", "/"),
        home_text.replace("/", "\\"),
    }
    flags = re.IGNORECASE if sys.platform.startswith("win") else 0
    for variant in sorted(variants, key=len, reverse=True):
        pattern = re.compile(
            re.escape(variant) + r"(?=$|[\\/\s\"'\]\)\},;:])", flags
        )
        text = pattern.sub("~", text)
    return text


def _replace_internal_path(match: re.Match[str]) -> str:
    if match.group(1).lower() == "resultados":
        return i18n.t("<carpeta de resultados>")
    return i18n.t("<carpeta interna>")


def sanitize_value(
    value: Any,
    *,
    allow_filenames: bool = False,
    home: str | Path | None = None,
    unavailable: str | None = None,
) -> str:
    """Sanitize one diagnostic value before it is shown or copied."""
    fallback = unavailable if unavailable is not None else i18n.t("No disponible")
    if value is None:
        return fallback
    text = str(value).replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    text = text.strip()
    if not text:
        return fallback

    home_value = Path.home() if home is None else home
    text = _replace_home(text, home_value)
    text = _USER_SEGMENT_RE.sub(
        lambda match: match.group(1) + i18n.t("<usuario>"), text
    )
    text = _INTERNAL_PATH_RE.sub(_replace_internal_path, text)
    if allow_filenames:
        text = _FILE_SEGMENT_RE.sub(lambda _match: i18n.t("<archivo>"), text)
        text = _QUOTED_FILE_RE.sub(
            lambda match: match.group(1) + i18n.t("<archivo>") + match.group(1), text
        )
        text = _FILE_NAME_RE.sub(lambda _match: i18n.t("<archivo>"), text)
    text = _NIE_RE.sub(lambda _match: i18n.t("[dato personal oculto]"), text)
    text = _DNI_RE.sub(lambda _match: i18n.t("[dato personal oculto]"), text)
    return text


def build_diagnostic(
    *,
    command: str | None = None,
    error: str | None = None,
    version: str | None = None,
    os_name: str | None = None,
    python_version: str | None = None,
    language: str | None = None,
    home: str | Path | None = None,
) -> str:
    """Build the exact six-line, sanitized diagnostic text."""
    unavailable = i18n.t("No disponible")
    code = i18n.language()
    language_label = (
        language
        if language is not None
        else f"{i18n.NAMES.get(code, code)} ({code})"
    )
    values = {
        "version": sanitize_value(
            current_version() if version is None else version,
            home=home,
            unavailable=unavailable,
        ),
        "os": sanitize_value(
            detect_os(unavailable) if os_name is None else os_name,
            home=home,
            unavailable=unavailable,
        ),
        "python": sanitize_value(
            platform.python_version() if python_version is None else python_version,
            home=home,
            unavailable=unavailable,
        ),
        "language": sanitize_value(
            language_label,
            home=home,
            unavailable=unavailable,
        ),
        "command": sanitize_value(
            command,
            allow_filenames=True,
            home=home,
            unavailable=unavailable,
        ),
        "error": sanitize_value(
            error,
            allow_filenames=True,
            home=home,
            unavailable=unavailable,
        ),
    }
    return "\n".join(i18n.t(template, **values) for template in _DIAGNOSTIC_TEMPLATES)


def news_model(version: str | None = None) -> dict[str, Any]:
    """Return the static, localised news content for the support tab."""
    current = current_version() if version is None else version
    return {
        "heading": i18n.t("Novedades"),
        "version_line": i18n.t("Versión {version}", version=current),
        "items": [
            i18n.t("Corrige lotes de exámenes tipo test a partir de fotos o PDF escaneados."),
            i18n.t(
                "Genera hojas de respuestas listas para imprimir, con identificación de "
                "modelo y bloque y casillas para DNI/NIE."
            ),
            i18n.t(
                "Señala las respuestas dudosas para que las revises, en lugar de adivinarlas."
            ),
            i18n.t(
                "Todo funciona en tu ordenador: el programa no envía por sí mismo imágenes ni datos."
            ),
        ],
        "upcoming_title": i18n.t("Próximamente"),
        "upcoming_text": i18n.t(
            "CorrecTest seguirá creciendo con nuevas funcionalidades. Lo que llegue primero "
            "dependerá de lo que necesites: cuéntanos qué echas en falta desde esta pestaña."
        ),
    }
