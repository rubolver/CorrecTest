import ast
import string
import tkinter as tk
from pathlib import Path

import pytest

from correctest import correction as correction, dialogs as dialogs, generator as generator, gui, i18n, i18n_en, i18n_eu, keys, reports as reports


@pytest.fixture(autouse=True)
def _idioma_castellano():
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


def _textos(widget):
    result = []
    for child in widget.winfo_children():
        try:
            text = child.cget("text")
            if text:
                result.append(str(text))
        except (tk.TclError, ValueError):
            pass
        result += _textos(child)
    return result


def test_traducir_textos_con_parametros():
    assert i18n.t("Versión {version}", version="0.1") == "Versión 0.1"
    i18n.set_language("eu")
    assert i18n.t("Versión {version}", version="0.1") == "Bertsioa 0.1"
    i18n.set_language("en")
    assert i18n.t("Versión {version}", version="0.1") == "Version 0.1"


def test_textos_identidad_institucional_en_tres_idiomas():
    esperado = {
        "es": "Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU)",
        "eu": "Euskal Herriko Unibertsitatea / Universidad del País Vasco (EHU)",
        "en": "University of the Basque Country / Euskal Herriko Unibertsitatea (EHU)",
    }
    facultad = {
        "es": "Facultad de Ciencias Sociales y de la Comunicación",
        "eu": "Gizarte eta Komunikazio Zientzien Fakultatea",
        "en": "Faculty of Social Sciences and Communication",
    }
    departamento = {
        "es": "Departamento de Comunicación Audiovisual y Publicidad",
        "eu": "Ikus-entzunezko Komunikazio eta Publizitate Saila",
        "en": "Department of Audiovisual Communication and Advertising",
    }
    for language, name in esperado.items():
        i18n.set_language(language)
        assert i18n.t(gui.INSTITUTION_KEY) == name
        assert "(EHU)" in name and "UPV/EHU" not in name
        assert i18n.t(gui.FACULTY_KEY) == facultad[language]
        assert i18n.t(gui.DEPARTMENT_KEY) == departamento[language]
        assert i18n.t(gui.INSTITUTION_HEADING_KEY)
        assert i18n.t("ORCID: {orcid}", orcid=gui.ORCID) == f"ORCID: {gui.ORCID}"
        assert i18n.t("DOI: {doi}", doi="10.5281/zenodo.1234567") == "DOI: 10.5281/zenodo.1234567"


def test_boton_junto_a_acerca_de_cambia_idioma_y_conserva_datos(root):
    app = gui.Application(root)
    root.update()
    textos = _textos(root)
    assert "Acerca de" in textos and "Idioma: Castellano" in textos
    assert gui.TAGLINE in textos
    assert i18n.t(gui.INSTITUTION_KEY) in textos
    assert not any("by Rubén Olveira-Araujo" in text for text in textos)
    assert app.root.title().endswith("Exámenes tipo test")

    app.var_subject.set("Física")
    app.var_model.set("B")
    app.txt_instructions.delete("1.0", "end")
    app.txt_instructions.insert("1.0", "Mi instrucción")

    app._change_language()
    root.update()
    textos = _textos(root)
    assert i18n.language() == "eu"
    assert "Honi buruz" in textos and "Hizkuntza: Euskara" in textos
    assert gui.TAGLINE in textos
    assert i18n.t(gui.INSTITUTION_KEY) in textos
    assert "Zuzendu azterketak" in textos
    assert "Sortu txantiloia" in app.notebook.tab(0, "text")
    assert app.root.title().endswith("Test motako azterketak")
    assert app.var_subject.get() == "Física"
    assert app.var_model.get() == "B"
    assert app.txt_instructions.get("1.0", "end-1c") == "Mi instrucción"

    app._change_language()
    root.update()
    textos = _textos(root)
    assert i18n.language() == "en"
    assert "About" in textos and "Language: English" in textos
    assert gui.TAGLINE in textos
    assert i18n.t(gui.INSTITUTION_KEY) in textos
    assert "Grade exams" in textos
    assert app.root.title().endswith("Multiple-choice exams")
    assert app.var_subject.get() == "Física"

    app._change_language()
    root.update()
    assert i18n.language() == "es"
    assert "Acerca de" in _textos(root)
    assert app.root.title().endswith("Exámenes tipo test")


def test_instrucciones_por_defecto_se_traducen_si_no_se_han_editado(root):
    app = gui.Application(root)
    root.update()
    original = "\n".join(generator.DEFAULT_INSTRUCTIONS)
    assert app.txt_instructions.get("1.0", "end-1c") == original

    app._change_language()
    root.update()
    assert app.txt_instructions.get("1.0", "end-1c") == "\n".join(
        generator.default_instructions())
    assert app.txt_instructions.get("1.0", "end-1c") != original
    assert app.var_block.get() == "1"

    app.var_block.set(app.cmb_block["values"][0])
    app._change_language()
    root.update()
    assert app.var_block.get() == app.cmb_block["values"][0]
    assert app.cmb_block["values"][0] == "No block"


