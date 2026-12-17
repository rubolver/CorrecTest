# Plan técnico — 004-avisos-version

- **Especificación:** [spec.md](./spec.md) (`004-avisos-version`)
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Prerrequisito:** especificaciones 001, 002 y 003 implementadas y en verde.
- **Alcance:** añadir en «Ayuda y comentarios» la acción «Ver versiones publicadas en GitHub» al final de la sección «Novedades»; abre en el navegador la página de versiones publicadas solo al pulsarla; si la apertura falla, muestra aviso y dirección copiable, visible únicamente tras el fallo.
- **Restricción de este documento:** no incluye código de producción; solo arquitectura, contrato, pseudocódigo, decisiones y estrategia de pruebas.

## 1. Estructura de módulos

| Módulo (`correctest/` o `tests/`) | Responsabilidad | RF / RNF | Tareas |
|---|---|---|---|
| `correctest/support.py` | Añade la constante pública `RELEASES_URL` con la dirección de la página de versiones publicadas. Sigue sin tkinter, sin red, sin abrir el navegador y sin imprimir. | RF-1, CA-1.2, CA-1.3; RNF-1, RNF-4 | T001, T004 |
| `correctest/i18n_eu.py`, `correctest/i18n_en.py` | Añaden la traducción de la nueva clave visible «Ver versiones publicadas en GitHub». Las claves del aviso de fallo y de «Copiar enlace» ya existen y se reutilizan. | RF-1, CA-1.1; RF-3, CA-3.1; RNF-3 | T001 |
| `correctest/gui.py` | Construye la acción al final del bloque «Novedades» y su bloque de fallback (aviso, campo de solo lectura y botón de copiar) oculto hasta que se necesita; `_open_releases()` abre el enlace solo al pulsar y gestiona éxito o fallo; `_copy_releases_link()` copia la dirección. | RF-1, RF-2, RF-3; RNF-1, RNF-2, RNF-4, RNF-5 | T002, T003 |
| `tests/test_support.py` | Verifica la dirección de versiones publicadas, la clave nueva en los tres idiomas y la ausencia de tkinter y red en el núcleo. | RF-1, RF-3; RNF-1, RNF-3, RNF-4 | T004 |
| `tests/test_gui_help.py` | Verifica posición, apertura, fallback solo tras fallo, ocultación tras éxito, copia, traducción y ausencia de red propia; se omite si Tk no está disponible. | RF-1, RF-2, RF-3; RNF-1, RNF-2, RNF-5 | T005 |
| `README.md`, `docs/politica-versiones.md`, `CHANGELOG.md`, `docs/specs/004-avisos-version/` | Reflejan la acción nueva, el estado de la spec y la verificación. | CF-4 | T006 |

### Relación entre capas

```text
gui.py (bloque «Novedades» + bloque de fallback + portapapeles)
  │
  ├──▶ support.RELEASES_URL (constante del núcleo, sin tkinter ni red)
  ├──▶ i18n.t(...) (castellano base; euskera e inglés en sus catálogos)
  └──▶ webbrowser.open(RELEASES_URL, new=2)  ── solo al pulsar la acción
```

- `support.py` solo aporta el dato de la dirección; no abre enlaces, no consulta la web ni importa tkinter.
- `gui.py` es el único adaptador que llama a `webbrowser.open`, igual que en los formularios de la 003. No se modifica el comportamiento existente de esos formularios.
- No se tocan `cli.py`, `correction.py`, `reading.py`, `keys.py`, `reports.py`, `review.py`, `internals.py`, `pyproject.toml` ni `correctest/__init__.py`.

## 2. Modelo de datos

No hay persistencia: la funcionalidad no crea archivos ni guarda estado entre sesiones. El contrato lógico entre núcleo e interfaz es mínimo:

