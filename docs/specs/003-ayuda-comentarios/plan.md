# Plan técnico — 003-ayuda-comentarios

- **Especificación:** [spec.md](./spec.md) (`003-ayuda-comentarios`)
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Prerrequisito:** las especificaciones 001-generar-plantilla y 002-corregir-lote implementadas y en verde; la versión actual está duplicada en `correctest/__init__.py` y `pyproject.toml`.
- **Alcance:** implementar la pestaña «Ayuda y comentarios», el diagnóstico local sanitizado, la apertura de los formularios de Google Forms con alternativa de enlace copiable y la sección de novedades incluida en el programa.
- **Restricción de este documento:** no incluye código de producción; solo arquitectura, modelo de datos, pseudocódigo, decisiones y estrategia de pruebas.

> **Nota sobre «algoritmo de cálculo de racha»:** CorrecTest no calcula rachas. En su lugar se documentan los algoritmos propios de 003: resolución de la versión única, construcción y sanitización del diagnóstico, apertura de enlaces con fallback y composición local de novedades.

## 1. Estructura de módulos

La constitución exige el paquete `correctest`, identificadores en inglés y ausencia de dependencia de tkinter en el núcleo. La funcionalidad añade un módulo de núcleo sin interfaz y extiende el catálogo de textos y el adaptador de escritorio.

| Módulo (`correctest/` o raíz) | Responsabilidad | RF / RNF que cubre | Tareas |
|---|---|---|---|
| `correctest/__init__.py` | Fuente única de la versión pública `__version__`. El diagnóstico y la ventana «Acerca de» leen este valor; el empaquetado lo toma dinámicamente. | RF-3, RNF-5 | T001, T003 |
| `pyproject.toml` | Declara la versión como dinámica enlazada a `correctest.__version__`; no mantiene una cifra duplicada. | RNF-5 | T001 |
| `correctest/support.py` (nuevo) | Núcleo puro de la ayuda: constantes de las URL de los formularios, generación del diagnóstico de seis líneas con el idioma activo, sanitización de DNI/NIE, rutas, usuarios y nombres de archivo, y composición local de novedades con `{version}`. Sin tkinter, sin red, sin escritura en disco. | RF-2, RF-3, RF-4, RF-5, RF-7, RF-8, RNF-1, RNF-2, RNF-3, RNF-4, RNF-5 | T003, T004, T008, T009, T010 |
| `correctest/i18n.py`, `correctest/i18n_eu.py`, `correctest/i18n_en.py` | Catálogo único de castellano, euskara e inglés para la pestaña, botones, avisos, compromiso, etiquetas del diagnóstico, sustitutos de sanitización, estado vacío y novedades. `{version}` se conserva como marcador en las traducciones. | RF-3, RF-4, RF-6, RF-7, RF-8, RNF-3 | T002, T009 |
| `correctest/gui.py` | Adaptador de escritorio: tercera pestaña con `_crear_pestana` (Canvas + barra vertical), botones de formularios, apertura con `webbrowser.open` solo desde la acción, fallback visible con enlace seleccionable y copiable, diagnóstico de solo lectura con botón de copiar, portapapeles de Tk, aviso y compromiso, novedades y conservación del estado al cambiar de idioma. | RF-1, RF-2, RF-3, RF-5, RF-6, RF-7, RF-8, RNF-1, RNF-2, RNF-4, RNF-6 | T005, T006, T007, T008, T012 |
| `correctest/resources.py` y `correctest/recursos/` | Sin cambios: no se añaden recursos gráficos ni archivos de configuración para esta funcionalidad. | RNF-1 | — |
| `tests/test_support.py` (nuevo) | Pruebas unitarias del núcleo: versión única, formato exacto del diagnóstico, sanitización, ausencia de tkinter y de red, URL y novedades. | RF-2, RF-3, RF-4, RF-5, RF-7, RNF-1 a RNF-5 | T011 |
| `tests/test_gui_help.py` (nuevo) y ampliaciones en `tests/test_spec_requirements.py` / `tests/test_idiomas.py` | Pruebas de la pestaña, fallback, copia, traducción y no regresión; las de Tk se omiten de forma explícita si Tk no está disponible. | RF-1 a RF-8, RNF-3, RNF-6 | T012, T013 |

### Relación entre capas

```
gui.py (tercera pestaña, botones, portapapeles, webbrowser)
  │
  ├──▶ support.py
  │       ├──▶ __init__.py (__version__)
  │       ├──▶ i18n.py + i18n_eu.py + i18n_en.py
  │       ├──▶ platform / sys / re / pathlib (solo lectura local)
  │       └──▶ devuelve diagnóstico, URL y novedades
  │
  └──▶ webbrowser.open(url)  ── solo tras pulsar «Informar de un problema» o «Sugerir una mejora»
```

