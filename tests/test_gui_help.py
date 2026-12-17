import gc
import tkinter as tk

import pytest

from correctest import __version__, gui, i18n, support

PRIVACY = (
    "No incluyas datos personales (nombres, DNI/NIE, notas, imágenes ni "
    "archivos de alumnado). El envío se realiza a través de Google Forms, "
    "un servicio externo del proyecto."
)
COMMITMENT = (
    "Las incidencias y sugerencias se revisan según disponibilidad; no se "
    "garantiza respuesta individual ni un plazo concreto."
)
FALLBACK = "No se pudo abrir el navegador. Copia este enlace y ábrelo manualmente:"


@pytest.fixture(autouse=True)
def _spanish():
    i18n.set_language("es")
    yield
    i18n.set_language("es")


@pytest.fixture
def root():
    try:
        window = tk.Tk()
    except tk.TclError:
        pytest.skip("Tk no disponible en este entorno")
    window.withdraw()
    yield window
    window.destroy()
    gc.collect()


def _texts(widget):
    result = []
    for child in widget.winfo_children():
        try:
            text = child.cget("text")
            if text:
                result.append(str(text))
        except (tk.TclError, ValueError):
            pass
        result += _texts(child)
    return result


def test_help_tab_is_local_scrollable_and_shows_diagnostic_and_news(root, monkeypatch):
    browser_calls = []
    monkeypatch.setattr(
        gui.webbrowser, "open", lambda *args, **kwargs: browser_calls.append(args) or True
    )
    app = gui.Application(root)
    root.update()
    assert app.notebook.index("end") == 3
    assert "Ayuda y comentarios" in str(app.notebook.tab(2, "text"))
    assert app.canvas_help.winfo_exists()
    assert str(app.scroll_help.cget("orient")) == "vertical"
    assert app.canvas_help.cget("yscrollcommand")
    assert browser_calls == []

    widget_text = app.help_diagnostic_widget.get("1.0", "end-1c")
    assert widget_text == app.help_diagnostic_text == support.build_diagnostic()
    assert str(app.help_diagnostic_widget.cget("state")) == "disabled"
    lines = widget_text.splitlines()
    assert len(lines) == 6
    assert lines[0] == f"Versión de CorrecTest: {__version__}"
    assert lines[4] == "Orden ejecutada: No disponible"
    assert lines[5] == "Mensaje de error: No disponible"

    texts = _texts(root)
    assert str(app.frame_help.winfo_children()[0].cget("text")) == "Novedades"
    section_order = [
        str(child.cget("text"))
        for child in app.frame_help.winfo_children()
        if str(child.cget("text")) in (
            "Novedades",
            "Informar de un problema",
            "Sugerir una mejora",
            "Información de diagnóstico",
        )
    ]
    assert section_order == [
        "Novedades",
        "Informar de un problema",
        "Sugerir una mejora",
        "Información de diagnóstico",
    ]
    assert texts.index("Novedades") < texts.index(PRIVACY)
    assert PRIVACY in texts
    assert COMMITMENT in texts
    assert "Novedades" in texts
    assert f"Versión {__version__}" in texts
    assert "Próximamente" in texts
    for item in support.news_model()["items"]:
        assert any(item in text for text in texts)
    assert any(support.news_model()["upcoming_text"] in text for text in texts)

    problem_entry = app.help_form_entries["problem"]
    suggestion_entry = app.help_form_entries["suggestion"]
    assert problem_entry.get() == support.FORM_PROBLEM_URL
    assert suggestion_entry.get() == support.FORM_SUGGESTION_URL
    assert str(problem_entry.cget("state")) == "readonly"
    assert str(suggestion_entry.cget("state")) == "readonly"
    assert app.help_form_feedback["problem"].get() == ""
    assert app.help_form_feedback["suggestion"].get() == ""