| Campo | Tipo | Valor o regla | RF |
|---|---|---|---|
| `RELEASES_URL` | texto | `https://github.com/rubolver/CorrecTest/releases` | RF-1 |
| `fallback_visible` | booleano en memoria | `False` al construir la pestaña y tras una apertura correcta; `True` tras un fallo | RF-2 |
| `feedback` | texto en memoria | Vacío o el texto traducido de fallo de apertura del navegador | RF-2 |

### 2.1. Ejemplo válido

Estado inicial de la pestaña (no se escribe en disco):

```json
{
  "releases_url": "https://github.com/rubolver/CorrecTest/releases",
  "fallback_visible": false,
  "feedback": ""
}
```

Tras un fallo de apertura:

```json
{
  "releases_url": "https://github.com/rubolver/CorrecTest/releases",
  "fallback_visible": true,
  "feedback": "No se pudo abrir el navegador. Copia este enlace y ábrelo manualmente:"
}
```

## 3. Contrato de interfaz

| Entrada / acción | Resultado esperado | Errores y comportamiento alternativo | RF |
|---|---|---|---|
| Abrir la aplicación o la pestaña «Ayuda y comentarios» | La acción «Ver versiones publicadas en GitHub» se muestra al final del bloque «Novedades», después de «Próximamente» y antes de «Informar de un problema». El bloque de fallback no está visible. | No se abre el navegador ni se hace red. | RF-1, CA-1.6; RF-2, CA-2.1, CA-2.4 |
| Pulsar «Ver versiones publicadas en GitHub» y el navegador se abre | Se llama a `webbrowser.open(RELEASES_URL, new=2)`. No se muestra aviso ni dirección. | — | RF-1, CA-1.2; RF-2, CA-2.4 |
| Pulsar la acción y `webbrowser.open` devuelve `False` o lanza una excepción | Se muestra el aviso traducido de fallo y aparece el bloque con la dirección en un campo de solo lectura y el botón «Copiar enlace». El texto del campo queda seleccionado. | No se propaga la excepción a la interfaz; no se realiza ninguna descarga ni conexión propia. | RF-2, CA-2.3; RF-1, CA-1.5 |
| Pulsar «Copiar enlace» con el bloque de fallback visible | La dirección exacta `RELEASES_URL` se copia al portapapeles. | Sin conexión ni modificación de archivos. | RF-2, CA-2.3 |
| Tras un fallo, pulsar la acción y el navegador se abre | El aviso se vacía y el bloque de fallback se oculta. | — | RF-2, CA-2.5 |
| Cambiar el idioma con la pestaña abierta | La acción y el aviso usan el idioma activo; el bloque de fallback vuelve al estado oculto. No se abre el navegador. | Se conserva el resto del estado de la aplicación. | RF-3, CA-3.1; RF-2, CA-2.1 |
| Abrir la pestaña o cambiar de idioma sin pulsar la acción | No se llama a `webbrowser.open` ni se realiza ninguna petición de red ni escritura en disco. | — | RF-2, CA-2.1; RF-1, CA-1.3, CA-1.5 |

## 4. Algoritmos en pseudocódigo

### 4.1. Construcción del bloque «Novedades» con la acción

```text
en _build_help_tab():
    construir bloque «Novedades» con versión, viñetas, «Próximamente» y su texto
    crear botón «Ver versiones publicadas en GitHub» → _open_releases
    empaquetar el botón al final del bloque «Novedades»
    crear bloque de fallback (no empaquetado inicialmente):
        aviso enlazado a feedback
        campo de solo lectura con RELEASES_URL
        botón «Copiar enlace» → _copy_releases_link
    continuar con los bloques de incidencia, sugerencia, privacidad y diagnóstico sin cambios
```

### 4.2. Apertura de versiones publicadas