- `support.py` contiene toda la lógica de diagnóstico, sanitización y contenido de apoyo; no importa tkinter, no imprime en consola y no abre el navegador.
- `gui.py` es un adaptador fino: presenta el texto ya construido, copia exactamente lo mostrado y solicita abrir el navegador solo después de una acción explícita.
- `i18n.py` sigue siendo la única vía para textos visibles; `support.py` y `gui.py` no introducen literales visibles fuera del catálogo salvo el lema de marca fijo en inglés.
- No se modifican `cli.py`, `correction.py`, `reading.py`, `keys.py`, `reports.py`, `review.py` ni `internals.py`.

## 2. Modelo de datos JSON

### 2.1. Modelo lógico de ayuda (sin persistencia)

003 no crea ningún archivo JSON ni guarda datos en `resultados/` o `.correctest/`. El siguiente modelo documenta los datos que el núcleo entrega a la interfaz y que se usan en las pruebas; es un contrato lógico, no un archivo de salida.

| Campo | Tipo | Origen o regla | RF |
|---|---|---|---|
| `version` | texto | `correctest.__version__`, fuente única; por ejemplo `0.1.0`. | RF-3, RNF-5 |
| `forms.problem` | texto | URL pública aprobada del formulario «Informar de un problema». | RF-2 |
| `forms.suggestion` | texto | URL pública aprobada del formulario «Sugerir una mejora». | RF-2 |
| `diagnostic.version` | texto | Igual a `version`, ya sanitizado. | RF-3 |
| `diagnostic.os` | texto | Nombre y versión del sistema operativo, sin equipo ni usuario; por ejemplo `Windows 11 (10.0.26100)`. | RF-3, RF-4 |
| `diagnostic.python` | texto | `platform.python_version()` en formato `X.Y.Z`. | RF-3 |
| `diagnostic.language` | texto | Nombre del idioma activo y código, por ejemplo `Castellano (es)`. | RF-3 |
| `diagnostic.command` | texto | Orden disponible en el contexto, saneada, o `No disponible` traducido. | RF-3, RF-4 |
| `diagnostic.error` | texto | Mensaje de error disponible en el contexto, saneado, o `No disponible` traducido. | RF-3, RF-4 |
| `news.heading` | texto | `Novedades` traducido. | RF-7 |
| `news.version_line` | texto | `Versión {version}` traducido y formateado con la versión real. | RF-7, RNF-3, RNF-5 |
| `news.items` | lista de textos | Cuatro viñetas iniciales de CA-7.5 en el idioma activo. | RF-7, RNF-3 |
| `news.upcoming_title` | texto | `Próximamente` traducido. | RF-7 |
| `news.upcoming_text` | texto | Párrafo de próximas funcionalidades de CA-7.5 en el idioma activo. | RF-7, RNF-3 |

### 2.2. Ejemplo válido del modelo

Ejemplo con idioma activo castellano y campos de contexto sin orden ni error:

```json
{
  "version": "0.1.0",
  "forms": {
    "problem": "https://docs.google.com/forms/d/e/1FAIpQLSfHYKVoF9sYplj-dAGNpHDXcugCD20VJ3lp12Yfp7ZHRx_QKw/viewform",
    "suggestion": "https://docs.google.com/forms/d/e/1FAIpQLSeBbt3iyAhOmtImXmSU9widoFybr1kcfk8OySPzl987H5vpRw/viewform"
  },
  "diagnostic": {
    "version": "0.1.0",
    "os": "Windows 11 (10.0.26100)",
    "python": "3.13.18",
    "language": "Castellano (es)",
    "command": "No disponible",
    "error": "No disponible"
  },
  "news": {
    "heading": "Novedades",
    "version_line": "Versión 0.1.0",
    "items": [
      "Corrige lotes de exámenes tipo test a partir de fotos o PDF escaneados.",
      "Genera hojas de respuestas listas para imprimir, con identificación de modelo y bloque y casillas para DNI/NIE.",
      "Señala las respuestas dudosas para que las revises, en lugar de adivinarlas.",
      "Todo funciona en tu ordenador: el programa no envía por sí mismo imágenes ni datos."
    ],
    "upcoming_title": "Próximamente",
    "upcoming_text": "CorrecTest seguirá creciendo con nuevas funcionalidades. Lo que llegue primero dependerá de lo que necesites: cuéntanos qué echas en falta desde esta pestaña."
  }
}
```

### 2.3. Texto exacto del diagnóstico

El modelo anterior se formatea como seis líneas, sin cabecera ni pie adicionales:

```text
Versión de CorrecTest: 0.1.0
Sistema operativo: Windows 11 (10.0.26100)
Versión de Python: 3.13.18
Idioma: Castellano (es)
Orden ejecutada: No disponible
Mensaje de error: No disponible
```

