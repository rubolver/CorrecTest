import pytest

from correctest import correction, generator, i18n, reading, reports, template


def test_cli_generate_language_and_error_codes(tmp_path):
    from correctest.cli import main
    out = tmp_path / "hoja.pdf"
    assert main(["generar", str(out), "--idioma", "en"]) == 0
    layout = template.read_layout(out)
    assert layout["instrucciones"][0] == "Fill in the desired answer in black."
    assert layout["items"] == 30
    assert main(["generar"]) == 1
    assert main(["generar", str(out), "--opciones", "9"]) == 1


def test_cli_generate_50_items_and_custom_logo(tmp_path):
    from PIL import Image
    from correctest.cli import main
    logo = tmp_path / "logo.png"
    Image.new("RGB", (100, 40), (20, 60, 140)).save(logo)
    out = tmp_path / "p50.pdf"
    assert main(["generar", str(out), "--items", "50", "--logo", str(logo)]) == 0
    assert template.read_layout(out)["items"] == 50
    assert main(["generar", str(out), "--logo", str(tmp_path / "no_existe.png")]) == 1


def test_generation_atomic_preserves_existing_on_validation_error(tmp_path):
    out = tmp_path / "hoja.pdf"
    generator.generate_template(out, "A", 1, None, 3)
    original = out.read_bytes()
    with pytest.raises(ValueError):
        generator.generate_template(out, "A", 1, ["x" * 500], 3)
    assert out.read_bytes() == original


def test_generation_rejects_bad_output_paths(tmp_path):
    with pytest.raises(ValueError):
        generator.generate_template("   ", "A", 1, None, 1)
    with pytest.raises(ValueError):
        generator.generate_template(str(tmp_path / "carpeta") + "\\", "A", 1, None, 1)


def test_generation_translates_default_instructions(tmp_path):
    for lang, expected in (("es", "Rellena con negro la respuesta deseada."),
                           ("eu", "Bete nahi duzun erantzuna beltzez."),
                           ("en", "Fill in the desired answer in black.")):
        i18n.set_language(lang)
        layout = generator.generate_template(tmp_path / f"{lang}.pdf", "A", 1, None, 2)
        assert layout["instrucciones"][0] == expected
    i18n.set_language("es")


def test_reading_x_with_option_is_pending_and_x_alone_blank():
    empty = [0.0] * 5
    x = [0.0, 0.0, 0.0, 0.0, 1.0]
    option = [1.0, 0.0, 0.0, 0.0, 0.0]
    incompatible = [1.0, 0.0, 0.0, 0.0, 1.0]
    assert reading.decide([empty, x], "ABCD") == ("", None)
    assert reading.decide([empty, incompatible], "ABCD")[0] is None
    assert reading.decide([x, option], "ABCD") == ("A", None)


def test_scoring_is_capped_at_max_and_rejects_invalid_numbers():
    cfg = {"acierto": 1.0, "fallo": -1 / 3, "blanco": 5.0, "nota_sobre": 10.0}
    assert correction.score(["", "A", "B"], "AAD", cfg)[3] == 10.0
    with pytest.raises(ValueError):
        correction._validate_numbers({**cfg, "acierto": 0})
    with pytest.raises(ValueError):
        correction._validate_numbers({**cfg, "nota_sobre": 0})


def test_duplicate_dni_uses_block_group_and_sin_bloque_is_independent():
    exams = {
        "A1": {"bloque": 1}, "B1": {"bloque": 1}, "A2": {"bloque": 2},
        "C1": {"bloque": None},
    }
    hojas = [
        {"hoja": "a.png", "codigo": "A1", "dni": "12345678Z"},
        {"hoja": "b.png", "codigo": "B1", "dni": "12345678z"},
        {"hoja": "c.png", "codigo": "A2", "dni": "12345678Z"},
        {"hoja": "d.png", "codigo": "C1", "dni": "12345678Z"},
    ]
    repeated = correction._mark_duplicate_dnis(hojas, exams)
    assert repeated == ["12345678Z"]
    assert not any(i.get("codigo") == "dni_repetido" for i in hojas[2].get("incidencias", []))
    assert not any(i.get("codigo") == "dni_repetido" for i in hojas[3].get("incidencias", []))
    assert any(i.get("codigo") == "dni_repetido" for i in hojas[0]["incidencias"])
    assert any(i.get("codigo") == "dni_repetido" for i in hojas[1]["incidencias"])


