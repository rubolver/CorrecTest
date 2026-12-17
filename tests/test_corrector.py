import json
import random
from pathlib import Path

import cv2
import pytest
from openpyxl import load_workbook

from correctest import correction as correction, generator, i18n, reports as reports, reading as lectura, template as template
from correctest.cli import main
from simular import degradar, hoja_aleatoria, marcar_dni, rellenar

PDF = Path(__file__).parent.parent / "ejemplo" / "hoja.pdf"


@pytest.fixture(scope="module")
def p():
    return template.load(PDF)


def test_plantilla(p):
    assert len(p.questions) == 30
    assert all(len(f) == 2 and all(len(x) == 5 for x in f) for f in p.questions)


@pytest.mark.parametrize("semilla", range(20))
def test_lectura_con_escaneo_degradado(p, semilla):
    rng = random.Random(semilla)
    marcas, esperadas = hoja_aleatoria(30, rng)
    image = degradar(rellenar(p, marcas, rng), rng)
    if semilla % 5 == 4:
        image = cv2.rotate(image, cv2.ROTATE_180)
    _, rellenos, _, _ = lectura.read(image, p)
    assert [lectura.decide(r, "ABCD")[0] for r in rellenos] == esperadas


def test_doble_marca_y_correccion_manual(tmp_path):
    rng = random.Random(1)
    prepared = tmp_path / "A1.pdf"
    generator.generate_template(prepared, "A", 1, None, 30)
    prepared_template = template.load(prepared)
    image = degradar(rellenar(prepared_template, {(0, 0, 0): 20, (0, 0, 1): 20, (1, 0, 2): 20}, rng), rng)
    (tmp_path / "esc").mkdir()
    cv2.imwrite(str(tmp_path / "esc" / "a.png"), image)
    main(["init", str(prepared), "-o", str(tmp_path)])
    cfg = tmp_path / "examen.toml"
    cfg.write_text(cfg.read_text(encoding="utf-8").replace("?" * 30, "A" * 30), encoding="utf-8")
    args = ["grade", str(tmp_path / "esc"), "-c", str(cfg), "-o", str(tmp_path / "res")]
    assert main(args) == 2
    (tmp_path / "res" / ".correctest" / "correcciones.csv").write_text(
        "hoja;campo;valor\na.png;1;A\na.png;dni;TEST1\n", encoding="utf-8")
    assert main(args) == 0
    assert not (tmp_path / "res" / "correcciones.csv").exists()
    libro = load_workbook(tmp_path / "res" / reports.MASTER_WORKBOOK_NAME)
    fila = list(libro["Resumen"].iter_rows(min_row=5, max_row=5, values_only=True))[0]
    assert (fila[3], fila[4], fila[5], fila[2]) == (1, 1, 28, "TEST1")
    assert not (tmp_path / "res" / "notas.csv").exists()


def test_penalizacion():
    cfg = {"clave": "AAAA-", "acierto": 1.0, "fallo": -1 / 3, "blanco": 0.0, "nota_sobre": 10}
    assert correction.score(["A", "A", "B", "", "C"], cfg["clave"], cfg) == (2, 1, 1, 4.17)


def test_marca_tenue_va_a_revision(p):
    image = rellenar(p, {(4, 0, 0): 200}, random.Random(0))
    _, rellenos, _, _ = lectura.read(image, p)
    assert lectura.decide(rellenos[4], "ABCD")[0] is None


def test_hash_in_filename_is_not_mistaken_for_page():
    assert correction.split_ident("foto#1.png") == ("foto#1.png", 1)
    assert correction.split_ident("lote#final.pdf#2") == ("lote#final.pdf", 2)
    assert correction.split_ident("lote.pdf") == ("lote.pdf", 1)
    assert reports._document_stem("lote#final.pdf#2") == "lote#final"


def test_safe_control_names_do_not_collide():
    assert correction._safe_name("a b.png") != correction._safe_name("a_b.png")
    assert correction._safe_name("foto#1.png") != correction._safe_name("foto#2.png")


def test_review_page_translates_blank_and_injects_metadata(tmp_path):
    path = tmp_path / "revision.html"
    pending = [{
        "hoja": "a.png", "campo": "1", "motivo": "varias opciones",
        "opciones": "ABCD", "recorte": "", "valor_invalido": "Z",
    }]
    corrections = {("a.png", "1"): {
        "valor": "Z", "documento": "a.png", "pagina": "1",
        "examen": "A1", "huella": "abc",
    }}
    sheets = [{
        "hoja": "a.png", "documento": "a.png", "pagina": 1,
        "codigo": "A1", "huella": "abc", "incidencias": [],
    }]
    i18n.set_language("en")
    try:
        correction._review_page(path, pending, "ABCD", sheets=sheets,
                                corrections=corrections)
        page = path.read_text(encoding="utf-8")
    finally:
        i18n.set_language("es")
    assert '<option value="blanco">blank</option>' in page
    assert "Invalid saved value: Z" in page
    assert 'class="retirar"' in page
    assert '"huella": "abc"' in page
    assert "const previas = {" in page
    assert "const metadataActual = {" in page
    assert "const metaGuardada = {" in page
    assert "metadataActual[d.dataset.hoja]" in page
    assert "delete t[clave(cb)]" in page
    for marker in ("PREVIAS", "METADATA_ACTUAL", "META_GUARDADA"):
        assert marker not in page