Las etiquetas y el texto `No disponible` se traducen en euskera e inglés manteniendo el orden y el formato de los valores. En la interfaz de escritorio no hay una orden activa ni un error asociado al abrir la pestaña, por lo que ambos campos muestran el valor por defecto traducido; las funciones del núcleo aceptan valores de contexto para que la interfaz pueda pasarlos cuando existan y para poder probar la sanitización.

## 3. Algoritmos en pseudocódigo

### 3.1. Resolución de la versión única

Cubre RF-3 y RNF-5; tarea T001.

```
FUENTE ÚNICA:
    __version__ ← "0.1.0"        // correctest/__init__.py; único lugar editable al publicar
    pyproject.toml:
        project.dynamic = ["version"]
        tool.setuptools.dynamic.version = {attr = "correctest.__version__"}

FUNCIÓN current_version():
    DEVOLVER correctest.__version__
```

- `gui.py` (pantalla «Acerca de» y pestaña de ayuda) y `support.py` importan la misma constante.
- No se usa `importlib.metadata.version("correctest")` en tiempo de ejecución: el ejecutable autónomo de PyInstaller no depende de metadatos instalados y podría devolver un valor ausente o distinto del empaquetado.

### 3.2. Construcción y sanitización del diagnóstico

Cubre RF-3, RF-4 y RNF-4; tareas T003 y T004.

```
FUNCIÓN build_diagnostic(command = nulo, error = nulo):
    no_disponible ← t("No disponible")
    idioma_codigo ← i18n.idioma()
    lenguaje ← i18n.NOMBRES[idioma_codigo] + " (" + idioma_codigo + ")"
    so ← os_label(no_disponible)
    python_version ← platform.python_version()

    valores ← {
        version:  sanitize(current_version(), no_disponible),
        os:       sanitize(so, no_disponible),
        python:   sanitize(python_version, no_disponible),
        language: sanitize(lenguaje, no_disponible),
        command:  sanitize(command, no_disponible, allow_filenames=True),
        error:    sanitize(error, no_disponible, allow_filenames=True)
    }

    DEVOLVER líneas_unidas_con("\n", [
        t("Versión de CorrecTest: {version}", **valores),
        t("Sistema operativo: {os}", **valores),
        t("Versión de Python: {python}", **valores),
        t("Idioma: {language}", **valores),
        t("Orden ejecutada: {command}", **valores),
        t("Mensaje de error: {error}", **valores)
    ])
```

`os_label()` obtiene únicamente nombre y versión del sistema, nunca el nombre del equipo ni del usuario:

```
FUNCIÓN os_label(no_disponible):
    sistema ← platform.system()
    SI sistema = "Windows":
        build ← platform.version()             // por ejemplo "10.0.26100"
        release ← platform.release()
        SI build empieza por "10.0":
            número_build ← entero(parte de build tras el segundo punto)
            base ← "Windows 11" SI número_build ≥ 22000 SINO "Windows 10"
        SINO:
            base ← "Windows " + release
        DEVOLVER base + " (" + build + ")"
    SI sistema = "Darwin":
        versión ← platform.mac_ver()[0] o platform.release()
        DEVOLVER "macOS (" + versión + ")"
    SI sistema = "Linux":
        DEVOLVER "Linux (" + (platform.release() o no_disponible) + ")"
    SINO:
        DEVOLVER (sistema o no_disponible) + " (" + (platform.release() o no_disponible) + ")"
```

`allow_filenames` solo se activa en `command` y `error`. La sanitización se aplica antes de componer el texto y nunca lee imágenes, archivos de alumnado, `resultados/` ni `.correctest/`:

```
FUNCIÓN sanitize(value, no_disponible, allow_filenames = False, home = Path.home()):
    SI value es nulo:
        DEVOLVER no_disponible
    texto ← reemplazar_saltos_de_línea_por_espacios(str(value))
    texto ← recortar(texto)
    SI texto está vacío:
        DEVOLVER no_disponible

    // 1. Carpeta personal actual: ~
    SI home está definido:
        PARA variante EN [str(home), str(home).replace("\\", "/"), str(home).replace("/", "\\")]:
            texto ← reemplazar_sin_distinguir_mayúsculas_en_windows(texto, variante, "~")

    // 2. Segmento de usuario en rutas C:\Users\..., /home/... y /Users/...
    texto ← regex_replace(
        texto,
        "(?i)(?:[A-Za-z]:\\\\Users\\\\|/(?:home|Users)/)([^\\\\/\\s]+)",
        prefijo + t("<usuario>")
    )

    // 3. Rutas dentro de resultados/ o .correctest/: se oculta todo lo que sigue
    texto ← regex_replace_con_función(
        texto,
        "(?i)(resultados|\\.correctest)(?:[\\\\/][^\\s]*)*",
        SI carpeta = "resultados" ENTONCES t("<carpeta de resultados>")
        SINO t("<carpeta interna>")
    )

    // 4. Nombres de archivo en orden/error
    SI allow_filenames:
        texto ← reemplazar_tokens_de_archivo(texto, t("<archivo>"))

    // 5. DNI/NIE con o sin letra, sin distinguir mayúsculas
    texto ← regex_replace(texto, "(?i)(?<![A-Z0-9])[XYZ]\\d{7}[A-Z](?![A-Z0-9])",
                          t("[dato personal oculto]"))
    texto ← regex_replace(texto, "(?i)(?<![A-Z0-9])\\d{8}[A-Z]?(?![A-Z0-9])",
                          t("[dato personal oculto]"))

    DEVOLVER texto
```