def test_weighting_rejects_unknown_exam_and_blocks_non_definitive_scores():
    exams = {"A1": {"items": 4, "bloque": 1}, "B1": {"items": 4, "bloque": 1}}
    with pytest.raises(ValueError):
        reports.normalize_weighting({"ponderacion": "manual", "pesos": {"Z9": 1}},
                                       exams)
    data = {
        "config": {"ponderacion": "igual", "pesos": {}},
        "examenes": exams,
        "hojas": [
            {"hoja": "a.png", "codigo": "A1", "dni": "12345678Z", "estado": "ok", "nota": 8.0},
            {"hoja": "b.png", "codigo": "B1", "dni": "12345678Z", "estado": "ok", "nota": 4.0,
             "incidencias": [{"codigo": "correccion_manual_invalida", "bloqueante": True}]},
        ],
    }
    _, filas = reports.student_table(data)
    assert filas[0][0] == "12345678Z"
    assert filas[0][-1] == 8.0


def test_migration_merges_corrections_entries_keeping_newest(tmp_path):
    import os
    from correctest import internals
    interna = tmp_path / ".correctest"
    interna.mkdir()
    (tmp_path / "correcciones.csv").write_text(
        "hoja;campo;valor\na.png;1;A\nb.png;dni;VIEJO\n", encoding="utf-8")
    (interna / "correcciones.csv").write_text(
        "hoja;campo;valor\nb.png;dni;NUEVO\nc.png;2;B\n", encoding="utf-8")
    os.utime(tmp_path / "correcciones.csv", (100, 100))
    os.utime(interna / "correcciones.csv", (200, 200))
    internals.migrate_legacy(tmp_path)
    contenido = (interna / "correcciones.csv").read_text(encoding="utf-8-sig")
    assert "a.png;1;A" in contenido
    assert "b.png;dni;NUEVO" in contenido
    assert "c.png;2;B" in contenido
    assert "VIEJO" not in contenido


def test_new_intro_translated_in_all_languages():
    from test_gui_updates import INTRO_KEY
    i18n.set_language("es")
    assert i18n.t(INTRO_KEY) == INTRO_KEY
    for lang in ("eu", "en"):
        i18n.set_language(lang)
        translated = i18n.t(INTRO_KEY)
        assert translated and translated != INTRO_KEY
        assert "plantilla original" not in translated
        assert "original template" in translated or "jatorrizko txantiloia" in translated
    i18n.set_language("es")


def test_new_translation_keys_exist_in_three_languages():
    keys = [
        "MODELO", "BLOQUE", "Letra",
        "DNI / NIE: escríbelo arriba y rellena una casilla por columna y la letra.",
        "marcas incompatibles", "DNI repetido en el bloque",
        "La ruta de salida no puede ser una carpeta.",
        "Logo de la universidad:", "Elegir logo…", "Usar logo de la EHU",
        "Respuestas correctas (opcional) y puntuación",
        "Cargar respuestas correctas desde Excel/CSV…",
        "Leer respuestas correctas de una hoja…",
        "Respuestas correctas cargadas", "Sin respuestas correctas",
        "No se pueden cargar las respuestas correctas: corrige estas preguntas antes de calcular notas ({detalle}).",
        "La hoja de respuestas correctas debe contener una sola página.",
    ]
    for lang in ("es", "eu", "en"):
        i18n.set_language(lang)
        for key in keys:
            assert i18n.t(key)
    i18n.set_language("es")
    for lang in ("es", "eu", "en"):
        i18n.set_language(lang)
        assert i18n.t("Sin respuestas correctas") != "Sin respuestas correctas" if lang != "es" else True
    i18n.set_language("es")