def test_empty_manual_value_is_treated_as_removed(tmp_path):
    path = tmp_path / "correcciones.csv"
    path.write_text("hoja;campo;valor\na.png;1;   \na.png;dni; 12345678Z \n",
                    encoding="utf-8")
    assert correction.read_corrections(path) == {("a.png", "dni"): "12345678Z"}


def _graded_batch(tmp_path):
    pdf = tmp_path / "A1.pdf"
    generator.generate_template(pdf, "A", 1, None, 2)
    loaded = template.load(pdf)
    image = marcar_dni(
        loaded,
        rellenar(loaded, {(0, 0, 0): 25, (1, 0, 0): 25}, random.Random(0)),
        "12345678Z",
    )
    scans = tmp_path / "esc"
    scans.mkdir()
    assert cv2.imwrite(str(scans / "a#1.png"), image)
    cfg = tmp_path / "examen.toml"
    cfg.write_text(
        'plantillas = ["A1.pdf"]\nopciones = "ABCD"\nacierto = 1.0\nfallo = -0.3333333333\n'
        'blanco = 0.0\nnota_sobre = 10.0\n[claves]\nA1 = "AA"\n',
        encoding="utf-8",
    )
    output = tmp_path / "resultados"
    args = ["grade", str(scans), "-c", str(cfg), "-o", str(output)]
    return cfg, scans, output, args


def test_cli_reports_blocking_manual_incidences_and_rejects_malformed_file(tmp_path):
    cfg, scans, output, args = _graded_batch(tmp_path)
    assert main(args) == 0

    corrections = output / ".correctest" / "correcciones.csv"
    corrections.write_text(
        "hoja;campo;valor\na#1.png;9;A\na#1.png;1;Z\n", encoding="utf-8")
    assert main(args) == 2

    summary = json.loads((output / ".correctest" / "resumen.json").read_text(encoding="utf-8"))
    assert summary["hojas_leidas"] == 1 and summary["corregidas"] == 1
    assert summary["respuestas_por_revisar"] == 1
    assert sum(incidence.get("codigo") == "correccion_manual_invalida"
               for incidence in summary["incidencias"]) == 2

    data = json.loads((output / ".correctest" / "datos.json").read_text(encoding="utf-8"))
    sheet = data["hojas"][0]
    assert sheet["hoja"] == "a#1.png"
    assert sheet["estado"] == "ok" and sheet["respuestas"] == ["A", "A"]
    assert sum(incidence.get("codigo") == "correccion_manual_invalida"
               for incidence in sheet["incidencias"]) == 2

    page = (output / "revision.html").read_text(encoding="utf-8")
    assert "a#1.png" in page and "(9: A)" in page and "pregunta 1" in page
    assert "Valor guardado no válido: Z" in page

    master = output / reports.MASTER_WORKBOOK_NAME
    before = master.read_bytes()
    corrections.write_text("campo;valor\n1;A\n", encoding="utf-8")
    assert main(args) == 1
    assert master.read_bytes() == before


def test_manual_correction_with_changed_document_is_blocking(tmp_path):
    cfg, scans, output, args = _graded_batch(tmp_path)
    assert main(args) == 0
    (output / ".correctest" / "correcciones.csv").write_text(
        "hoja;campo;valor;documento;pagina;examen;huella\n"
        "a#1.png;1;A;a#1.png;1;A1;huella_antigua\n",
        encoding="utf-8",
    )
    assert main(args) == 2
    data = json.loads((output / ".correctest" / "datos.json").read_text(encoding="utf-8"))
    incidences = data["hojas"][0]["incidencias"]
    assert any(incidence.get("codigo") == "documento_cambiado" for incidence in incidences)
    page = (output / "revision.html").read_text(encoding="utf-8")
    assert "documento cambiado" in page


def test_output_inside_scans_is_rejected_before_touching_scans(tmp_path):
    cfg, scans, _output, _args = _graded_batch(tmp_path)
    before = sorted(path.name for path in scans.iterdir())
    inside = scans / "resultados"
    with pytest.raises(ValueError, match="dentro"):
        correction.grade(cfg, scans, inside)
    assert not inside.exists()
    assert not (scans / ".correctest").exists()
    assert sorted(path.name for path in scans.iterdir()) == before


def test_cli_init_rejects_unprepared_template(tmp_path):
    destination = tmp_path / "work"
    assert main(["init", str(PDF), "-o", str(destination)]) == 1
    assert not destination.exists()