Reglas de sanitización y orden:

- La carpeta personal se sustituye primero por `~`; las rutas de otros usuarios con forma conocida conservan el prefijo y sustituyen solo el segmento de usuario por `<usuario>`.
- Las rutas situadas dentro de `resultados/` o `.correctest/` se sustituyen por el sustituto traducido de toda la parte posterior a la carpeta; si antes había una ruta de usuario o `~`, esa parte previa ya saneada permanece.
- Los tokens con forma de nombre de archivo solo se sustituyen en `command` y `error`; en el resto de campos no se confunde un número de versión o una fecha con un nombre de archivo.
- Los patrones de DNI/NIE se aplican a todos los valores del diagnóstico, incluidos los seis campos, para cumplir CA-4.4. Un DNI/NIE sin letra también se sustituye; un NIE se procesa antes de la expresión de DNI.
- Los sustitutos `<usuario>`, `<archivo>`, `<carpeta de resultados>`, `<carpeta interna>` y `[dato personal oculto]` se obtienen con `t(...)` en el idioma activo; `No disponible` también. `~` es un marcador de ruta común a los tres idiomas.
- El resultado no se guarda en disco ni se incorpora a informes; solo se muestra en el área de solo lectura y se copia al portapapeles si la persona usuaria pulsa «Copiar diagnóstico».

### 3.3. Apertura de formularios, fallback y copia

Cubre RF-1, RF-2, RF-3 y RF-5; tareas T005, T006 y T010.

```
CONSTANTES:
    FORM_PROBLEM_URL ← URL pública aprobada de «Informar de un problema»
    FORM_SUGGESTION_URL ← URL pública aprobada de «Sugerir una mejora»

FUNCIÓN form_url(kind):
    SI kind = "problem": DEVOLVER FORM_PROBLEM_URL
    SI kind = "suggestion": DEVOLVER FORM_SUGGESTION_URL
    error("Tipo de formulario desconocido")

FUNCIÓN open_form(kind):
    url ← form_url(kind)
    // El enlace de cada formulario está siempre visible en un Entry de solo lectura,
    // seleccionable, y con su botón «Copiar enlace»; no se depende del navegador.
    intentar:
        abierto ← webbrowser.open(url, new = 2)
    capturar cualquier excepción:
        abierto ← Falso
    SI abierto:
        aviso_fallback[kind].ocultar()
    SINO:
        aviso_fallback[kind].mostrar(
            t("No se pudo abrir el navegador. Copia este enlace y ábrelo manualmente:")
        )
        entrada_enlace[kind].seleccionar_todo()
        botón_copiar_enlace[kind].habilitar()
    // No se realiza ninguna otra petición de red ni se comprueba conectividad.

FUNCIÓN copy_text_to_clipboard(texto):
    root.clipboard_clear()
    root.clipboard_append(texto)
    root.update_idletasks()

FUNCIÓN copy_diagnostic():
    copy_text_to_clipboard(diagnóstico_mostrado)   // exactamente el texto del área

FUNCIÓN copy_form_link(kind):
    copy_text_to_clipboard(form_url(kind))
```

- La apertura del navegador solo ocurre en el manejador de los botones «Informar de un problema» y «Sugerir una mejora»; abrir la aplicación, entrar en la pestaña o cambiar de idioma no llama a `webbrowser.open` ni a ningún cliente de red.
- `webbrowser.open` devuelve falso o lanza una excepción → se muestra el aviso traducido y el enlace del formulario afectado sigue visible, seleccionable y copiable.
- Cada formulario tiene su propio bloque con URL visible y botón «Copiar enlace», de modo que ambos enlaces cumplen CA-2.3 sin depender del resultado de una apertura anterior.
- La copia del diagnóstico utiliza el texto exacto ya mostrado; no se recalcula al copiar ni se modifica.
- No se usa `urllib.request`, `requests`, `socket` ni comprobaciones de conectividad en `support.py` ni en `gui.py` para esta funcionalidad.

