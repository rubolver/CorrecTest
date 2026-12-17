import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from correctest import __version__, i18n, support


@pytest.fixture(autouse=True)
def _spanish():
    i18n.set_language("es")
    yield
    i18n.set_language("es")


NEW_KEYS = [
    "Ayuda y comentarios",
    "Informar de un problema",
    "Sugerir una mejora",
    "Copiar enlace",
    "Ver versiones publicadas en GitHub",
    "Información de diagnóstico",
    "Copiar diagnóstico",
    "No disponible",
    "No se pudo abrir el navegador. Copia este enlace y ábrelo manualmente:",
    "Versión de CorrecTest: {version}",
    "Sistema operativo: {os}",
    "Versión de Python: {python}",
    "Idioma: {language}",
    "Orden ejecutada: {command}",
    "Mensaje de error: {error}",
    "[dato personal oculto]",
    "<usuario>",
    "<archivo>",
    "<carpeta de resultados>",
    "<carpeta interna>",
    "No incluyas datos personales (nombres, DNI/NIE, notas, imágenes ni archivos de alumnado). El envío se realiza a través de Google Forms, un servicio externo del proyecto.",
    "Las incidencias y sugerencias se revisan según disponibilidad; no se garantiza respuesta individual ni un plazo concreto.",
    "Novedades",
    "Corrige lotes de exámenes tipo test a partir de fotos o PDF escaneados.",
    "Genera hojas de respuestas listas para imprimir, con identificación de modelo y bloque y casillas para DNI/NIE.",
    "Señala las respuestas dudosas para que las revises, en lugar de adivinarlas.",
    "Todo funciona en tu ordenador: el programa no envía por sí mismo imágenes ni datos.",
    "Próximamente",
    "CorrecTest seguirá creciendo con nuevas funcionalidades. Lo que llegue primero dependerá de lo que necesites: cuéntanos qué echas en falta desde esta pestaña.",
    "No hay novedades anunciadas.",
]


def test_version_has_a_single_source():
    root = Path(__file__).resolve().parents[1]
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    assert "version" not in project
    assert "version" in project["dynamic"]
    attr = data["tool"]["setuptools"]["dynamic"]["version"]["attr"]
    assert attr == "correctest.__version__"
    assert support.current_version() == __version__
    assert __version__ == "1.0.0"
    assert __version__.count(".") == 2
    iss = (root / "instalador" / "CorrecTest.iss").read_text(encoding="utf-8")
    assert f'#define MyAppVersion "{__version__}"' in iss
    assert f"VersionInfoVersion={__version__}.0" in iss


def test_diagnostic_has_exact_format_and_defaults(tmp_path):
    text = support.build_diagnostic(
        command="grade lote",
        error="",
        version="9.9.9",
        os_name="Windows 11 (10.0.26100)",
        python_version="3.13.18",
        language="Castellano (es)",
        home=tmp_path,
    )
    assert text == (
        "Versión de CorrecTest: 9.9.9\n"
        "Sistema operativo: Windows 11 (10.0.26100)\n"
        "Versión de Python: 3.13.18\n"
        "Idioma: Castellano (es)\n"
        "Orden ejecutada: grade lote\n"
        "Mensaje de error: No disponible"
    )
    assert len(text.splitlines()) == 6


def test_diagnostic_normalises_line_breaks_and_empty_values(tmp_path):
    text = support.build_diagnostic(
        command="  grade\nlote\r\n  ",
        error=None,
        home=tmp_path,
    )
    lines = text.splitlines()
    assert len(lines) == 6
    assert lines[4] == "Orden ejecutada: grade lote"
    assert lines[5] == "Mensaje de error: No disponible"


def test_diagnostic_uses_active_language_labels_and_unavailable():
    for lang, label, unavailable in (
        ("eu", "CorrecTest bertsioa:", "Ez dago erabilgarri"),
        ("en", "CorrecTest version:", "Not available"),
    ):
        i18n.set_language(lang)
        text = support.build_diagnostic(version="9.9.9", command="", error=None)
        lines = text.splitlines()
        assert len(lines) == 6
        assert lines[0] == f"{label} 9.9.9"
        assert lines[4].endswith(f": {unavailable}")
        assert lines[5].endswith(f": {unavailable}")