def test_resultados_cargados_se_conservan_al_cambiar_idioma(root, tmp_path):
    app = gui.Application(root)
    data = {
        "hojas": [{"hoja": "a.png", "dni": "12345678Z", "codigo": "A1", "estado": "ok",
                   "nota": 7.5, "respuestas": ["A"], "clave": ["A"]}],
        "examenes": {"A1": {"codigo": "A1", "items": 1, "opciones": "ABCD",
                            "clave": ["A"], "clave_texto": "A"}},
        "config": {"opciones": "ABCD", "acierto": 1.0, "fallo": -1 / 3, "blanco": 0.0,
                   "nota_sobre": 10.0, "ponderacion": "igual", "pesos": {}},
        "pendientes": [], "errores": [], "dni_repetidos": [],
    }
    app.results_data = data
    app.results_folder = tmp_path
    app._render_grading_keys(use_config=data["config"])
    app.key_entries["A1"][0].set("A")
    app._fill_grades_table(data)
    app._change_language()
    root.update()
    assert i18n.language() == "eu"
    assert app.key_entries["A1"][0].get() == "A"
    assert app.grades_table["columns"][-1] == "Azken nota"
    assert len(app.grades_table.get_children()) == 1


def test_dialogo_propio_y_revision_en_otros_idiomas(root, tmp_path):
    (tmp_path / "sub").mkdir()
    i18n.set_language("eu")
    dlg = dialogs.PathDialog(root, "Aukeratu", "folder", initial_directory=tmp_path)
    root.update()
    buttons = _textos(dlg)
    assert "Mahaigaina" in buttons and "Hasiera" in buttons
    assert any("[Karpeta] sub" in text for text in buttons) or \
        any("[Karpeta] sub" in dlg.lst.get(i) for i in range(dlg.lst.size()))
    dlg._cancel()

    i18n.set_language("en")
    dlg = dialogs.PathDialog(root, "Choose", "folder", initial_directory=tmp_path)
    root.update()
    buttons = _textos(dlg)
    assert "Desktop" in buttons and "Home" in buttons
    dlg._cancel()


def test_revision_html_en_euskera_e_ingles(tmp_path):
    pending = [{"hoja": "a.png", "campo": "dni", "motivo": "falta la letra", "recorte": ""}]
    i18n.set_language("eu")
    path = tmp_path / "eu.html"
    correction._review_page(path, pending, "ABCD")
    pagina = path.read_text(encoding="utf-8")
    assert "Berrikuspen eskuzkoa" in pagina
    assert "Gorde emaitzen karpetan" in pagina
    assert "const previas = {};" in pagina

    i18n.set_language("en")
    path = tmp_path / "en.html"
    correction._review_page(path, pending, "ABCD")
    pagina = path.read_text(encoding="utf-8")
    assert "Manual review" in pagina
    assert "Save to results folder" in pagina
    assert "DNI or code" in pagina


def test_informes_y_plantillas_en_otros_idiomas(tmp_path):
    i18n.set_language("en")
    data = {"hojas": [{"dni": "12345678Z", "codigo": "A1", "estado": "ok", "nota": 8.0}],
             "examenes": {"A1": {"items": 4, "opciones": "ABCD"}},
             "config": {"ponderacion": "igual", "pesos": {}}}
    cabecera, filas = reports.student_table(data)
    assert cabecera[-1] == "Final grade"
    assert filas == [["12345678Z", 8.0, 8.0]]
    assert generator.default_instructions()[0] == "Fill in the desired answer in black."

    i18n.set_language("eu")
    cabecera, _filas = reports.student_table(data)
    assert cabecera[-1] == "Azken nota"
    assert generator.default_instructions()[0] == "Bete nahi duzun erantzuna beltzez."


def test_all_literal_translations_are_complete_and_consistent():
    package = Path(__file__).resolve().parents[1] / "correctest"
    literal_keys = set()
    for path in package.glob("*.py"):
        if path.name in ("i18n_en.py", "i18n_eu.py"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and node.args:
                function = node.func
                name = function.id if isinstance(function, ast.Name) else (
                    function.attr if isinstance(function, ast.Attribute) else "")
                if name in ("t", "translate") and isinstance(node.args[0], ast.Constant) \
                        and isinstance(node.args[0].value, str):
                    literal_keys.add(node.args[0].value)

    def placeholders(text):
        return sorted({field for _, field, _, _ in string.Formatter().parse(text)
                       if field is not None})

    tables = {"en": i18n_en.TEXTOS, "eu": i18n_eu.TEXTOS}
    for language, table in tables.items():
        for key in literal_keys:
            assert key in table, f"Missing {language} translation for {key!r}"
            translated = table[key]
            assert translated, f"Empty {language} translation for {key!r}"
            assert placeholders(key) == placeholders(translated), \
                f"Placeholder mismatch in {language} for {key!r}: {translated!r}"
        # Corrupted accents previously became literal question marks inside words.
        for key in table:
            if "?" in key:
                assert "¿" in key, f"Corrupted {language} key: {key!r}"
        assert keys.FORMATS_HELP in table
        for dynamic in (
            "asignatura", "convocatoria", "Corregida", "Pendiente de revisión",
            "Sin respuestas correctas", "Acierto", "Fallo", "Blanco", "Anulada",
            "Revisar", "Pendiente", "REPETIDO",
            "Distractor sin elecciones: {opciones}",
            "Distractores sin elecciones: {opciones}",
        ):
            assert dynamic in table