### 3.4. Composición de novedades y estado vacío

Cubre RF-7 y RF-8; tareas T008 y T009.

```
FUNCIÓN news_model(version = current_version()):
    DEVOLVER {
        heading: t("Novedades"),
        version_line: t("Versión {version}", version = version),
        items: [
            t("Corrige lotes de exámenes tipo test a partir de fotos o PDF escaneados."),
            t("Genera hojas de respuestas listas para imprimir, con identificación de modelo y bloque y casillas para DNI/NIE."),
            t("Señala las respuestas dudosas para que las revises, en lugar de adivinarlas."),
            t("Todo funciona en tu ordenador: el programa no envía por sí mismo imágenes ni datos.")
        ],
        upcoming_title: t("Próximamente"),
        upcoming_text: t("CorrecTest seguirá creciendo con nuevas funcionalidades. Lo que llegue primero dependerá de lo que necesites: cuéntanos qué echas en falta desde esta pestaña.")
    }

FUNCIÓN render_news():
    modelo ← news_model()
    mostrado ← [
        modelo.heading,
        modelo.version_line,
        ...modelo.items,
        modelo.upcoming_title,
        modelo.upcoming_text
    ]
    SI modelo.items está vacío:
        insertar_después_de_version_line(t("No hay novedades anunciadas."))
    // El bloque «Próximamente» se muestra siempre.
```

- Las cuatro viñetas y el párrafo «Próximamente» son las traducciones exactas de CA-7.5 en el idioma activo; las traducciones conservan el marcador `{version}` y nunca sustituyen la versión por una cifra fija en el código de la interfaz.
- La sección se genera desde constantes incluidas en el programa y en el catálogo i18n; no lee archivos externos, no descarga contenido y no comprueba actualizaciones.
- El estado vacío de la lista de viñetas mantiene visible el apartado «Próximamente» (CA-7.3).

### 3.5. Integración de la pestaña y cambio de idioma

Cubre RF-1, RF-6, RF-7 y RF-8; tareas T006, T007 y T012.

```
Al montar la interfaz:
    crear pestañas existentes 1 y 2 con _crear_pestana(...)
    frame_ayuda, canvas_ayuda, scroll_ayuda ← _crear_pestana("  3. " + t("Ayuda y comentarios") + "  ")
    _construir_ayuda(frame_ayuda):
        sección «Novedades» construida con render_news()   // primer bloque visible
        bloque de acciones y enlaces para los dos formularios
             botón «Informar de un problema» → open_form("problem")
             botón «Sugerir una mejora» → open_form("suggestion")
             Entry de solo lectura con la URL + botón «Copiar enlace» por formulario
             aviso de fallback oculto inicialmente por formulario
        aviso de protección de datos (texto exacto de CA-6.1 en el idioma activo)
        compromiso de respuesta (texto exacto de CA-6.2 en el idioma activo)
        sección «Información de diagnóstico»
             área Text de solo lectura, seleccionable, con build_diagnostic()
             botón «Copiar diagnóstico» → copy_diagnostic()

Al cambiar de idioma:
    guardar estado (incluye el índice de pestaña activa)
    i18n.set_idioma(siguiente_idioma())
    destruir y reconstruir toda la interfaz con _montar_interfaz()
    restaurar estado; la pestaña de ayuda se vuelve a construir con textos,
    diagnóstico y novedades en el nuevo idioma
```

- La pestaña reutiliza `_crear_pestana` con `Canvas` + `Scrollbar` y la geometría adaptativa existente; no añade una ventana separada ni rompe la barra vertical de las otras pestañas.
- Los campos editables y resultados de las pestañas existentes se conservan mediante `_guardar_estado_interfaz` / `_restaurar_estado_interfaz`; la pestaña de ayuda no introduce estado persistente.
- El diagnóstico se regenera al reconstruir la pestaña; el área es de solo lectura y el texto se puede seleccionar manualmente.
- El lema de marca fijo en inglés no cambia y el resto de textos nuevos pasan por `t(...)`.

## 4. Decisiones técnicas justificadas y alternativa descartada

