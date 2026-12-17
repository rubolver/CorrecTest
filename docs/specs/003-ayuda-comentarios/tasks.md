# Tasks — 003-ayuda-comentarios

- **Especificación:** [spec.md](./spec.md)
- **Plan técnico:** [plan.md](./plan.md)
- **Constitución:** [constitution.md](../../constitution.md)
- **Orden:** ejecutar en el orden indicado; cada tarea incluye sus pruebas.
- **Criterio global:** `python -m pytest -q` debe quedar en verde al cerrar cada tarea.
- **Estado de verificación:** implementado y verificado contra `correctest/`; `python -m pytest -q`: 188 passed, 1 skipped por Tk no disponible de forma intermitente en la ejecución (test_gui_help aislado: 5 passed) (2026-12-16). Ejecutables reconstruidos con versión 0.1.0 y autoprueba portable correcta.

## Fase 1 — Base y textos

- [x] **T001 — Unificar la versión del programa en una única fuente de verdad**
  - **RF:** RF-3, RNF-5
  - **Depende de:** —
  - **Hecho cuando:** el proyecto tiene una sola definición de versión; `pyproject.toml` no mantiene una cifra duplicada; la versión que muestra la aplicación y la que devuelve el núcleo para el diagnóstico coinciden; una prueba cambia o consulta la fuente única y verifica que ambos valores son el mismo.

- [x] **T002 — Añadir los textos nuevos al catálogo i18n**
  - **RF:** RF-1, RF-2, RF-3, RF-4, RF-6, RF-7, RNF-3
  - **Depende de:** —
  - **Hecho cuando:** las claves de todos los textos visibles de la pestaña —título, botones de incidencia y sugerencia, copiar diagnóstico, copiar enlace, diagnóstico y sus seis etiquetas, «No disponible», avisos, sustitutos de sanitización, compromiso y textos de novedades/estado vacío— existen en castellano, euskera e inglés; una prueba de paridad comprueba que ninguna falta ni está vacía.

- [x] **T003 — Implementar el generador del diagnóstico en el núcleo**
  - **RF:** RF-3, RF-4, RNF-4, RNF-5
  - **Depende de:** T001, T002
  - **Hecho cuando:** el núcleo puede generar el diagnóstico sin importar tkinter; el resultado tiene exactamente las seis líneas de CA-3.1 en el orden, las etiquetas traducidas al idioma activo y los valores de versión, sistema operativo, Python, idioma, orden y error; los campos vacíos muestran «No disponible»; los saltos de línea de orden y error se convierten en espacios; las pruebas de formato exacto y valores por defecto pasan.

- [x] **T004 — Implementar la sanitización de datos prohibidos y rutas del diagnóstico**
  - **RF:** RF-4
  - **Depende de:** T003
  - **Hecho cuando:** el generador no lee imágenes, resultados ni archivos de alumnado; sustituye patrones de DNI/NIE por `[dato personal oculto]`, la carpeta personal por `~`, los segmentos de usuario por `<usuario>`, los nombres de archivo por `<archivo>` y las rutas de `resultados/` y `.correctest/` por sus sustitutos; una prueba con valores ficticios que contienen DNI/NIE y rutas con usuario comprueba que ninguno aparece en el texto final.

## Fase 2 — Interfaz y comportamiento local

- [x] **T005 — Implementar la apertura de formularios con fallback a enlace copiable**
  - **RF:** RF-2, RF-5
  - **Depende de:** T002
  - **Hecho cuando:** la apertura se realiza solo tras pulsar una acción, mediante el navegador predeterminado, sin peticiones de red propias; si la apertura devuelve falso o lanza una excepción, la interfaz muestra un aviso con el enlace seleccionable y una acción para copiarlo; el enlace está disponible para copiar aunque el navegador funcione; las pruebas simulan éxito y fallo sin abrir navegadores reales.

- [x] **T006 — Añadir la pestaña «Ayuda y comentarios» y el diagnóstico visible y copiable**
  - **RF:** RF-1, RF-3, RF-5
  - **Depende de:** T002, T003, T004, T005
  - **Hecho cuando:** la aplicación muestra una tercera pestaña «Ayuda y comentarios» integrada con la barra vertical y la ventana adaptativa; contiene las acciones de incidencia y sugerencia, el diagnóstico completo en un área de solo lectura seleccionable y el botón «Copiar diagnóstico»; copiar solo ocurre al pulsar y copia exactamente el texto mostrado; abrir o cambiar de idioma no abre el navegador ni inicia conexiones; las pruebas de interfaz pasan o se omiten explícitamente si no hay Tk.