def test_form_opening_uses_approved_urls_and_falls_back_on_error(root, monkeypatch):
    app = gui.Application(root)
    root.update()
    calls = []
    monkeypatch.setattr(
        gui.webbrowser,
        "open",
        lambda url, new=0: calls.append((url, new)) or True,
    )
    assert app._open_form("problem") is True
    assert calls[-1][0] == support.FORM_PROBLEM_URL
    assert app.help_form_feedback["problem"].get() == ""

    monkeypatch.setattr(gui.webbrowser, "open", lambda *args, **kwargs: False)
    assert app._open_form("suggestion") is False
    assert app.help_form_feedback["suggestion"].get() == FALLBACK
    assert app.help_form_entries["suggestion"].get() == support.FORM_SUGGESTION_URL

    def boom(*args, **kwargs):
        raise RuntimeError("no browser")

    monkeypatch.setattr(gui.webbrowser, "open", boom)
    assert app._open_form("problem") is False
    assert app.help_form_feedback["problem"].get() == FALLBACK
    assert app.help_form_entries["problem"].get() == support.FORM_PROBLEM_URL


def test_help_copies_exact_diagnostic_and_form_links(root):
    app = gui.Application(root)
    root.update()
    app._copy_form_link("problem")
    root.update()
    assert root.clipboard_get() == support.FORM_PROBLEM_URL
    app._copy_form_link("suggestion")
    root.update()
    assert root.clipboard_get() == support.FORM_SUGGESTION_URL

    shown = app.help_diagnostic_widget.get("1.0", "end-1c")
    app._copy_diagnostic()
    root.update()
    assert root.clipboard_get() == shown == app.help_diagnostic_text


def test_help_tab_changes_language_without_opening_browser(root, monkeypatch):
    browser_calls = []
    monkeypatch.setattr(
        gui.webbrowser, "open", lambda *args, **kwargs: browser_calls.append(args) or True
    )
    app = gui.Application(root)
    root.update()
    app.notebook.select(2)
    app.var_subject.set("Física")
    app._change_language()
    root.update()
    assert i18n.language() == "eu"
    assert "Laguntza eta iritziak" in str(app.notebook.tab(2, "text"))
    assert app.notebook.index("current") == 2
    assert app.var_subject.get() == "Física"
    texts = _texts(root)
    assert i18n.t(PRIVACY) in texts
    assert i18n.t(COMMITMENT) in texts
    assert i18n.t("Novedades") in texts
    assert "CorrecTest bertsioa:" in app.help_diagnostic_text
    assert "Euskara (eu)" in app.help_diagnostic_text
    assert app.help_diagnostic_widget.get("1.0", "end-1c") == app.help_diagnostic_text
    for key in ("Ayuda y comentarios", "Informar de un problema", "Sugerir una mejora",
                "Copiar enlace", "Copiar diagnóstico", "Novedades", "Próximamente"):
        assert i18n.t(key) != key

    app._change_language()
    root.update()
    assert i18n.language() == "en"
    assert "Help and feedback" in str(app.notebook.tab(2, "text"))
    texts = _texts(root)
    assert i18n.t(PRIVACY) in texts
    assert i18n.t(COMMITMENT) in texts
    assert i18n.t("Novedades") in texts
    assert "CorrecTest version:" in app.help_diagnostic_text
    assert "English (en)" in app.help_diagnostic_text
    assert browser_calls == []


def test_help_empty_news_keeps_upcoming_section(root, monkeypatch):
    monkeypatch.setattr(
        support,
        "news_model",
        lambda version=None: {
            "heading": "Novedades",
            "version_line": f"Versión {__version__}",
            "items": [],
            "upcoming_title": "Próximamente",
            "upcoming_text": "Texto de próximas funcionalidades.",
        },
    )
    app = gui.Application(root)
    root.update()
    texts = _texts(root)
    assert "No hay novedades anunciadas." in texts
    assert "Próximamente" in texts
    assert "Texto de próximas funcionalidades." in texts


def test_releases_action_is_placed_at_the_end_of_news_and_fallback_is_hidden(root):
    app = gui.Application(root)
    root.update()
    news_children = app.help_news_frame.pack_slaves()
    assert news_children[-1] is app.help_updates_button
    assert str(app.help_updates_button.cget("text")) == "Ver versiones publicadas en GitHub"
    assert app.frame_help.pack_slaves()[0] is app.help_news_frame
    assert str(app.frame_help.pack_slaves()[1].cget("text")) == "Informar de un problema"
    assert app.help_updates_fallback.winfo_manager() == ""
    assert app.help_updates_link_var.get() == support.RELEASES_URL
    assert str(app.help_updates_entry.cget("state")) == "readonly"
    assert app.help_updates_feedback.get() == ""


