import gc
import random
import tkinter as tk
from tkinter import font as tkfont

import cv2
import pytest
from PIL import Image

from correctest import __version__, dialogs, generator, gui, i18n, template
from simular import rellenar

dialogs = dialogs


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


INTRO_KEY = (
    "Añade las plantillas PDF de tus exámenes (la plantilla original que aporta la aplicación, "
    "sin rellenar ni modificar), elige la carpeta de escaneos (donde están los archivos PDF, "
    "PNG, JPG, JPEG, TIFF o BMP de los exámenes; solo esos archivos) y la de resultados "
    "(donde se guardarán los resultados del análisis), y pulsa «Corregir exámenes». Para "
    "calcular las notas, indica las respuestas correctas de cada examen (puedes escribirlas, "
    "cargarlas desde Excel/CSV o leerlas de una hoja rellenada). Si aún no las tienes, puedes "
    "corregir ahora y añadirlas más tarde con «Recalcular notas» sin volver a escanear."
)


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


def _widgets(widget):
    for child in widget.winfo_children():
        yield child
        yield from _widgets(child)


def _mark_sentinel(template, image):
    _nie, digits_boxes, _letra = template.dni
    for column in digits_boxes:
        x0, y0, x1, y1 = column[0]
        cv2.rectangle(image, (round(x0 + 1), round(y0 + 1)),
                      (round(x1 - 1), round(y1 - 1)), 30, -1)
    return image


def _key_sheet(tmp_path, answer="ABCDA", items=5):
    pdf = tmp_path / "A1.pdf"
    generator.generate_template(pdf, "A", 1, None, items)
    loaded = template.load(pdf)
    marks = {(q, 0, "ABCD".index(ch)): 30 for q, ch in enumerate(answer)}
    image = _mark_sentinel(loaded, rellenar(loaded, marks, random.Random(1)))
    sheet = tmp_path / "clave.png"
    assert cv2.imwrite(str(sheet), image)
    return pdf, sheet


def test_gui_scroll_tagline_intro_and_terminology(root):
    app = gui.Application(root)
    root.update()
    assert app.canvas_templates.winfo_exists()
    assert app.canvas_grading.winfo_exists()
    assert str(app.scroll_templates.cget("orient")) == "vertical"
    assert str(app.scroll_grading.cget("orient")) == "vertical"
    assert app.canvas_grading.cget("yscrollcommand")
    assert app.var_items.get() == "30"
    assert int(float(app.spn_items.cget("to"))) == 50
    assert app.var_logo.get() == ""

    texts = _texts(root)
    assert gui.TAGLINE in texts
    assert "El corrector más rápido de la EHU." not in texts
    assert INTRO_KEY in texts
    assert not any("Añade las plantillas PDF de tus exámenes, elige la carpeta" in x for x in texts)
    assert "Respuestas correctas (opcional) y puntuación" in texts
    assert "Cargar respuestas correctas desde Excel/CSV…" in texts
    assert "Leer respuestas correctas de una hoja…" in texts
    assert not any("Clave de respuestas" in x for x in texts)

    geometry = root.geometry().split("+")[0]
    width, height = (int(v) for v in geometry.split("x"))
    assert width <= root.winfo_screenwidth()
    assert height <= root.winfo_screenheight()


def test_institutional_footer_and_header_without_byline(root):
    app = gui.Application(root)
    root.update()
    texts = _texts(root)
    assert gui.TAGLINE in texts
    assert not any("by Rubén Olveira-Araujo" in text for text in texts)
    assert i18n.t(gui.INSTITUTION_KEY) in texts
    assert "(EHU)" in i18n.t(gui.INSTITUTION_KEY)
    assert "UPV/EHU" not in i18n.t(gui.INSTITUTION_KEY)
    assert f"{gui.APP} {__version__} · {i18n.t('Licencia MIT')}" in texts
    assert gui.COPYRIGHT == "© 2026 Rubén Olveira-Araujo"
    assert gui.COPYRIGHT in texts
    assert app._footer_logo is not None


def test_footer_copyright_fits_minimum_width_in_all_languages(root):
    app = gui.Application(root)
    root.update_idletasks()
    for language in ("es", "eu", "en"):
        i18n.set_language(language)
        for child in list(root.winfo_children()):
            child.destroy()
        app._styles()
        app._build_interface()
        root.update_idletasks()
        texts = _texts(root)
        assert gui.COPYRIGHT in texts
        assert i18n.t(gui.INSTITUTION_KEY) in texts
        assert f"{gui.APP} {__version__} · {i18n.t('Licencia MIT')}" in texts
        footer = next(child for child in root.winfo_children()
                      if isinstance(child, tk.Frame) and any(
                          isinstance(widget, tk.Label)
                          and str(widget.cget("text")) == gui.COPYRIGHT
                          for widget in child.winfo_children()))
        required = 0
        for widget in footer.winfo_children():
            padx = widget.pack_info().get("padx", 0)
            padx = sum(int(value) for value in padx) if isinstance(padx, (tuple, list)) else 2 * int(padx)
            required += widget.winfo_reqwidth() + padx
        assert required <= 900


