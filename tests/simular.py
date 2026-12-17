"""Genera hojas rellenadas y 'mal escaneadas' con respuestas conocidas."""
import random

import cv2
import numpy as np

LETRAS = "ABCDX"


def rellenar(template, marcas, rng):
    """marcas: {(pregunta, fila, columna): intensidad de gris}"""
    image = template.image.copy()
    for (q, f, c), gris in marcas.items():
        x0, y0, x1, y1 = template.questions[q][f][c]
        j = lambda: rng.uniform(-1.5, 1.5)
        cv2.rectangle(image, (round(x0 + 1 + j()), round(y0 + 1 + j())),
                      (round(x1 - 1 + j()), round(y1 - 1 + j())), gris, -1)
    return image


def degradar(image, rng, grados=2.0, perspectiva=0.01):
    height, width = image.shape
    centro = (width / 2, height / 2)
    M = np.vstack([cv2.getRotationMatrix2D(centro, rng.uniform(-grados, grados),
                                           rng.uniform(0.94, 1.0)), [0, 0, 1]])
    origen = np.float32([[0, 0], [width, 0], [width, height], [0, height]])
    destino = np.float32([[x + rng.uniform(-perspectiva, perspectiva) * width,
                           y + rng.uniform(-perspectiva, perspectiva) * height] for x, y in origen])
    H = cv2.getPerspectiveTransform(origen, destino) @ M
    out = cv2.warpPerspective(image, H, (width, height), borderValue=235)
    out = cv2.GaussianBlur(out, (3, 3), rng.uniform(0.4, 0.9))
    ruido = np.random.default_rng(rng.randrange(10**6)).normal(0, 7, out.shape)
    out = out * rng.uniform(0.85, 1.0) + ruido
    return np.clip(out, 0, 255).astype(np.uint8)


def hoja_aleatoria(n, rng):
    """Devuelve (marcas, respuestas esperadas) cubriendo las reglas de la hoja."""
    marcas, esperadas = {}, []
    for q in range(n):
        caso = rng.choice(["simple"] * 5 + ["blanco", "cambio", "anula", "incompatible",
                                            "anula_y_elige"])
        a, b = rng.sample(range(4), 2)
        tinta = lambda: rng.randint(10, 80)
        if caso == "simple":
            marcas[q, 0, a] = tinta(); esperadas.append(LETRAS[a])
        elif caso == "blanco":
            esperadas.append("")
        elif caso == "cambio":
            marcas[q, 0, a] = tinta(); marcas[q, 1, b] = tinta(); esperadas.append(LETRAS[b])
        elif caso == "anula":
            marcas[q, 0, 4] = tinta(); esperadas.append("")
        elif caso == "incompatible":
            marcas[q, 0, a] = tinta(); marcas[q, 0, 4] = tinta(); esperadas.append(None)
        else:
            marcas[q, 0, a] = tinta(); marcas[q, 0, 4] = tinta()
            marcas[q, 1, b] = tinta(); esperadas.append(LETRAS[b])
    return marcas, esperadas


def foto_movil(image, rng, giro=0, fondo=None):
    """Foto de la hoja sobre una mesa: fondo, perspectiva, sombra, ruido y JPEG."""
    width, height = 3000, 4000
    fondo = rng.randint(40, 170) if fondo is None else fondo
    h, w = image.shape
    e = rng.uniform(0.72, 0.9) * width / w
    cx, cy = width / 2 + rng.uniform(-80, 80), height / 2 + rng.uniform(-80, 80)
    j = lambda: rng.uniform(-0.035, 0.035) * width
    destino = np.float32([[cx + sx * w * e / 2 + j(), cy + sy * h * e / 2 + j()]
                          for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), destino)
    out = cv2.warpPerspective(image, H, (width, height), flags=cv2.INTER_CUBIC, borderValue=fondo)
    gx = np.linspace(rng.uniform(0.6, 1.0), rng.uniform(0.6, 1.0), width)
    gy = np.linspace(1.0, rng.uniform(0.75, 1.0), height)
    ruido = np.random.default_rng(rng.randrange(10**6)).normal(0, 4, out.shape)
    out = np.clip(cv2.GaussianBlur(out, (5, 5), rng.uniform(0.6, 1.4)) * np.outer(gy, gx) + ruido,
                  0, 255).astype(np.uint8)
    out = cv2.imdecode(cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 75])[1], 0)
    return np.rot90(out, giro).copy()


def marcar_dni(template, image, text):
    """Rellena las casillas de un DNI (8 dígitos + letra) o NIE."""
    from correctest.design import DNI_LETTERS_ORDER

    nie, digitos, letra = template.dni
    cajas = [letra[DNI_LETTERS_ORDER.index(text[-1])]]
    numero = text[:-1]
    columnas = digitos
    if numero[0] in "XYZ":
        cajas.append(nie["XYZ".index(numero[0])])
        numero, columnas = numero[1:], digitos[1:]
    cajas += [col[int(n)] for col, n in zip(columnas, numero)]
    for x0, y0, x1, y1 in cajas:
        cv2.rectangle(image, (round(x0 + 1), round(y0 + 1)), (round(x1 - 1), round(y1 - 1)), 30, -1)
    return image