def test_os_label_does_not_include_user_or_host(monkeypatch):
    monkeypatch.setattr(support.platform, "system", lambda: "Windows")
    monkeypatch.setattr(support.platform, "version", lambda: "10.0.26100")
    monkeypatch.setattr(support.platform, "release", lambda: "11")
    assert support.detect_os() == "Windows 11 (10.0.26100)"
    monkeypatch.setattr(support.platform, "system", lambda: "Linux")
    monkeypatch.setattr(support.platform, "release", lambda: "6.8.0")
    monkeypatch.setattr(support.platform, "version", lambda: "ignored")
    assert support.detect_os() == "Linux (6.8.0)"
    monkeypatch.setattr(support.platform, "system", lambda: "")
    assert support.detect_os() == "No disponible"


def test_sanitisation_removes_dni_nie_users_and_student_files():
    home = r"C:\Users\Ana"
    value = (
        "fallo 12345678Z y X1234567L y Y1234567X y Z1234567R y 87654321; "
        "C:\\Users\\Ana\\Documents\\hoja_ana.pdf; "
        "C:\\Users\\Luis\\Documents\\examen.pdf; "
        "/home/ana/hoja.pdf; /Users/ana/hoja.pdf"
    )
    clean = support.sanitize_value(value, allow_filenames=True, home=home)
    assert "12345678Z" not in clean
    assert "X1234567L" not in clean
    assert "Y1234567X" not in clean
    assert "Z1234567R" not in clean
    assert "87654321" not in clean
    assert "Ana" not in clean and "Luis" not in clean and "ana" not in clean
    assert clean.startswith(
        "fallo [dato personal oculto] y [dato personal oculto] y "
        "[dato personal oculto] y [dato personal oculto] y [dato personal oculto]; "
    )
    assert r"~\Documents\<archivo>" in clean
    assert r"C:\Users\<usuario>\Documents\<archivo>" in clean
    assert "/home/<usuario>/<archivo>" in clean
    assert "/Users/<usuario>/<archivo>" in clean


def test_sanitisation_hides_filenames_containing_spaces():
    home = r"C:\Users\Ana"
    clean = support.sanitize_value(
        r"error en C:\Users\Ana\Documents\hoja ana.pdf y hoja ana.txt",
        allow_filenames=True,
        home=home,
    )
    assert "hoja" not in clean and "ana.pdf" not in clean and "ana.txt" not in clean
    assert r"~\Documents\<archivo>" in clean


def test_sanitisation_hides_private_folders_and_translates_placeholders():
    value = (
        "salida C:\\Users\\Ana\\resultados\\notas.xlsx y "
        "C:\\Users\\Ana\\trabajo\\.correctest\\datos.json"
    )
    clean = support.sanitize_value(value, allow_filenames=True, home=r"C:\Users\Ana")
    assert r"~\<carpeta de resultados>" in clean
    assert r"~\trabajo\<carpeta interna>" in clean
    assert "notas.xlsx" not in clean and "datos.json" not in clean

    i18n.set_language("en")
    english = support.sanitize_value(
        "12876543Z C:\\Users\\Ana\\Documents\\file.pdf resultados\\grade.xlsx",
        allow_filenames=True,
        home=r"C:\Users\Ana",
    )
    assert "[personal data hidden]" in english
    assert r"~\Documents\<file>" in english
    assert "<results folder>" in english

    i18n.set_language("eu")
    basque = support.sanitize_value(
        "12876543Z C:\\Users\\Ana\\Documents\\file.pdf",
        allow_filenames=True,
        home=r"C:\Users\Ana",
    )
    assert "[datu pertsonalak ezkutatuta]" in basque
    assert r"~\Documents\<fitxategia>" in basque