def test_header_tagline_has_larger_font_and_fits_minimum_width(root):
    app = gui.Application(root)
    root.update_idletasks()
    for language in ("es", "eu", "en"):
        i18n.set_language(language)
        for child in list(root.winfo_children()):
            child.destroy()
        app._styles()
        app._build_interface()
        root.update_idletasks()
        header = next(child for child in root.winfo_children()
                      if isinstance(child, tk.Frame) and str(child.cget("bg")).upper() == gui.NAVY.upper())
        children = header.winfo_children()
        tagline = next(widget for widget in children
                       if isinstance(widget, tk.Label) and str(widget.cget("text")) == gui.TAGLINE)
        tagline_font = tkfont.Font(root=root, font=tagline.cget("font"))
        assert tagline_font.actual("size") == 10
        assert tagline_font.actual("slant") == "italic"
        required = 0
        for widget in children:
            padx = widget.pack_info().get("padx", 0)
            padx = sum(int(value) for value in padx) if isinstance(padx, (tuple, list)) else 2 * int(padx)
            required += widget.winfo_reqwidth() + padx
        assert required <= 900


def test_institutional_footer_without_logo_still_shows_text(root, tmp_path, monkeypatch):
    monkeypatch.setattr(gui, "resource_path", lambda _rel: tmp_path / "missing.png")
    app = gui.Application(root)
    root.update()
    assert app._footer_logo is None
    assert i18n.t(gui.INSTITUTION_KEY) in _texts(root)


def test_about_dialog_institutional_card_and_orcid_link(root, monkeypatch):
    app = gui.Application(root)
    calls = []
    monkeypatch.setattr(gui.webbrowser, "open",
                        lambda url, new=0: calls.append((url, new)) or True)
    dlg = tk.Toplevel(root)
    app._build_about(dlg)
    root.update_idletasks()
    texts = _texts(dlg)
    assert i18n.t(gui.INSTITUTION_HEADING_KEY).upper() in texts
    assert gui.AUTHOR in texts
    for affiliation_key in (gui.INSTITUTION_KEY, gui.FACULTY_KEY, gui.DEPARTMENT_KEY):
        assert i18n.t(affiliation_key) in texts
    orcid_text = i18n.t("ORCID: {orcid}", orcid=gui.ORCID)
    assert orcid_text in texts
    assert app._about_logo is not None
    assert calls == []

    orcid_button = next(
        widget for widget in _widgets(dlg)
        if isinstance(widget, tk.Button) and str(widget.cget("text")) == orcid_text
    )
    orcid_button.invoke()
    assert calls == [(gui.ORCID_URL, 2)]
    dlg.destroy()


def test_about_dialog_shows_clickable_version_doi(root, monkeypatch):
    assert gui.DOI == "10.5281/zenodo.25333474"
    assert gui.DOI_URL == "https://doi.org/10.5281/zenodo.25333474"
    app = gui.Application(root)
    calls = []
    monkeypatch.setattr(gui.webbrowser, "open",
                        lambda url, new=0: calls.append((url, new)) or True)
    dlg = tk.Toplevel(root)
    app._build_about(dlg)
    root.update_idletasks()
    doi_text = i18n.t("DOI: {doi}", doi=gui.DOI)
    assert doi_text in _texts(dlg)
    assert calls == []
    doi_button = next(
        widget for widget in _widgets(dlg)
        if isinstance(widget, tk.Button) and str(widget.cget("text")) == doi_text
    )
    doi_button.invoke()
    assert calls == [(gui.DOI_URL, 2)]
    dlg.destroy()


def test_gui_logo_controls_and_language_state(root, tmp_path, monkeypatch):
    app = gui.Application(root)
    root.update()
    logo = tmp_path / "logo.png"
    Image.new("RGB", (100, 40), (30, 80, 150)).save(logo)
    monkeypatch.setattr(dialogs, "open_files", lambda *a, **k: str(logo))
    app._choose_logo()
    assert app.var_logo.get() == str(logo)
    app.var_items.set("50")
    app._change_language()
    root.update()
    assert i18n.language() == "eu"
    assert app.var_logo.get() == str(logo)
    assert app.var_items.get() == "50"
    assert gui.TAGLINE in _texts(root)
    app._change_language()
    root.update()
    assert i18n.language() == "en"
    assert gui.TAGLINE in _texts(root)
    assert "El corrector más rápido de la EHU." not in _texts(root)
    assert "Correct answers (optional) and scoring" in _texts(root)
    app._use_ehu_logo()
    assert app.var_logo.get() == ""


