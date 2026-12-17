# Tasks — 001-generar-plantilla

- **Especificación:** [spec.md](./spec.md)
- **Plan técnico:** [plan.md](./plan.md)
- **Constitución:** [constitution.md](../../constitution.md)
- **Orden:** ejecutar en el orden indicado; cada tarea incluye sus pruebas.
- **Criterio global:** `python -m pytest -q` debe quedar en verde al cerrar cada tarea.
- **Estado de verificación:** tareas verificadas contra `correctest/`; `python -m pytest -q`: 171 passed, 1 skipped (Tk no disponible en ese entorno) (2026-12-16). Ejecutables reconstruidos y autoprueba portable correcta.

## Fase 1 — Base compartida

- [x] **T001 — Migrar `design.py` al paquete `correctest`**
  - **RF:** RF-1, RF-4, RF-5, RF-6, RNF-9
  - **Depende de:** —
  - **Hecho cuando:** existen en `correctest/design.py` las constantes de modelos, bloques, opciones, rejilla, DNI/NIE, zona de DNI y codificación de marcas con identificadores en inglés, y pasan sus pruebas unitarias de rangos, códigos y geometría.

- [x] **T002 — Completar el catálogo i18n para la generación**
  - **RF:** RF-2, RF-3, RF-5, RF-7, RF-8, RNF-6
  - **Depende de:** —
  - **Hecho cuando:** las claves de todos los textos visibles de la hoja —título, instrucciones por defecto, rótulos de modelo y bloque, leyenda y rótulos de DNI/NIE, rótulo de letra y mensajes de la CLI— existen en castellano, euskara e inglés y una prueba de paridad comprueba que no falta ninguna en los tres idiomas.

- [x] **T003 — Migrar `drawing.py` a `correctest/drawing.py`**
  - **RF:** RF-2, RF-4, RF-5, RF-6, RNF-6
  - **Depende de:** T001, T002
  - **Hecho cuando:** las primitivas de marcas, casillas de DNI/NIE, texto y rectángulos usan `design.py` e i18n, sin literales visibles fijos, y las pruebas de dibujo verifican marcas, casillas y rótulos traducidos.

## Fase 2 — Núcleo de generación (`generator.py`)

- [x] **T004 — Implementar validación y normalización de la petición**
  - **RF:** RF-1, RF-2, RF-3, RF-9
  - **Depende de:** T001
  - **Hecho cuando:** una función del núcleo normaliza y valida modelo (A-F), bloque (nulo o 1-4), ítems (entero 1-50; 30 por defecto), opciones (entero 2-5 convertido a letras), asignatura y convocatoria (recorte y mayúsculas) e instrucciones, y las pruebas de valores válidos e inválidos pasan sin tocar el archivo de salida en los errores.

- [x] **T005 — Implementar ajuste de textos e instrucciones**
  - **RF:** RF-2, RF-3, RF-9
  - **Depende de:** T002, T004
  - **Hecho cuando:** `wrap_text` parte palabras normales y palabras sin espacios más largas que el ancho, las instrucciones se recortan y descartan líneas vacías, las vacías usan las por defecto del idioma activo y más de 4 líneas impresas produce error; las pruebas cubren todos los casos.

- [x] **T006 — Implementar cálculo de líneas de encabezado**
  - **RF:** RF-2, RF-3, RF-9
  - **Depende de:** T004, T005
  - **Hecho cuando:** el encabezado incluye modelo y bloque solo si existe, imprime asignatura antes que convocatoria en mayúsculas, omite campos vacíos, rechaza más de 5 líneas indicando si el exceso es de asignatura o convocatoria y las pruebas de todos esos casos pasan.

- [x] **T007 — Implementar reparto de ítems y cajas de preguntas**
  - **RF:** RF-4, RF-5
  - **Depende de:** T001, T004
  - **Hecho cuando:** el reparto equilibra las columnas con máximo 10 ítems y sobrante en las primeras, y las cajas tienen dos filas por pregunta y una caja por opción más X; las pruebas paramétricas de 1, 10, 11, 20, 21, 22, 30, 31, 40, 41 y 50 ítems y de 2 a 5 opciones pasan.

- [x] **T008 — Construir el layout completo y su contrato**
  - **RF:** RF-5, RF-6
  - **Depende de:** T001, T004, T007
  - **Hecho cuando:** `build_layout` devuelve todas las claves del modelo JSON del plan, con código/bloque correctos, `preguntas`, `dni` (3 prefijos, 8×10 dígitos y 23 letras), `zona_dni`, textos normalizados y versión; una prueba valida un layout mínimo contra el ejemplo del plan.

- [x] **T009 — Resolver y validar el logo institucional**
  - **RF:** RF-2, RF-9
  - **Depende de:** T001
  - **Hecho cuando:** el generador localiza el logo en ejecución normal y empaquetada, lo escala en la esquina superior izquierda y produce un error claro sin generar salida cuando el recurso falta o no se puede leer; las pruebas de ambos casos pasan.

