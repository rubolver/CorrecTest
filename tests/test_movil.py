import random
from pathlib import Path

import cv2
import pytest

from correctest import reading as lectura, template as template
from correctest.design import DNI_LETTERS
from correctest.prepare import prepare
from simular import foto_movil, hoja_aleatoria, marcar_dni, rellenar

PDF = Path(__file__).parent.parent / "ejemplo" / "hoja.pdf"


@pytest.fixture(scope="module")
def p(tmp_path_factory):
    destino = tmp_path_factory.mktemp("hoja") / "preparada.pdf"
    prepare(PDF, destino)
    return template.load(destino)


def dni_aleatorio(rng):
    pre = rng.choice(["", "", "", "X", "Y", "Z"])
    num = "".join(rng.choice("0123456789") for _ in range(7 if pre else 8))
    n = int((str("XYZ".index(pre)) if pre else "") + num)
    return pre + num + DNI_LETTERS[n % 23]


@pytest.mark.parametrize("semilla", range(16))
def test_foto_de_movil(p, semilla):
    rng = random.Random(semilla)
    marcas, esperadas = hoja_aleatoria(30, rng)
    dni = dni_aleatorio(rng)
    foto = foto_movil(marcar_dni(p, rellenar(p, marcas, rng), dni), rng, giro=semilla % 4)
    image, rellenos, _, _ = lectura.read(foto, p)
    assert [lectura.decide(r, "ABCD")[0] for r in rellenos] == esperadas
    assert lectura.read_dni(image, p) == (dni, None)


def test_letra_que_no_cuadra(p):
    image = marcar_dni(p, p.image.copy(), "12345678A")
    assert lectura.read_dni(image, p) == (None, "la letra no cuadra con el número")


def test_sin_dni(p):
    assert lectura.read_dni(p.image.copy(), p)[0] is None


def test_no_preparar_dos_veces(tmp_path):
    prepare(PDF, tmp_path / "a.pdf")
    with pytest.raises(ValueError):
        prepare(tmp_path / "a.pdf", tmp_path / "b.pdf")
