from correctest import correction as correction, gui
from correctest.cli import main


def test_config_pestana_unica_clave_opcional(tmp_path):
    plantilla_pdf = tmp_path / "A1.pdf"
    assert main(["generar", str(plantilla_pdf), "--modelo", "A", "--bloque", "1", "--items", "4"]) == 0
    info = [(plantilla_pdf, "A1", 4, "ABCD")]
    cfg = tmp_path / "correccion.toml"

    cfg.write_text(gui._config_toml([plantilla_pdf], info, {"A1": ""},
                                    gui.DEFAULT_SCORING), encoding="utf-8")
    loaded = correction.load_config(cfg)
    assert correction.load_exams(loaded)["A1"][1] is None

    scoring = {"acierto": 1.0, "fallo": -0.25, "blanco": 0.0, "nota_sobre": 10.0}
    cfg.write_text(gui._config_toml([plantilla_pdf], info, {"A1": "ABCA"}, scoring),
                   encoding="utf-8")
    loaded = correction.load_config(cfg)
    _, key, options = correction.load_exams(loaded)["A1"]
    assert (key, options) == ("ABCA", "ABCD")
    assert loaded["fallo"] == -0.25
