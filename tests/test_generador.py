import random

import pytest
from PIL import Image

from correctest import design as diseno, generator as generator, reading as lectura, template as template
from simular import degradar, hoja_aleatoria, marcar_dni, rellenar


def test_generar_plantilla_configurable(tmp_path):
    destino = tmp_path / "plantilla.pdf"
    layout = generator.generate_template(
        destino, model="B", block=None, items=12,
        instructions=["Lee con atención.", "Marca una sola opción."])
    assert layout["modelo"] == "B"
    assert layout["bloque"] is None
    assert layout["items"] == 12
    assert layout["instrucciones"] == ["Lee con atención.", "Marca una sola opción."]

    p = template.load(destino)
    assert p.code == "B1"
    assert len(p.questions) == 12
    assert all(len(filas) == 2 and all(len(fila) == 5 for fila in filas) for filas in p.questions)
    assert p.dni is not None
    assert sorted(p.marks) == [0, 1, 2, 3]
    assert p.layout["bloque"] is None


@pytest.mark.parametrize("items", [1, 7, 10, 11, 15, 20, 21, 30, 31, 40, 41, 50])
def test_cantidades_de_items(tmp_path, items):
    destino = tmp_path / f"p{items}.pdf"
    generator.generate_template(destino, "C", 3, None, items)
    p = template.load(destino)
    assert p.code == "C3"
    assert len(p.questions) == items
    assert p.layout["instrucciones"] == generator.DEFAULT_INSTRUCTIONS


def test_instrucciones_vacias_usan_por_defecto(tmp_path):
    layout = generator.generate_template(tmp_path / "p.pdf", "A", 1, "   ", 5)
    assert layout["instrucciones"] == generator.DEFAULT_INSTRUCTIONS


@pytest.mark.parametrize("semilla", range(3))
def test_leer_plantilla_generada(tmp_path, semilla):
    destino = tmp_path / "A1.pdf"
    generator.generate_template(destino, "A", 1, None, 15)
    p = template.load(destino)
    rng = random.Random(semilla)
    marcas, esperadas = hoja_aleatoria(15, rng)
    image = marcar_dni(p, rellenar(p, marcas, rng), "12345678Z")
    image = degradar(image, rng)
    image, rellenos, _, _ = lectura.read(image, p)
    assert [lectura.decide(r, "ABCD")[0] for r in rellenos] == esperadas
    assert lectura.read_dni(image, p) == ("12345678Z", None)


@pytest.mark.parametrize("n_opciones,letras", [
    (2, "AB"), (3, "ABC"), (4, "ABCD"), (5, "ABCDE")])
def test_opciones_de_respuesta(tmp_path, n_opciones, letras):
    destino = tmp_path / f"op{n_opciones}.pdf"
    layout = generator.generate_template(destino, "A", 1, None, 6, options=n_opciones)
    assert layout["opciones"] == letras
    p = template.load(destino)
    assert p.layout["opciones"] == letras
    assert all(len(fila) == n_opciones + 1 for pregunta in p.questions for fila in pregunta)

    # La primera pregunta elige la última opción, la segunda marca X y las demás quedan en blanco.
    rng = random.Random(0)
    marcas = {(0, 0, n_opciones - 1): 25, (1, 0, n_opciones): 25}
    for q in range(2, 6):
        marcas[(q, 1, q % n_opciones)] = 25
    _, rellenos, _, _ = lectura.read(rellenar(p, marcas, rng), p)
    answers = [lectura.decide(r, letras)[0] for r in rellenos]
    assert answers == [letras[-1], "", *(letras[q % n_opciones] for q in range(2, 6))]


def test_opciones_como_letras(tmp_path):
    layout = generator.generate_template(tmp_path / "p.pdf", "A", 1, None, 3, options="AB")
    assert layout["opciones"] == "AB"


def test_logo_ehu_y_campos_opcionales(tmp_path):
    destino = tmp_path / "ehu.pdf"
    layout = generator.generate_template(
        destino, "A", 1, None, 10, subject="psicosociología del consumo y el marketing",
        session="examen enero")
    assert layout["asignatura"] == "PSICOSOCIOLOGÍA DEL CONSUMO Y EL MARKETING"
    assert layout["convocatoria"] == "EXAMEN ENERO"
    p = template.load(destino)
    # La zona superior izquierda del logo contiene tinta (no está en blanco).
    esc = template.SCALE
    zona = p.image[int(18 * esc):int(80 * esc), int(62 * esc):int(124 * esc)]
    assert int((zona < 128).sum()) > 200


def test_campos_opcionales_vacios(tmp_path):
    layout = generator.generate_template(tmp_path / "p.pdf", "A", 1, None, 5)
    assert layout["asignatura"] == ""
    assert layout["convocatoria"] == ""


def test_textos_demasiado_largos(tmp_path):
    with pytest.raises(ValueError):
        generator.generate_template(tmp_path / "p.pdf", "A", 1, None, 5,
                                    subject="asignatura " * 120)


@pytest.mark.parametrize("kwargs", [
    {"model": "G"},
    {"model": "A", "block": 0},
    {"model": "A", "block": 5},
    {"model": "A", "items": 0},
    {"model": "A", "items": 51},
    {"model": "A", "options": 1},
    {"model": "A", "options": 6},
    {"model": "A", "options": "AC"},
    {"model": "A", "instructions": ["x" * 500]},
])
def test_validaciones(tmp_path, kwargs):
    with pytest.raises(ValueError):
        generator.generate_template(tmp_path / "p.pdf", **{"model": "A", **kwargs})