| ID | Decisión | Justificación | Alternativa descartada | RF / RNF |
|---|---|---|---|---|
| D1 | Fuente única de versión en `correctest/__init__.py`; `pyproject.toml` usa versión dinámica `attr = "correctest.__version__"` | Evita dos cifras duplicadas, funciona en código fuente, en instalación y en el ejecutable PyInstaller; el diagnóstico y «Acerca de» leen el mismo valor | Mantener la versión en dos sitios o usar solo `importlib.metadata`: duplicación o metadatos ausentes en el ejecutable autónomo | RNF-5, T001 |
| D2 | Nuevo módulo de núcleo `correctest/support.py` sin tkinter para diagnóstico, sanitización, URL y novedades | Cumple el principio 3 y RNF-4: la lógica se prueba sin ventanas; la GUI solo adapta y presenta | Construir el diagnóstico dentro de `gui.py` o de un diálogo: importa tkinter en el núcleo y dificulta las pruebas | RF-3, RF-4, RF-7, RNF-4 |
| D3 | Solo biblioteca estándar (`platform`, `sys`, `re`, `pathlib`, `webbrowser`, Tk ya usado) y ninguna dependencia nueva | Mantiene la constitución y RNF-1; no hay clientes HTTP ni telemetría | Añadir `requests` o comprobar conectividad con `urllib`: introduce red propia y dependencia innecesaria | RF-5, RNF-1 |
| D4 | Diagnóstico por lista blanca de seis campos; sanitización de DNI/NIE, rutas, usuarios y nombres de archivo; nunca leer archivos de alumnado, imágenes ni resultados | Privacidad por diseño: no hay forma de que el diagnóstico incluya contenido no previsto; cumple RF-4 y RNF-2 | Volcar el entorno completo o recortar solo por longitud: puede filtrar usuarios, rutas o datos personales | RF-4, RNF-2, PA-1 |
| D5 | Enlaces de Google Forms como constantes aprobadas; abrir con `webbrowser.open` solo tras clic y mantener enlace visible/copiable con fallback | Cumple el principio 1 y RF-2/RF-5; la pestaña sigue siendo útil sin navegador o sin conexión | Abrir el navegador automáticamente, usar una vista web embebida o consultar el estado del formulario: viola la constitución y rompe el uso sin red | RF-2, RF-5, RNF-1 |
| D6 | Todos los textos nuevos en i18n en castellano, euskara e inglés; novedades locales compuestas con `{version}` desde la fuente única | Cumple RNF-3 y principio 6; el cambio de idioma funciona sin red y las novedades no requieren archivos externos | Escribir literales en `gui.py`, cargar novedades de un JSON externo o descargarlas: rompe el catálogo único o la independencia de red | RF-7, RF-8, RNF-3, RNF-5 |
| D7 | Reutilizar `_crear_pestana` y la reconstrucción por cambio de idioma para la tercera pestaña | Conserva barra vertical, ventana adaptativa, foco y estado de las demás pestañas; menor riesgo de regresión | Crear una ventana aparte o un marco fijo sin scroll: vuelve a los problemas de portátiles y duplica gestión de idioma | RF-1, RF-8, RNF-6 |
| D8 | Copia explícita con portapapeles de Tk solo al pulsar «Copiar diagnóstico» o «Copiar enlace»; nunca automática al abrir o cambiar de idioma | Cumple RF-3 y RNF-2: la persona usuaria revisa antes de copiar y no se envía nada; no añade dependencias | Copiar automáticamente al abrir la pestaña o usar una dependencia de portapapeles: quita control al usuario y añade dependencia | RF-3, RF-5, RNF-2 |
| D9 | Las URL se guardan sin `?usp=publish-editor` y no se hace ninguna petición de comprobación en tiempo de ejecución | Son enlaces públicos de respuesta; evita parámetros de edición y mantiene la aplicación sin red propia | Guardar el enlace del editor o validar la URL con una petición HTTP: expone configuración o viola el principio 1 | RF-2, RF-5, RNF-1 |

## 5. Estrategia de tests

### 5.1. Niveles y organización