- [x] **T010 — Montar el PDF: marcas, logo, encabezado e instrucciones**
  - **RF:** RF-1, RF-2, RF-3, RF-6
  - **Depende de:** T003, T004, T005, T006, T008, T009
  - **Hecho cuando:** se genera un PDF A4 vertical de una página con marcas de esquina, logo, encabezado, instrucciones con viñetas y metadatos de definición embebidos; las pruebas comprueban tamaño, página única, elementos y metadatos.

- [x] **T011 — Dibujar la rejilla de respuestas y la zona de DNI/NIE**
  - **RF:** RF-4, RF-5, RF-6
  - **Depende de:** T003, T007, T008, T010
  - **Hecho cuando:** el PDF incluye preguntas numeradas, dos filas por pregunta, letras de opciones más X en cada columna, zona de DNI/NIE con sus casillas y todos los rótulos en el idioma activo; las pruebas validan el contenido y la coherencia con el layout.

- [x] **T012 — Implementar escritura segura y reglas de salida**
  - **RF:** RF-1, RF-9, RNF-3
  - **Depende de:** T004, T008, T010, T011
  - **Hecho cuando:** se crean las carpetas necesarias, un archivo existente se sobrescribe sin confirmación cuando la petición es válida, toda validación previa y la escritura en temporal con sustitución atómica ocurren antes de tocar el destino, y un fallo de logo, permisos o escritura conserva el archivo anterior y devuelve error; las pruebas pasan.

- [x] **T013 — Aplicar reglas de extensión y ruta de salida**
  - **RF:** RF-1, RF-7, RF-9
  - **Depende de:** T004, T012
  - **Hecho cuando:** en la aplicación una extensión distinta de `.pdf` se sustituye por `.pdf` sin distinguir mayúsculas y sin extensión se añade; en la CLI se respeta la ruta exacta; las rutas vacías, solo con espacios, o que son un directorio existente se rechazan; las pruebas cubren todos los casos.

- [x] **T014 — Adaptar la lectura de plantillas generadas (`template.py`)**
  - **RF:** RF-6, RNF-9
  - **Depende de:** T008, T010, T011
  - **Hecho cuando:** `read_layout` recupera la definición embebida con su prefijo de versión y `load` devuelve modelo, bloque (incluido `null`), opciones, ítems, preguntas y zona de DNI desde un PDF generado; las pruebas de ida y vuelta pasan.

## Fase 3 — Adaptadores de interfaz

- [x] **T015 — Implementar el subcomando `generar` de la CLI**
  - **RF:** RF-1, RF-8, RF-9
  - **Depende de:** T002, T004, T010, T011, T012, T013
  - **Hecho cuando:** `generar` acepta ruta y parámetros opcionales, aplica los valores por defecto (modelo A, sin bloque, 30 ítems, 4 opciones, logo EHU, castellano), admite opción de idioma válida y `--logo`, rechaza idioma no válido, logo inválido y errores de sintaxis con código 1, termina con código 0 y resumen correcto en éxito y no abre interfaz gráfica; las pruebas de CLI pasan.

- [x] **T016 — Implementar la pestaña «Generar plantilla» de escritorio**
  - **RF:** RF-1, RF-3, RF-7, RF-9
  - **Depende de:** T002, T003, T010, T011, T012, T013
  - **Hecho cuando:** la pestaña muestra los campos y valores iniciales del plan, permite editar o examinar ruta, seleccionar valores válidos, generar, restaurar instrucciones por defecto, mostrar confirmación con ruta y resumen, habilitar «Abrir PDF generado» tras éxito y mostrar diálogo de error sin generar en fallos; las pruebas de GUI (u lógica asociada si no hay Tk) pasan.

- [x] **T017 — Gestionar el cambio de idioma en la pestaña**
  - **RF:** RF-2, RF-3, RF-7, RNF-6
  - **Depende de:** T002, T016
  - **Hecho cuando:** al cambiar de idioma se traducen al momento interfaz y diálogos, se conservan todos los campos introducidos, las instrucciones por defecto sin editar se actualizan al nuevo idioma, las editadas se conservan y las plantillas ya generadas no se modifican; las pruebas es→eu→en pasan.

- [x] **T018 — Cubrir estados de error y apertura en la GUI**
  - **RF:** RF-7, RF-9
  - **Depende de:** T016
  - **Hecho cuando:** si el PDF generado ya no existe al pulsar abrir se muestra un aviso claro, y si falla un intento de generación se conserva la referencia al último PDF válido y su acción de apertura; las pruebas de ambos casos pasan.

## Fase 4 — Integración, cobertura y cierre

- [x] **T019 — Verificar traducción completa de la plantilla en los tres idiomas**
  - **RF:** RF-2, RF-3, RF-5, RNF-6
  - **Depende de:** T002, T003, T010, T011
  - **Hecho cuando:** existen pruebas que generan la plantilla en castellano, euskara e inglés y comprueban que todos los textos visibles —incluidos rótulos fijos y leyendas— están en el idioma esperado sin literales fijos en castellano.