```text
función _open_releases():
    intentar:
        abierto = bool(webbrowser.open(RELEASES_URL, new=2))
    capturar cualquier excepción:
        abierto = False

    si abierto:
        feedback = ""
        ocultar bloque de fallback si estaba visible
    si no:
        feedback = t("No se pudo abrir el navegador. Copia este enlace y ábrelo manualmente:")
        mostrar bloque de fallback si no estaba visible
        seleccionar todo el contenido del campo de la dirección (ignorar error de Tk)
    devolver abierto

función _copy_releases_link():
    copiar RELEASES_URL al portapapeles mediante el portapapeles de Tk ya existente
```

## 5. Decisiones técnicas justificadas y alternativa descartada

| Decisión | Alternativa descartada | Motivo |
|---|---|---|
| La dirección de versiones publicadas vive en `support.RELEASES_URL` | Escribirla directamente en `gui.py` | El núcleo es la fuente del dato, se importa sin tkinter y las pruebas pueden comprobarla sin abrir ventanas (RNF-4). |
| Insertar la acción dentro del bloque `LabelFrame` de «Novedades», después de «Próximamente» | Crear un bloque nuevo entre «Novedades» y los formularios | Mantiene «Novedades» como primer bloque y cumple la posición acordada (CA-1.6) sin alterar el orden de los bloques existentes. |
| Bloque de fallback oculto con `pack()` / `pack_forget()` y estado en atributos de la instancia | Mostrar siempre el enlace como en los formularios | CA-2.4 y PA-2 exigen que la dirección no se muestre hasta que falle la apertura. |
| Reutilizar las claves existentes de fallo del navegador y «Copiar enlace» | Crear claves nuevas con el mismo texto | Evita duplicar textos y traducciones; las claves existentes ya están en los tres idiomas. |
| Campo `ttk.Entry` de solo lectura y botón de copiar, igual que en los formularios | Etiqueta con texto seleccionable o enlace web | Ofrece el mismo patrón de uso y de pruebas ya conocido; el texto se puede seleccionar y copiar. |
| Usar `webbrowser.open(url, new=2)` llamando al módulo importado en `gui.py` | Abrir el navegador desde el núcleo o usar otro mecanismo | Mantiene el patrón existente de la pestaña, no añade dependencias y permite simular éxito y fallo en las pruebas. |
| No guardar estado del fallback | Persistir en un archivo si hubo fallo | No hay requisito de persistencia y la pestaña se reconstruye al cambiar de idioma; evita datos y archivos innecesarios. |

No hay entradas no deterministas: el navegador se inyecta de facto mediante `gui.webbrowser.open`, que las pruebas sustituyen por dobles que devuelven `True`, `False` o lanzan una excepción.

## 6. Estrategia de tests

### 6.1. Niveles y organización

- **Unitarias (`tests/test_support.py`):** dirección exacta de versiones publicadas, HTTPS, sin parámetros de rastreo; presencia de la nueva clave en castellano, euskera e inglés; importación del núcleo sin tkinter ni red.
- **Integración de interfaz (`tests/test_gui_help.py`):** la pestaña se construye con la acción dentro de «Novedades» y el fallback oculto; abrir la pestaña o cambiar el idioma no llama al navegador ni a la red; pulsar la acción abre la URL exacta; fallo por retorno falso o por excepción muestra aviso, campo con dirección y copia; un éxito posterior oculta el fallback; cambiar de idioma traduce la acción.
- **Aceptación:** cada fila de PA-1 a PA-6 de la especificación tiene al menos una prueba asociada.
- **Interfaz / extremo a extremo:** las pruebas de Tk se omiten explícitamente si Tk no está disponible; el navegador siempre se sustituye por un doble; la comprobación final incluye la autoprueba del ejecutable empaquetado.

### 6.2. Datos y enfoque

No se usan datos personales. Las pruebas no abren ventanas ni navegadores reales, no usan red y no escriben archivos. La dirección esperada se define una vez en `support.RELEASES_URL` y se contrasta con el literal del contrato de la spec en la prueba unitaria.

### 6.3. Matriz de trazabilidad RF → módulos, decisiones y pruebas