def test_valores_por_defecto_y_limites_hasta_50(tmp_path):
    assert generator.DEFAULT_ITEMS == 30
    assert generator.MAX_ITEMS == 50
    layout = generator.generate_template(tmp_path / "defecto.pdf", "A", 1)
    assert layout["items"] == 30
    assert len(layout["preguntas"]) == 30

    layout50 = generator.generate_template(tmp_path / "p50.pdf", "A", 1, None, 50, options=5)
    assert layout50["items"] == 50
    blocks = generator.distribution(50)
    assert [len(b) for b in blocks] == [10, 10, 10, 10, 10]


@pytest.mark.parametrize("items,esperado", [
    (31, [8, 8, 8, 7]),
    (40, [10, 10, 10, 10]),
    (41, [9, 8, 8, 8, 8]),
    (50, [10, 10, 10, 10, 10]),
])
def test_distribucion_hasta_50(items, esperado):
    assert [len(b) for b in generator.distribution(items)] == esperado


@pytest.mark.parametrize("items", [31, 40, 41, 50])
@pytest.mark.parametrize("options", [2, 4, 5])
def test_geometria_compacta_sin_solapes_ni_invasion_dni(tmp_path, items, options):
    path = tmp_path / f"g{items}_{options}.pdf"
    layout = generator.generate_template(path, "A", 1, None, items, options=options)
    cajas = [c for pregunta in layout["preguntas"] for fila in pregunta for c in fila]
    assert len(cajas) == items * 2 * (options + 1)
    for x0, y0, x1, y1 in cajas:
        assert 0 <= x0 < x1 <= generator.A4_WIDTH
        assert 0 <= y0 < y1 <= generator.A4_HEIGHT
        assert y1 <= diseno.DNI_ZONE[1]
    for i, a in enumerate(cajas):
        for b in cajas[i + 1:]:
            solapa = max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])
            assert not solapa, (a, b)
    p = template.load(path)
    assert len(p.questions) == items
    assert all(len(fila) == options + 1 for q in p.questions for fila in q)


def test_leer_y_corregir_plantilla_de_50_items(tmp_path):
    path = tmp_path / "A1_50.pdf"
    generator.generate_template(path, "A", 1, None, 50, options=4)
    p = template.load(path)
    rng = random.Random(7)
    marcas, esperadas = hoja_aleatoria(50, rng)
    image = marcar_dni(p, rellenar(p, marcas, rng), "12345678Z")
    image = degradar(image, rng)
    image, rellenos, _, _ = lectura.read(image, p)
    assert [lectura.decide(r, "ABCD")[0] for r in rellenos] == esperadas
    assert lectura.read_dni(image, p) == ("12345678Z", None)


def _logo_prueba(tmp_path, name, formato):
    path = tmp_path / name
    Image.new("RGB", (120, 48), (25, 65, 145)).save(path, format=formato)
    return path


@pytest.mark.parametrize("name,formato", [("Logo.PNG", "PNG"), ("logo.JPG", "JPEG"),
                                           ("logo.jpeg", "JPEG")])
def test_logo_personalizado_se_incorpora_al_pdf(tmp_path, name, formato):
    path = tmp_path / "con_logo.pdf"
    logo = _logo_prueba(tmp_path, name, formato)
    generator.generate_template(path, "A", 1, None, 5, logo=logo)
    p = template.load(path)
    zona = p.image[int(18 * template.SCALE):int(80 * template.SCALE),
                   int(62 * template.SCALE):int(154 * template.SCALE)]
    assert int((zona < 128).sum()) > 500

    ruta_ehu = tmp_path / "ehu.pdf"
    generator.generate_template(ruta_ehu, "A", 1, None, 5)
    p_ehu = template.load(ruta_ehu)
    zona_ehu = p_ehu.image[int(18 * template.SCALE):int(80 * template.SCALE),
                           int(62 * template.SCALE):int(154 * template.SCALE)]
    assert not (zona == zona_ehu).all()


def test_invalid_embedded_layout_is_rejected():
    with pytest.raises(ValueError):
        template._validate_layout({"opciones": "XYZ", "items": 0})
    with pytest.raises(ValueError):
        template._validate_layout("not a layout")


def test_default_resources_are_inside_the_package():
    from correctest import resources
    assert resources.resource_path("logo_EHU.png").is_file()
    assert resources.resource_path("CorrecTest.ico").is_file()
    assert resources.resource_path("logo_EHU.png").parent.name == "recursos"


@pytest.mark.parametrize("caso", ["extension", "inexistente", "corrupto"])
def test_logo_invalido_no_modifica_la_plantilla(tmp_path, caso):
    path = tmp_path / "salida.pdf"
    generator.generate_template(path, "A", 1, None, 5)
    original = path.read_bytes()
    if caso == "extension":
        logo = _logo_prueba(tmp_path, "logo.bmp", "BMP")
    elif caso == "inexistente":
        logo = tmp_path / "no_existe.png"
    else:
        logo = tmp_path / "roto.png"
        logo.write_bytes(b"no es una imagen")
    with pytest.raises(ValueError):
        generator.generate_template(path, "A", 1, None, 5, logo=logo)
    assert path.read_bytes() == original