| Nivel | Archivo(s) | Qué se prueba | RF / RNF |
|---|---|---|---|
| Unitario de versión | `tests/test_support.py`, inspección de `pyproject.toml` | `__version__` es la única cifra; `pyproject.toml` declara versión dinámica con `attr = "correctest.__version__"`; el diagnóstico usa exactamente la misma versión | RNF-5, PA-6 |
| Unitario de diagnóstico | `tests/test_support.py` | Seis líneas exactas y orden; etiquetas en es/eu/en; versión, SO, Python e idioma; valores `No disponible` traducidos; saltos de línea internos convertidos en espacios; el generador no lee archivos ni necesita ventanas | RF-3, RNF-3, RNF-4, PA-4, PA-5 |
| Unitario de sanitización | `tests/test_support.py` | DNI de 8 dígitos con y sin letra, NIE con X/Y/Z; rutas con `C:\Users\...`, `/home/...`, `/Users/...`; carpeta personal por `~`; nombres de archivo en orden/error por `<archivo>`; rutas de `resultados/` y `.correctest/`; sustitutos traducidos; ningún patrón prohibido en el resultado final | RF-4, PA-1 |
| Núcleo aislado de interfaz y red | `tests/test_support.py` | Importar y ejecutar `correctest.support` con tkinter bloqueado; con `socket.socket` y `urllib.request.urlopen` bloqueados no se llama a red al generar diagnóstico, consultar URL ni componer novedades | RNF-1, RNF-4, PA-4, PA-7 |
| Núcleo de enlaces y novedades | `tests/test_support.py` | URL públicas aprobadas, sin comprobar red; `news_model()` devuelve los bloques y viñetas de CA-7.5 con `{version}` sustituido; las traducciones conservan `{version}`; lista vacía muestra estado vacío y mantiene «Próximamente» | RF-2, RF-7, PA-7 |
| i18n | `tests/test_idiomas.py`, `tests/test_spec_requirements.py` | Paridad de todas las claves nuevas en es/eu/en; avisos y compromiso exactos; etiquetas del diagnóstico; mensajes de fallback; textos de novedades; ningún literal visible nuevo fuera de i18n | RF-3, RF-4, RF-6, RF-7, RF-8, RNF-3, PA-3 |
| GUI de la pestaña | `tests/test_gui_help.py` | Tercera pestaña con barra vertical; diagnóstico de solo lectura y seleccionable; botón «Copiar diagnóstico» copia exactamente el texto mostrado; enlaces visibles y copiables; avisos y compromiso visibles; novedades visibles; abrir la aplicación, la pestaña o cambiar de idioma no llama a `webbrowser.open`; fallback con retorno falso y con excepción; cambio de idioma reconstruye textos y conserva estado de las otras pestañas; omisión explícita si no hay Tk | RF-1, RF-2, RF-3, RF-5, RF-6, RF-7, RF-8, RNF-3, RNF-6, PA-2, PA-3, PA-7 |
| Regresión | Suite existente y `tests/test_lote_carpeta.py`, `tests/test_clave_hoja.py`, `tests/test_gui_updates.py` | Generación, corrección, lote de carpetas, lectura de hoja de respuestas correctas, campo manual, barra lateral, ventana adaptativa y lema fijo siguen funcionando | RNF-6 |

### 5.2. Datos y enfoque

- **Datos ficticios:** DNI/NIE inventados como `12345678Z`, `12345678`, `X1234567L`, `Y1234567X`, `Z1234567R` y rutas de ejemplo con usuarios ficticios (`C:\Users\Ana\...`, `/home/ana/...`, `/Users/ana/...`). No se usan nombres reales, imágenes ni resultados del alumnado.
- **Aislamiento del núcleo:** `correctest.support` se importa en una prueba con un bloqueador de importación para tkinter o en un subproceso que impida su carga; las pruebas del generador no abren ventanas.
- **Simulación de navegador:** las pruebas de GUI parchean `webbrowser.open` para devolver verdadero, devolver falso y lanzar una excepción; nunca abren un navegador real ni acceden a Google Forms. El fallback se comprueba en los dos casos de error.
- **Portapapeles:** las pruebas de copia usan el portapapeles de Tk cuando hay entorno gráfico o aíslan el método de copia; verifican que solo se copia al pulsar y que el diagnóstico copiado es idéntico al mostrado.
- **Sin red:** se bloquean `socket.socket` y `urllib.request.urlopen` en las pruebas del núcleo y de la pestaña; abrir la pestaña o cambiar de idioma no debe invocar `webbrowser.open`.
- **Traducciones:** se recorren todas las claves nuevas en los tres idiomas; no se acepta texto vacío ni la sustitución de `{version}` por una cifra fija.
- **Comando de verificación:** `python -m pytest -q` debe pasar entero antes de cerrar cada tarea; las pruebas de GUI que dependan de Tk se omiten explícitamente si Tk no está disponible.

### 5.3. Matriz de trazabilidad RF → módulos, decisiones, pruebas y tareas