| RF | Módulos | Decisiones | Pruebas |
|---|---|---|---|
| RF-1 (acción y URL) | `support.py`, `i18n_*.py`, `gui.py` | D1, D2, D4 | `test_support.py::test_releases_url_is_the_public_versions_page`, `test_all_new_keys_exist_in_three_languages`; `test_gui_help.py::test_releases_action_is_placed_at_the_end_of_news` |
| RF-2 (solo al pulsar, fallback y ocultación) | `gui.py` | D3, D5, D6, D7 | `test_gui_help.py::test_releases_action_opens_exact_url_and_hides_fallback`, `test_releases_fallback_appears_only_after_failure_and_can_be_copied`, `test_releases_help_tab_does_not_use_network` |
| RF-3 (idioma e integración) | `i18n_*.py`, `gui.py` | D2, D4 | `test_gui_help.py::test_help_tab_changes_language_without_opening_browser`, `test_releases_action_translated_in_eu_and_en`; `test_support.py::test_all_new_keys_exist_in_three_languages` |
| RNF-1 (sin dependencias ni red) | `support.py`, `gui.py` | D1, D6 | `test_support.py::test_support_imports_without_tkinter_or_network`; `test_gui_help.py::test_releases_help_tab_does_not_use_network` |
| RNF-2 (privacidad) | `gui.py` | D7 | Pruebas de interfaz: no se envía ni guarda nada; solo portapapeles local al copiar |
| RNF-3 (i18n) | `i18n_*.py` | D4 | `test_all_new_keys_exist_in_three_languages`, `test_releases_action_translated_in_eu_and_en` |
| RNF-4 (núcleo sin tkinter) | `support.py` | D1 | `test_support_imports_without_tkinter_or_network` |
| RNF-5 (no regresión) | `gui.py` | D2, D5 | Suite completa y pruebas existentes de `test_gui_help.py`, `test_idiomas.py`, `test_spec_requirements.py`, `test_interfaz.py` |

## 7. Cumplimiento de la constitución

| Principio | Cómo se cumple | Cómo se verifica |
|---|---|---|
| 1. Stack simple, local y libre | Solo biblioteca estándar y el módulo `webbrowser` ya usado; ninguna llamada de red propia; el navegador solo se abre con una pulsación expresa. | Pruebas sin red y con navegador simulado; la constante del núcleo no consulta internet. |
| 2. La spec manda sobre el código | Dice exactamente qué acción, textos, posición y comportamiento de fallback se implementan; el estado de la spec y `tasks.md` se sincronizan al cerrar. | Revisión de spec 004, plan y tareas; trazabilidad de la matriz. |
| 3. La lógica no depende de la interfaz | La dirección vive en `support.py`, que no importa tkinter ni abre el navegador. | `test_support_imports_without_tkinter_or_network`. |
| 4. Sin pruebas verdes, no hay terminado | Se añaden pruebas de núcleo e interfaz para los comportamientos nuevos y se ejecuta la suite completa. | `python -m pytest -q` en verde. |
| 5. Datos personales y persistencia locales y sin pérdidas | No se leen ni escriben datos, no se envía nada a GitHub ni se guarda estado; solo se copia una URL local. | Pruebas de interfaz; ninguna escritura en disco. |
| 6. Idioma en tres lenguas | La nueva clave visible existe en castellano, euskera e inglés; el aviso y la acción de copiar se reutilizan traducidos. | Pruebas de paridad y de cambio de idioma. |

## 8. Fuera de este plan

- Comprobar actualizaciones, consultar la API de GitHub, comparar versiones o descargar notas.
- Descargar o instalar ejecutables desde la aplicación.
- Notificaciones del sistema, comprobaciones periódicas o al arrancar.
- Listas de correo o formularios de suscripción en la aplicación.
- Cambios en la línea de órdenes, en los formatos externos o en la pestaña fuera de la acción nueva.
- Publicar la Release o hacer público el repositorio: es una acción manual de la persona responsable.