def test_releases_action_opens_exact_url_and_fallback_appears_only_on_failure(root, monkeypatch):
    app = gui.Application(root)
    root.update()
    calls = []
    monkeypatch.setattr(
        gui.webbrowser,
        "open",
        lambda url, new=0: calls.append((url, new)) or True,
    )

    assert app._open_releases() is True
    assert calls[-1] == (support.RELEASES_URL, 2)
    assert app.help_updates_feedback.get() == ""
    assert app.help_updates_fallback.winfo_manager() == ""

    monkeypatch.setattr(gui.webbrowser, "open", lambda *args, **kwargs: False)
    assert app._open_releases() is False
    root.update()
    assert calls[-1] == (support.RELEASES_URL, 2)
    assert app.help_updates_feedback.get() == FALLBACK
    assert app.help_updates_fallback.winfo_manager() == "pack"
    assert app.help_updates_entry.get() == support.RELEASES_URL
    assert str(app.help_updates_entry.cget("state")) == "readonly"
    assert app.help_news_frame.pack_slaves().count(app.help_updates_fallback) == 1

    app._copy_releases_link()
    root.update()
    assert root.clipboard_get() == support.RELEASES_URL

    def boom(*args, **kwargs):
        raise RuntimeError("no browser")

    monkeypatch.setattr(gui.webbrowser, "open", boom)
    assert app._open_releases() is False
    root.update()
    assert app.help_updates_feedback.get() == FALLBACK
    assert app.help_updates_fallback.winfo_manager() == "pack"
    assert app.help_news_frame.pack_slaves().count(app.help_updates_fallback) == 1

    monkeypatch.setattr(gui.webbrowser, "open", lambda *args, **kwargs: True)
    assert app._open_releases() is True
    root.update()
    assert app.help_updates_feedback.get() == ""
    assert app.help_updates_fallback.winfo_manager() == ""


def test_releases_action_translated_in_eu_and_en_without_opening_browser(root, monkeypatch):
    browser_calls = []
    monkeypatch.setattr(
        gui.webbrowser, "open", lambda *args, **kwargs: browser_calls.append(args) or True
    )
    app = gui.Application(root)
    root.update()
    assert "Ver versiones publicadas en GitHub" in _texts(root)

    app._change_language()
    root.update()
    assert i18n.language() == "eu"
    eu_text = i18n.t("Ver versiones publicadas en GitHub")
    assert eu_text != "Ver versiones publicadas en GitHub"
    assert eu_text in _texts(root)
    assert app.help_updates_fallback.winfo_manager() == ""

    app._change_language()
    root.update()
    assert i18n.language() == "en"
    en_text = i18n.t("Ver versiones publicadas en GitHub")
    assert en_text != "Ver versiones publicadas en GitHub"
    assert en_text in _texts(root)
    assert app.help_updates_fallback.winfo_manager() == ""
    assert browser_calls == []


def test_releases_help_tab_does_not_use_network(root, monkeypatch):
    import http.client
    import socket
    import urllib.request

    def fail(*args, **kwargs):
        raise AssertionError("network called")

    monkeypatch.setattr(socket, "socket", fail)
    monkeypatch.setattr(socket, "create_connection", fail)
    monkeypatch.setattr(urllib.request, "urlopen", fail)
    monkeypatch.setattr(http.client, "HTTPConnection", fail)
    monkeypatch.setattr(http.client, "HTTPSConnection", fail)
    browser_calls = []
    monkeypatch.setattr(
        gui.webbrowser,
        "open",
        lambda url, new=0: browser_calls.append((url, new)) or True,
    )

    app = gui.Application(root)
    root.update()
    assert app._open_releases() is True
    app._change_language()
    root.update()
    app._copy_releases_link()
    root.update()
    assert root.clipboard_get() == support.RELEASES_URL
    assert browser_calls == [(support.RELEASES_URL, 2)]