| RF / RNF | Módulos | Decisiones | Pruebas | Tareas |
|---|---|---|---|---|
| RF-1. Pestaña «Ayuda y comentarios» | `gui.py`, `i18n_*.py` | D2, D6, D7 | tercera pestaña, barra vertical, sin apertura automática, cambio de idioma | T006, T008, T012, T013 |
| RF-2. Informar de un problema y sugerir una mejora | `support.py`, `gui.py`, `i18n_*.py` | D5, D9 | URL aprobadas, apertura solo tras clic, enlaces copiables, fallback por falso/excepción | T005, T006, T010, T012 |
| RF-3. Texto exacto del diagnóstico | `__init__.py`, `support.py`, `i18n_*.py`, `gui.py` | D1, D2, D3, D8 | seis líneas exactas, valores, `No disponible`, copia exacta, versión única | T001, T003, T006, T011, T012 |
| RF-4. Datos prohibidos y sanitización | `support.py`, `i18n_*.py` | D2, D4 | DNI/NIE, rutas con usuario, `~`, archivos, `resultados/`, `.correctest/`, sin lectura de datos | T003, T004, T011 |
| RF-5. Comportamiento local, navegador y fallback | `support.py`, `gui.py` | D3, D5, D8, D9 | sin red ni sondeo, fallback visible/copiable, copia sin red | T005, T006, T012 |
| RF-6. Aviso de protección de datos y compromiso | `i18n_*.py`, `gui.py` | D6 | textos exactos en es/eu/en, sin campos de datos personales | T002, T007, T012 |
| RF-7. Sección de novedades | `support.py`, `i18n_*.py`, `gui.py` | D1, D6 | texto CA-7.5, `{version}`, tres idiomas, estado vacío, sin archivo ni red, cambio de idioma | T008, T009, T012 |
| RF-8. Integración, idioma y no regresión | `gui.py`, `i18n_*.py` | D6, D7 | pestaña convivendo con las existentes, cambio de idioma, suite de regresión | T006, T012, T013 |
| RNF-1. Local, sin red y sin dependencias nuevas | `support.py`, `gui.py` | D3, D5, D9 | sin imports HTTP, sin sockets, sin comprobaciones de red, sin dependencias nuevas en `pyproject.toml` | T011, T012, T013 |
| RNF-2. Privacidad y minimización | `support.py`, `gui.py` | D4, D8 | solo seis campos, sin datos reales, sin guardar diagnóstico o comentarios | T004, T006, T007, T011 |
| RNF-3. Catálogo único en tres idiomas | `i18n_*.py`, `support.py`, `gui.py` | D6 | paridad es/eu/en, avisos, etiquetas, novedades, sustitutos | T002, T009, T012 |
| RNF-4. Núcleo independiente de tkinter | `support.py` | D2 | importación con tkinter bloqueado, pruebas sin ventanas | T011, T012 |
| RNF-5. Versión consistente | `__init__.py`, `pyproject.toml`, `support.py` | D1, D6 | fuente única, diagnóstico y «Acerca de» coincidentes | T001, T011 |
| RNF-6. Compatibilidad y no regresión | `gui.py`, suite existente | D7 | pruebas de 001/002, lote de carpetas, campo manual, barra lateral, ventana adaptativa, lema | T012, T013 |

## 6. Cumplimiento de la constitución

| Principio | Cómo lo respeta este plan |
|---|---|
| 1. Stack simple, local y libre | Solo biblioteca estándar y Tk ya existente. `support.py` no importa clientes de red; `webbrowser.open` solo se invoca desde los botones de formulario; no se sondea internet ni se descargan novedades. Los enlaces de Google Forms se abren externamente solo a petición expresa. |
| 2. La spec manda | RF-1 a RF-8, RNF-1 a RNF-6, CA-7.1/7.3/7.5 y las URL aprobadas están trazados a módulos, decisiones, pruebas y tareas. No se añaden funcionalidades fuera del alcance de 003. |
| 3. La lógica no depende de la interfaz | `support.py` genera diagnóstico, sanitiza, define URL y compone novedades sin tkinter ni impresión; `gui.py` solo presenta, copia y abre enlaces. |
| 4. Sin pruebas verdes, no hay terminado | La estrategia cubre diagnóstico, sanitización, versión, i18n, fallback, copia, sin red, sin tkinter y regresión; usa datos ficticios y `python -m pytest -q` como puerta. |
| 5. Datos personales y persistencia | El diagnóstico solo contiene seis campos, no lee imágenes, resultados ni `.correctest/`; no se persiste en disco; los DNI/NIE y rutas con usuario se ocultan antes de mostrar o copiar; no se envían datos automáticamente. |
| 6. Idioma: código en inglés, mensajes y documentos en tres idiomas | `__init__.py`, `support.py` y `gui.py` usan identificadores en inglés; todo texto visible nuevo pasa por `i18n.py`, `i18n_eu.py` e `i18n_en.py`. El lema de marca fijo en inglés no se traduce y el marcador `{version}` se conserva en las tres traducciones. |

## 7. Fuera de este plan

- Implementar código de producción en este documento.
- Crear, alojar o modificar los formularios de Google Forms; sus URL ya están aprobadas y son externas al programa.
- Enviar respuestas, diagnósticos o comentarios desde la aplicación, o incluir cualquier cliente HTTP.
- Guardar diagnóstico, comentarios o novedades en `resultados/`, `.correctest/` u otro archivo.
- Añadir comprobación de actualizaciones, descarga de contenido o apertura automática de enlaces.
- Cambiar la corrección, la generación de plantillas, la lectura de respuestas correctas, los formatos externos o la línea de órdenes.
- Añadir una orden de línea de órdenes para abrir la pestaña de ayuda.