def test_gui_generate_with_custom_logo(root, tmp_path, monkeypatch):
    app = gui.Application(root)
    logo = tmp_path / "logo.png"
    Image.new("RGB", (80, 30), (30, 80, 150)).save(logo)
    out = tmp_path / "salida.pdf"
    app.var_logo.set(str(logo))
    app.var_template_output.set(str(out))
    app.var_items.set("7")
    messages = []
    monkeypatch.setattr(gui.messagebox, "showinfo", lambda *a, **k: messages.append(a))
    monkeypatch.setattr(gui.messagebox, "showerror", lambda *a, **k: messages.append(a))
    app._generate_template()
    assert out.exists()
    assert template.read_layout(out)["items"] == 7
    assert messages and messages[0][0] == "Plantilla generada"


def test_gui_manual_correct_answers_entry_is_visible_and_editable(root, tmp_path, monkeypatch):
    pdf = tmp_path / "A1.pdf"
    generator.generate_template(pdf, "A", 1, None, 5)
    app = gui.Application(root)
    root.update()
    monkeypatch.setattr(dialogs, "open_files", lambda *a, **k: [str(pdf)])
    app._add_templates()
    root.update()
    app.notebook.select(1)
    root.update()
    assert "A1" in app.key_entries
    var = app.key_entries["A1"][0]
    entries = []

    def walk(widget):
        for child in widget.winfo_children():
            if child.winfo_class() == "TEntry":
                entries.append(child)
            walk(child)

    walk(app.keys_frame)
    entry = next(e for e in entries if str(e.cget("textvariable")) == str(var))
    assert entry.winfo_ismapped()
    assert entry.winfo_rootx() + entry.winfo_width() <= \
        app.frame_grading.winfo_rootx() + app.frame_grading.winfo_width()
    var.set("ABCDA")
    keys, _puntuacion = app._read_keys_and_scoring()
    assert keys == {"A1": "ABCDA"}

    app._change_language()
    root.update()
    assert app.key_entries["A1"][0].get() == "ABCDA"


def test_explicit_no_key_checkbox_and_review_availability(root, tmp_path, monkeypatch):
    pdf = tmp_path / "A1.pdf"
    generator.generate_template(pdf, "A", 1, None, 5)
    app = gui.Application(root)
    root.update()
    monkeypatch.setattr(dialogs, "open_files", lambda *a, **k: [str(pdf)])
    app._add_templates()
    root.update()
    assert "A1" in app.no_key_vars
    app.key_entries["A1"][0].set("ABCDA")
    app.no_key_vars["A1"].set(True)
    app._toggle_no_key("A1")
    read_keys, _scoring = app._read_keys_and_scoring()
    assert read_keys == {"A1": ""}
    app._change_language()
    root.update()
    assert app.no_key_vars["A1"].get() is True
    read_keys, _scoring = app._read_keys_and_scoring()
    assert read_keys == {"A1": ""}
    app.no_key_vars["A1"].set(False)
    app._toggle_no_key("A1")
    read_keys, _scoring = app._read_keys_and_scoring()
    assert read_keys == {"A1": "ABCDA"}

    folder = tmp_path / "res"
    folder.mkdir()
    (folder / "revision.html").write_text("<html></html>", encoding="utf-8")
    blocking = {"hojas": [{"incidencias": [{"bloqueante": True}]}], "pendientes": []}
    assert app._review_available(blocking, folder)
    assert not app._review_available({"hojas": [], "pendientes": []}, folder)
    assert not app._review_available(blocking, tmp_path / "missing")


def test_gui_read_correct_answers_from_sheet(root, tmp_path, monkeypatch):
    pdf, sheet = _key_sheet(tmp_path)
    app = gui.Application(root)
    root.update()
    monkeypatch.setattr(dialogs, "open_files", lambda *a, **k: [str(pdf)])
    app._add_templates()
    root.update()
    assert "A1" in app.key_entries
    app.key_entries["A1"][0].set("BBBBB")
    infos = []
    errors = []
    monkeypatch.setattr(dialogs, "open_files", lambda *a, **k: str(sheet))
    monkeypatch.setattr(gui.messagebox, "showinfo", lambda *a, **k: infos.append(a))
    monkeypatch.setattr(gui.messagebox, "showerror", lambda *a, **k: errors.append(a))
    app._read_answers_from_sheet()
    assert app.key_entries["A1"][0].get() == "ABCDA"
    assert infos and not errors

    # A sheet with a blank question must not modify the existing field.
    loaded = template.load(pdf)
    marks = {(0, 0, 0): 30, (2, 0, 2): 30, (3, 0, 3): 30, (4, 0, 0): 30}
    blank_image = _mark_sentinel(loaded, rellenar(loaded, marks, random.Random(1)))
    blank_sheet = tmp_path / "en_blanco.png"
    assert cv2.imwrite(str(blank_sheet), blank_image)
    app.key_entries["A1"][0].set("BBBBB")
    infos.clear()
    errors.clear()
    monkeypatch.setattr(dialogs, "open_files", lambda *a, **k: str(blank_sheet))
    app._read_answers_from_sheet()
    assert app.key_entries["A1"][0].get() == "BBBBB"
    assert errors and "Pregunta 2" in errors[0][1]
    assert not infos