- [x] **T007 — Mostrar el aviso de protección de datos y el compromiso de respuesta**
  - **RF:** RF-6, RNF-2
  - **Depende de:** T002, T006
  - **Hecho cuando:** la pestaña muestra los textos exactos de CA-6.1 y CA-6.2 en el idioma activo; no solicita datos personales ni añade campos de correo o contacto; una prueba comprueba su presencia en los tres idiomas.

- [x] **T008 — Implementar la sección de novedades estática y localizada**
  - **RF:** RF-7, RNF-1, RNF-3
  - **Depende de:** T002, T006
  - **Hecho cuando:** la pestaña muestra la sección «Novedades» como primer bloque visible, con el contenido incluido en el programa en el idioma activo; no realiza comprobaciones de actualizaciones, descargas ni peticiones de red; si la lista está vacía muestra el texto traducido de estado vacío; las pruebas verifican el contenido localizado, el orden y la ausencia de red.

- [x] **T009 — Incorporar el texto inicial de novedades aprobado**
  - **RF:** RF-7
  - **Depende de:** T001, T008
  - **Hecho cuando:** el texto aprobado de CA-7.5 está incluido en el programa en castellano, euskera e inglés con el marcador `{version}` conservado en las traducciones; al mostrarse, `{version}` se sustituye por la versión real desde la fuente única; no se carga desde archivo externo ni desde red; las pruebas comprueban que aparecen los bloques «Novedades», «Versión {version}» y «Próximamente», que las traducciones existen en los tres idiomas y que actualizar novedades exige una nueva versión del programa.

- [x] **T010 — Configurar las URL de los formularios de incidencias y sugerencias**
  - **RF:** RF-2, RF-5
  - **Depende de:** T005, T006
  - **URLs aprobadas:**
    - Informar de un problema: <https://docs.google.com/forms/d/e/1FAIpQLSfHYKVoF9sYplj-dAGNpHDXcugCD20VJ3lp12Yfp7ZHRx_QKw/viewform>
    - Sugerir una mejora: <https://docs.google.com/forms/d/e/1FAIpQLSeBbt3iyAhOmtImXmSU9widoFybr1kcfk8OySPzl987H5vpRw/viewform>
  - **Hecho cuando:** las dos URL aprobadas se usan en las acciones correspondientes; ambas apuntan a formularios en castellano sin recogida automática de correo; una prueba verifica que cada botón solicita abrir la URL pública correcta y que el fallback muestra y copia la misma URL.

## Fase 3 — Pruebas de aceptación y cierre

- [x] **T011 — Cubrir las pruebas de aceptación del diagnóstico y del núcleo**
  - **RF:** RF-3, RF-4, RNF-4, RNF-5
  - **Depende de:** T001, T004
  - **Hecho cuando:** pasan PA-1 (sin patrones DNI/NIE ni rutas con nombre de usuario), PA-4 (generador importable y ejecutable sin tkinter), PA-5 (formato exacto y valores por defecto) y PA-6 (versión coherente con la fuente única); todas las pruebas usan datos ficticios y no abren ventanas.

- [x] **T012 — Cubrir las pruebas de aceptación de la interfaz y de i18n**
  - **RF:** RF-1, RF-2, RF-5, RF-6, RF-7, RF-8, RNF-3
  - **Depende de:** T006, T007, T008, T010
  - **Hecho cuando:** pasan PA-2 (fallback de navegador con enlace visible y copiable), PA-3 (todos los textos nuevos en castellano, euskara e inglés), PA-7 (novedades locales sin red); se comprueba que abrir la pestaña o cambiar de idioma no abre el navegador ni realiza conexiones; las pruebas de GUI se omiten explícitamente si Tk no está disponible.

- [x] **T013 — Verificar la regresión completa y cerrar la documentación**
  - **RF:** RF-1 a RF-8, RNF-1 a RNF-6
  - **Depende de:** T009, T010, T011, T012
  - **Hecho cuando:** `python -m pytest -q` pasa entero; todas las tareas de este archivo están marcadas o justificadas; cada RF y RNF tiene al menos una tarea y una prueba asociadas; se actualiza la nota de verificación y, si procede, README y la documentación de usuario.
