# Tasks — 005-identidad-institucional

- **Especificación:** [spec.md](./spec.md)
- **Plan técnico:** [plan.md](./plan.md)
- **Constitución:** [constitution.md](../../constitution.md)
- **Orden:** ejecutar en el orden indicado; cada tarea incluye sus pruebas.
- **Criterio global:** `python -m pytest -q` debe quedar en verde al cerrar cada tarea.
- **Estado de verificación:** implementado y verificado; `python -m pytest -q`: 205 passed (2026-12-17). Ejecutables reconstruidos con recurso de versión (autor, copyright y versión comprobados en `dist\CorrecTest.exe` y `dist\CorrecTest_Instalador.exe`); `dist\CorrecTest.exe --autoprueba`: ok; revisión visual de la franja con copyright y de «Acerca de» con facultad y departamento; la GUI empaquetada abre correctamente y muestra el lema de la cabecera en 10 pt cursiva.

## Fase 1 — Textos y recurso

- [x] **T001 — Añadir los textos institucionales al catálogo**
  - **RF:** RF-1, RF-3, RF-4
  - **Depende de:** —
  - **Hecho cuando:** «Autoría e institución», el nombre institucional con acrónimo EHU y
    «ORCID: {orcid}» existen en castellano, euskera e inglés, con el orden institucional
    correspondiente en euskera e inglés.

- [x] **T002 — Preparar el helper de logo institucional**
  - **RF:** RF-1, RF-3, RNF-1, RNF-2
  - **Depende de:** —
  - **Hecho cuando:** la interfaz puede obtener el logo de `correctest/recursos/logo_EHU.png` como
    `PhotoImage`, con o sin tarjeta blanca redondeada, conservando proporciones y sin fallar
    si el recurso no está disponible.

## Fase 2 — Interfaz

- [x] **T003 — Limpiar la cabecera y montar la franja institucional**
  - **RF:** RF-1, RF-2
  - **Depende de:** T001, T002
  - **Hecho cuando:** la cabecera muestra título, lema fijo, idioma y «Acerca de» sin la firma
    del autor; la parte inferior muestra logo, nombre institucional con EHU, versión y
    licencia; la franja se conserva al cambiar de idioma y a 900 px de ancho.

- [x] **T004 — Añadir el bloque institucional y el enlace ORCID a «Acerca de»**
  - **RF:** RF-3, RNF-2, RNF-3, RNF-5
  - **Depende de:** T001, T002
  - **Hecho cuando:** «Acerca de» muestra el logo a la derecha, la tarjeta «Autoría e
    institución» con autor, universidad (EHU) y ORCID como enlace, conserva versión,
    descripción y licencia, y el enlace solo abre `https://orcid.org/0000-0003-4797-8746`
    cuando se pulsa.

## Fase 3 — Pruebas, documentación y verificación

- [x] **T005 — Cubrir identidad institucional, idiomas y enlace ORCID en las pruebas**
  - **RF:** RF-1 a RF-4, RNF-3, RNF-5
  - **Depende de:** T003, T004
  - **Hecho cuando:** `tests/test_gui_updates.py` y `tests/test_idiomas.py` comprueban la
    franja, la ausencia de la firma en la cabecera, la tarjeta de «Acerca de», el enlace ORCID
    y los textos en los tres idiomas; `python -m pytest -q` pasa entero.

- [x] **T006 — Actualizar README y cerrar la verificación**
  - **RF:** RF-1, RF-3, RF-4
  - **Depende de:** T005
  - **Hecho cuando:** `README.md` describe la franja institucional y el contenido de «Acerca
    de»; se revisa visualmente la ventana a 1140 y 900 px y se anota el resultado de la suite.

## Fase 4 — Ajuste tipográfico del lema de la cabecera

- [x] **T007 — Agrandar el lema de la cabecera y reflejarlo en la spec**
  - **RF:** RF-2
  - **Depende de:** T003, T005
  - **Hecho cuando:** el lema fijo de la cabecera principal se muestra en Segoe UI 10 pt
    cursiva (antes 8 pt), sin cambiar el lema de «Acerca de» ni el resto de la cabecera; el
    conjunto título-lema-botones cabe a 900 px de ancho en castellano, euskera e inglés;
    `test_header_tagline_has_larger_font_and_fits_minimum_width` lo comprueba; la spec y el
    plan lo recogen; los ejecutables de `dist\` se reconstruyen y `dist\CorrecTest.exe
    --autoprueba` sigue en ok.

## Fase 5 — Autoría ampliada, afiliación y metadatos

- [x] **T008 — Mostrar el copyright del autor en la franja inferior**
  - **RF:** RF-1, RF-4
  - **Depende de:** T003, T005
  - **Hecho cuando:** la franja muestra `© 2026 Rubén Olveira-Araujo` en los tres idiomas y
    todos sus textos caben a 900 px; `test_footer_copyright_fits_minimum_width_in_all_languages`
    lo comprueba.

- [x] **T009 — Añadir facultad y departamento a «Acerca de»**
  - **RF:** RF-3, RF-4
  - **Depende de:** T004, T005
  - **Hecho cuando:** la tarjeta «Autoría e institución» muestra la facultad y el departamento
    con traducción en castellano, euskera e inglés, y las pruebas de «Acerca de» e idiomas lo
    comprueban.

- [x] **T010 — Incorporar la afiliación a los metadatos de citación**
  - **RF:** RF-3
  - **Depende de:** —
  - **Hecho cuando:** `CITATION.cff`, `codemeta.json` y `.zenodo.json` incluyen universidad,
    facultad y departamento; no se escribe ningún DOI provisional.

- [x] **T011 — Añadir autoría y versión a las propiedades de los ejecutables**
  - **RF:** RF-1
  - **Depende de:** T008, T009
  - **Hecho cuando:** `construir_ejecutables.ps1` genera el recurso `VSVersionInfo` desde
    `correctest.__version__` y lo aplica a las dos compilaciones; `CorrecTest.iss` usa el
    nombre del autor como editor, compañía y copyright; los ejecutables de `dist\` se
    reconstruyen y sus propiedades muestran autor, copyright y versión.

- [x] **T012 — Actualizar documentación y cerrar la verificación**
  - **RF:** RF-1, RF-3, RF-4
  - **Depende de:** T008, T009, T010, T011
  - **Hecho cuando:** README, CHANGELOG y la spec 005 reflejan los cambios; la suite completa
    pasa y `dist\CorrecTest.exe --autoprueba` sigue en ok.