- [x] **T020 — Integrar con la corrección 002**
  - **RF:** RF-6, RNF-5, RNF-9
  - **Depende de:** T011, T014
  - **Hecho cuando:** las plantillas generadas con distintos modelos, bloques, ítems y opciones, incluidas «sin bloque», se cargan y se leen con la corrección; se verifica la prioridad de las opciones de la plantilla sobre la configuración global y la lectura de hojas simuladas giradas o degradadas.

- [x] **T021 — Probar equivalencia entre GUI y CLI y flujo extremo a extremo**
  - **RF:** RF-1 a RF-8, RNF-7
  - **Depende de:** T015, T016, T020
  - **Hecho cuando:** una prueba genera con los mismos parámetros explícitos e idioma desde ambas vías y obtiene plantillas equivalentes en contenido y corrección, y una prueba de extremo a extremo genera, corrige y verifica resultados con datos ficticios.

- [x] **T022 — Cerrar casos límite y robustez**
  - **RF:** RF-1, RF-2, RF-3, RF-9
  - **Depende de:** T005, T006, T012, T013, T014
  - **Hecho cuando:** todos los casos límite de `spec.md` tienen una prueba que pasa, incluidas palabras sin espacios más largas que el ancho, caracteres no representables, encabezado o instrucciones excesivas, archivo existente preservado ante fallo, directorio de salida inválido y ruta de espacios en CLI.

- [x] **T023 — Verificar cumplimiento de la constitución y regresión completa**
  - **RF:** RF-1 a RF-9
  - **Depende de:** T019, T020, T021, T022
  - **Hecho cuando:** `python -m pytest -q` pasa entero, las pruebas confirman funcionamiento sin red, ausencia de datos personales, PDF autocontenido, ausencia de literales visibles fuera de i18n y de `examen_omr` en el paquete `correctest`, y la trazabilidad de cada RF a tareas y pruebas está completa.

- [x] **T024 — Cerrar la documentación de la funcionalidad**
  - **RF:** RF-1 a RF-9
  - **Depende de:** T023
  - **Hecho cuando:** todas las tareas de este archivo están marcadas como hechas, las desviaciones respecto a `spec.md` están resueltas o registradas en la spec, y `plan.md`, `tasks.md` y la matriz de trazabilidad reflejan el estado final.

## Fase 5 — Actualizaciones (logo propio, 50 ítems, GUI y lema)

- [x] **T025 — Ampliar a 50 ítems con geometría compacta**
  - **RF:** RF-1, RF-4, RF-7, RF-8, RF-9, RNF-5
  - **Depende de:** T007, T008, T011
  - **Hecho cuando:** `DEFAULT_ITEMS = 30` y `MAX_ITEMS = 50`; la aplicación, el generador y la CLI aceptan 1-50 con 30 por defecto; la geometría conserva 1-30 y compacta 4-5 columnas sin solapes ni invasión de DNI/NIE; las pruebas de 31, 40, 41 y 50 ítems con 2-5 opciones y lectura simulada pasan.

- [x] **T026 — Implementar el logo propio en el núcleo y la CLI**
  - **RF:** RF-2, RF-7, RF-8, RF-9
  - **Depende de:** T009, T010, T015
  - **Hecho cuando:** el generador valida y dibuja logos PNG, JPG o JPEG proporcionalmente; el logo se incorpora al PDF; `--logo` funciona en la CLI; un logo ausente, corrupto, vacío o de formato no admitido da error sin modificar la salida; las pruebas pasan.

- [x] **T027 — Añadir el selector de logo y la conservación de estado en la GUI**
  - **RF:** RF-2, RF-7, RF-9, RNF-6
  - **Depende de:** T016, T026
  - **Hecho cuando:** la pestaña permite elegir un logo PNG/JPG/JPEG, muestra la selección y ofrece restaurar el logo EHU; la elección se conserva al cambiar de idioma y se pasa al generador; las pruebas de GUI (u omitidas si no hay Tk) pasan.

- [x] **T028 — Añadir barra vertical, ventana adaptativa y el nuevo lema**
  - **RF:** RF-7, RNF-6
  - **Depende de:** T016
  - **Hecho cuando:** las dos pestañas tienen barra vertical con cabecera y pestañas fijas; la ventana se adapta al tamaño de la pantalla; la cabecera y «Acerca de» muestran el lema exacto en inglés en los tres idiomas; las pruebas pasan o se omiten explícitamente si no hay Tk.

- [x] **T029 — Cerrar la documentación y verificar la regresión de 001**
  - **RF:** RF-1 a RF-9
  - **Depende de:** T025, T026, T027, T028
  - **Hecho cuando:** la spec, el plan, este archivo y el README están actualizados; `python -m pytest -q` pasa entero; la trazabilidad de RF-1 a RF-9 y las pruebas de 50 ítems, logo, scroll y lema están verdes.