def test_sanitisation_keeps_versions_and_only_hides_files_when_requested():
    assert support.sanitize_value("version 0.1.0", allow_filenames=True) == "version 0.1.0"
    assert support.sanitize_value("error en hoja.pdf.", allow_filenames=True) == "error en <archivo>."
    assert support.sanitize_value("hoja.pdf", allow_filenames=False) == "hoja.pdf"
    assert support.sanitize_value("   ", allow_filenames=True) == "No disponible"


def test_form_urls_and_invalid_kind():
    assert support.form_url("problem") == support.FORM_PROBLEM_URL
    assert support.form_url("suggestion") == support.FORM_SUGGESTION_URL
    assert support.FORM_PROBLEM_URL.startswith("https://docs.google.com/forms/d/e/")
    assert support.FORM_SUGGESTION_URL.startswith("https://docs.google.com/forms/d/e/")
    assert support.FORM_PROBLEM_URL != support.FORM_SUGGESTION_URL
    assert "usp=publish-editor" not in support.FORM_PROBLEM_URL
    assert "usp=publish-editor" not in support.FORM_SUGGESTION_URL
    with pytest.raises(ValueError):
        support.form_url("other")


def test_releases_url_is_the_public_versions_page():
    assert support.RELEASES_URL == "https://github.com/rubolver/CorrecTest/releases"
    assert support.RELEASES_URL.startswith("https://")
    assert "?" not in support.RELEASES_URL and "#" not in support.RELEASES_URL
    assert "utm" not in support.RELEASES_URL.lower()


def test_news_model_contains_the_approved_local_text():
    news = support.news_model("9.9.9")
    assert news["heading"] == "Novedades"
    assert news["version_line"] == "Versión 9.9.9"
    assert news["items"] == [
        "Corrige lotes de exámenes tipo test a partir de fotos o PDF escaneados.",
        "Genera hojas de respuestas listas para imprimir, con identificación de modelo y bloque y casillas para DNI/NIE.",
        "Señala las respuestas dudosas para que las revises, en lugar de adivinarlas.",
        "Todo funciona en tu ordenador: el programa no envía por sí mismo imágenes ni datos.",
    ]
    assert news["upcoming_title"] == "Próximamente"
    assert news["upcoming_text"] == (
        "CorrecTest seguirá creciendo con nuevas funcionalidades. Lo que llegue primero "
        "dependerá de lo que necesites: cuéntanos qué echas en falta desde esta pestaña."
    )
    for lang in ("eu", "en"):
        i18n.set_language(lang)
        localized = support.news_model("9.9.9")
        assert localized["heading"] != news["heading"]
        assert localized["upcoming_title"] != news["upcoming_title"]
        assert "9.9.9" in localized["version_line"]
        assert len(localized["items"]) == 4
        assert all(localized["items"])
        assert localized["upcoming_text"]


def test_all_new_keys_exist_in_three_languages():
    for lang in ("es", "eu", "en"):
        i18n.set_language(lang)
        for key in NEW_KEYS:
            translated = i18n.t(key)
            assert translated
            if lang != "es":
                assert translated != key, f"Missing {lang} translation for {key!r}"


def test_support_imports_without_tkinter_or_network():
    root = Path(__file__).resolve().parents[1]
    code = """
import sys
class TkBlocker:
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "tkinter" or fullname.startswith("tkinter."):
            raise ImportError("tkinter blocked")
        return None
sys.meta_path.insert(0, TkBlocker())
import socket, urllib.request
def fail(*args, **kwargs):
    raise AssertionError("network called")
socket.socket = fail
urllib.request.urlopen = fail
from correctest import support, i18n
assert "tkinter" not in sys.modules
assert support.build_diagnostic(command="grade", error=None).count("\\n") == 5
assert len(support.news_model()["items"]) == 4
assert support.RELEASES_URL == "https://github.com/rubolver/CorrecTest/releases"
print("ok")
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().splitlines()[-1] == "ok"
