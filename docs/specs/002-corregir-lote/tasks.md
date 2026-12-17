# Tasks — 002-corregir-lote

- **Especificación:** [spec.md](./spec.md)
- **Plan técnico:** [plan.md](./plan.md)
- **Constitución:** [constitution.md](../../constitution.md)
- **Prerrequisito:** las tareas de [001-generar-plantilla](../001-generar-plantilla/tasks.md) y, en particular, la base común `correctest/design.py`, `correctest/drawing.py`, `correctest/i18n.py` y `correctest/template.py`.
- **Orden:** ejecutar en el orden indicado; cada tarea incluye sus pruebas.
- **Criterio global:** `python -m pytest -q` debe quedar en verde al cerrar cada tarea.
- **Estado de verificación:** tareas verificadas contra `correctest/`; `python -m pytest -q`: 171 passed, 1 skipped (Tk no disponible en ese entorno) (2026-12-16). Ejecutables reconstruidos y autoprueba portable correcta.

## Fase 1 — Base de corrección, lectura y datos

- [x] **T001 — Definir estados, incidencias y precedencia de visualización**
  - **RF:** RF-8, RF-12, RF-13, RF-14
  - **Depende de:** — (base de 001)
  - **Hecho cuando:** existen claves estables para los estados (`ok`, `pendiente`, `sin_clave`), constructores de incidencias con bloqueo/no bloqueo, helper de nota computable y función de precedencia `REPETIDO > Pendiente > Sin clave > nota`, y sus pruebas unitarias pasan.

- [x] **T002 — Completar i18n de corrección en los tres idiomas**
  - **RF:** RF-7, RF-8, RF-9, RF-14, RF-15, RF-16, RF-17
  - **Depende de:** —
  - **Hecho cuando:** todas las claves de estados, motivos, incidencias, revisión, informes, errores y mensajes de corrección existen en castellano, euskara e inglés, con prueba de paridad y sin literales visibles fuera de i18n.

- [x] **T003 — Implementar recorrido de entrada y tratamiento por hoja**
  - **RF:** RF-2, RF-3, RF-16
  - **Depende de:** — (base de 001)
  - **Hecho cuando:** una carpeta procesa solo archivos regulares directos, ignora subdirectorios, enlaces, ocultos y auxiliares, reconoce extensiones sin distinguir mayúsculas, trata cada página PDF como hoja, aísla errores por documento o página y distingue entrada vacía/sin formatos admitidos (código 1) de todas las hojas fallidas (código 2); las pruebas de todos los casos pasan.

- [x] **T004 — Implementar identificación, alineación y medición de rellenos**
  - **RF:** RF-3, RF-5
  - **Depende de:** T003
  - **Hecho cuando:** `reading.py` detecta las marcas de esquina, elige la plantilla configurada, alinea con homografía y ajuste local, rechaza marcas ausentes, código desconocido o alineación deficiente y devuelve rellenos y desplazamientos; las pruebas con hojas generadas, giradas, torcidas y degradadas pasan.

- [x] **T005 — Implementar reglas de decisión de respuestas**
  - **RF:** RF-4, RF-8
  - **Depende de:** T001, T004
  - **Hecho cuando:** `decidir` aplica fila inferior prioritaria, blanco por X sola, blanco sin marcas, pendiente por marca débil o parcial, pendiente por varias opciones y pendiente por X junto a opción, con los motivos correctos; todas las combinaciones de prueba pasan.

- [x] **T006 — Implementar lectura y validación de DNI/NIE**
  - **RF:** RF-5, RF-8
  - **Depende de:** T004
  - **Hecho cuando:** `leer_dni` lee prefijo, ocho dígitos y letra, valida DNI y NIE con su letra de control y devuelve `None` con motivo ante falta de letra, número incompleto, marcas débiles, varias marcas por columna, casillas ilegibles o letra incorrecta; las pruebas de todos los casos pasan.

- [x] **T007 — Implementar configuración y normalización de claves**
  - **RF:** RF-1, RF-6, RF-7, RF-12
  - **Depende de:** T001
  - **Hecho cuando:** la configuración carga valores por defecto (opciones ABCD, acierto 1, fallo -1/3, blanco 0, nota sobre 10, ponderación igual), rechaza valores no finitos o acierto/nota máxima no positivos, y `normalizar_clave` acepta solo respuestas válidas y `-`, ignora espacios y mayúsculas, acepta vacía/interrogantes como ausencia y rechaza longitud, caracteres o anulación total; las pruebas pasan.

- [x] **T008 — Implementar carga de claves desde archivo**
  - **RF:** RF-6, RF-11
  - **Depende de:** T007
  - **Hecho cuando:** `keys.py` reconoce los cinco formatos (columnas por examen, tabla código/pregunta/respuesta, fila por examen, única columna/fila con una plantilla y una hoja por examen), ignora códigos desconocidos con aviso, acepta duplicados idénticos, rechaza duplicados contradictorios y no modifica campos si algo falla; las pruebas pasan.

- [x] **T009 — Implementar puntuación con tope de nota**
  - **RF:** RF-6, RF-7
  - **Depende de:** T007
  - **Hecho cuando:** `puntuar` excluye preguntas `-`, cuenta aciertos, fallos y blancos con sus valores, calcula la nota con mínimo 0, máximo `nota_sobre` y redondeo a 2 decimales, y no puntúa hojas pendientes o sin clave; las pruebas de valores por defecto, anuladas, extremos y configuración inválida pasan.

- [x] **T010 — Definir formato y lectura estricta de correcciones manuales**
  - **RF:** RF-9, RF-18
  - **Depende de:** T001, T002
  - **Hecho cuando:** el formato `correcciones.csv` admite hoja/campo/valor y la asociación a documento, página, examen y huella; un archivo con cabecera incorrecta, delimitador/codificación inválidos, columnas ausentes o filas corruptas produce error de lectura con causa y no modifica resultados; las pruebas pasan.

- [x] **T011 — Aplicar correcciones manuales y generar sus incidencias**
  - **RF:** RF-5, RF-8, RF-9, RF-18
  - **Depende de:** T005, T006, T010
  - **Hecho cuando:** las correcciones válidas sustituyen respuesta o DNI tal cual (DNI recortado solo en extremos y sin validar letra), las de valor inválido no se aplican y crean incidencia con valor guardado, las de hoja ausente se conservan sin bloquear y las de documento cambiado o pregunta fuera de rango crean la incidencia correspondiente; las pruebas pasan.

- [x] **T012 — Detectar DNI repetidos por grupo de bloque**
  - **RF:** RF-8, RF-13
  - **Depende de:** T001, T006, T011
  - **Hecho cuando:** se normaliza el DNI con recorte y mayúsculas conservando espacios interiores, se agrupa por bloque usando las plantillas y «sin bloque» como grupo propio, se marcan todas las hojas afectadas con la incidencia `dni_repetido` y su documento/examen, y las pruebas de mismo bloque, bloques distintos, modelos distintos y sin bloque pasan.

- [x] **T013 — Implementar estructura interna, bloqueo y escritura atómica**
  - **RF:** RF-10, RF-16, RF-18, RF-19, RNF-3
  - **Depende de:** T001
  - **Hecho cuando:** `.correctest/` contiene los archivos técnicos y la carpeta de control, las escrituras de `datos.json`, `resumen.json`, configuración y correcciones usan temporal + sustitución atómica, un bloqueo impide accesos concurrentes y un fallo conserva los resultados anteriores; las pruebas de fallo y concurrencia simulados pasan.

- [x] **T014 — Implementar el flujo principal de corrección del lote**
  - **RF:** RF-1, RF-2, RF-3, RF-4, RF-5, RF-6, RF-7, RF-8, RF-13, RF-16, RF-18
  - **Depende de:** T003, T004, T005, T006, T007, T008, T009, T010, T011, T012, T013
  - **Hecho cuando:** `corregir` valida configuración y rutas, rechaza salida dentro de la entrada, procesa todas las hojas, aplica lectura, correcciones y estados, genera imágenes de control, detecta DNI repetidos, construye `datos.json` y `resumen.json` y devuelve un resumen coherente; las pruebas de un lote ficticio con varios casos pasan.

## Fase 2 — Informes, revisión, recálculo y CLI

- [x] **T015 — Implementar ponderación y nota final por alumno**
  - **RF:** RF-8, RF-12, RF-13
  - **Depende de:** T001, T007, T009
  - **Hecho cuando:** la nota final aplica media simple, por número total de preguntas (incluidas anuladas) y pesos personalizados; los pesos omitidos valen 1, cero excluye, se rechazan negativos/no finitos/desconocidos y suma total cero antes de mutar; solo cuentan notas definitivas y la tabla de alumnos respeta la precedencia; las pruebas pasan.

- [x] **T016 — Implementar el informe maestro**
  - **RF:** RF-8, RF-13, RF-14
  - **Depende de:** T001, T015
  - **Hecho cuando:** el Excel maestro contiene las pestañas Resumen, Alumnos, Respuestas e Incidencias con las columnas, estados, precedencia, contadores y referencias individuales requeridos, escribe DNI y textos manuales como literales escapados y elimina filas obsoletas al regenerarse; las pruebas de contenido y escape pasan.

- [x] **T017 — Implementar el análisis de ítems del informe maestro**
  - **RF:** RF-14
  - **Depende de:** T016
  - **Hecho cuando:** la pestaña Análisis de ítems solo usa hojas `ok` sin incidencias bloqueantes, muestra por examen y pregunta no anulada la dificultad con un decimal, la discriminación con dos decimales cuando sea calculable y los recuentos de opciones y blancos, y muestra un mensaje explicativo si no hay datos; las pruebas pasan.

- [x] **T018 — Implementar informes individuales por hoja**
  - **RF:** RF-8, RF-13, RF-15
  - **Depende de:** T001, T009, T013
  - **Hecho cuando:** se genera un informe por cada hoja leída, agrupados por bloque con «sin bloque» aparte, con hoja de resumen, respuestas, imagen anotada incrustada, estado e incidencias, nombres saneados y únicos sin distinguir mayúsculas y textos escapados; las pruebas de pendientes, sin clave, bloqueantes, DNI repetido y ausencia de imagen pasan.

- [x] **T019 — Implementar recálculo sin releer escaneos**
  - **RF:** RF-8, RF-10, RF-12, RF-18
  - **Depende de:** T013, T014, T015, T016, T017, T018
  - **Hecho cuando:** `recalcular` lee `datos.json`, valida claves/puntuación/ponderación sobre una copia, no accede a imágenes ni reaplica correcciones nuevas, conserva pendientes, errores, incidencias y correcciones aplicadas, recalcula estados/notas/notas finales y regenera maestro, individuales y resumen; las pruebas de éxito y de error sin mutación pasan.

- [x] **T020 — Construir la página local de revisión**
  - **RF:** RF-8, RF-9, RF-13, RF-17
  - **Depende de:** T001, T002, T011
  - **Hecho cuando:** `revision.html` muestra pendientes con recorte y motivo, permite opción válida/blanco, DNI como texto libre y retirar correcciones, resalta correcciones inválidas con su valor guardado, muestra hojas con DNI repetido y sus documentos, guarda en modo servidor y descarga en modo archivo local; las pruebas de contenido y estados pasan.

- [x] **T021 — Implementar servidor local y guardado validado de correcciones**
  - **RF:** RF-9, RNF-2, RNF-3
  - **Depende de:** T013, T020
  - **Hecho cuando:** el servidor escucha solo en `127.0.0.1`, exige token aleatorio, sirve la página, acepta POST de guardado solo con cabecera y tamaño válidos, rechaza peticiones no autorizadas o mal formadas sin escribir y guarda `correcciones.csv` atómicamente en `.correctest/`; las pruebas de 200/400/403 y persistencia pasan.

- [x] **T022 — Implementar resumen estructurado y adaptador CLI**
  - **RF:** RF-1, RF-10, RF-16, RF-18
  - **Depende de:** T014, T019
  - **Hecho cuando:** `resumen.json` incluye contadores, errores, correcciones inválidas, documento cambiado, DNI repetidos y migración; la CLI expone `grade` y `recalcular` con códigos 0 (completo), 2 (pendiente/incidencias) y 1 (configuración/entrada/formato/argumentos), resumen por salida estándar y errores por salida de errores; las pruebas de CLI pasan.

## Fase 3 — Aplicación de escritorio

- [x] **T023 — Implementar pestaña «Corregir exámenes» y validaciones de entrada**
  - **RF:** RF-11, RF-17
  - **Depende de:** T002, T007, T008, T009, T015
  - **Hecho cuando:** la pestaña permite añadir/quitar plantillas, introducir o cargar claves, marcar «Sin clave» o borrar clave guardada, ajustar puntuación y ponderación, elegir escaneos y salida y ejecutar acciones; valida plantillas, rutas y solapamiento de salida con entrada y muestra errores sin iniciar la corrección; las pruebas de GUI o lógica asociada pasan.

- [x] **T024 — Implementar ejecución asíncrona, progreso y resultados en la GUI**
  - **RF:** RF-9, RF-17
  - **Depende de:** T014, T019, T021, T023
  - **Hecho cuando:** corregir y recalcular se ejecutan sin congelar la ventana con progreso y estado, al terminar se muestra el resumen con todos los contadores, tabla de notas por alumno y acciones habilitadas según incidencias, el botón de revisión abre la página cuando hay incidencias revisables y se deshabilita si no, y se puede abrir la carpeta de resultados; las pruebas pasan.

- [x] **T025 — Gestionar claves guardadas, idioma y errores en la GUI**
  - **RF:** RF-11, RF-17, RF-18, RNF-6
  - **Depende de:** T002, T023, T024
  - **Hecho cuando:** al repetir una corrección un campo de clave vacío no marcado como «Sin clave» se rellena con la clave guardada y el texto o la marca explícita prevalecen; el cambio de idioma traduce interfaz/diálogos conservando datos; los errores de clave/puntuación/ponderación se muestran sin modificar resultados; las pruebas pasan.

## Fase 4 — Migración, cobertura e integración

- [x] **T026 — Implementar migración automática de resultados anteriores**
  - **RF:** RF-18, RF-19, RNF-3
  - **Depende de:** T010, T013, T014
  - **Hecho cuando:** al consultar, recalcular o volver a corregir una carpeta con archivos técnicos antiguos se mueven los reconocidos a `.correctest/`, se fusionan las correcciones por entrada conservando lo más reciente por hoja/campo, se conserva el archivo técnico más reciente por fecha, se actualizan referencias de control, se dejan intactos archivos ajenos y entregables y un fallo deja estado antiguo o nuevo completo con error; las pruebas pasan.

- [x] **T027 — Cubrir casos límite de corrección y lectura**
  - **RF:** RF-1 a RF-19 (especialmente RF-1, RF-2, RF-3, RF-4, RF-5, RF-6, RF-8, RF-9, RF-10, RF-12, RF-13, RF-16, RF-18, RF-19)
  - **Depende de:** T003 a T026
  - **Hecho cuando:** todos los casos límite de `spec.md` tienen prueba que pasa, incluidas extensiones mayúsculas, PDF cifrado/vacío/con página corrupta, todas las hojas fallidas, hoja sin DNI, DNI manual con caracteres peligrosos/formularios, correcciones malformadas o inválidas, documento cambiado, configuración de ponderación inválida, bloqueo concurrente y fallo de escritura.

- [x] **T028 — Integrar extremo a extremo con plantillas generadas y revisión**
  - **RF:** RF-1 a RF-19
  - **Depende de:** T023, T024, T025, T026, T027
  - **Hecho cuando:** un lote ficticio con plantillas generadas por 001 (varios modelos, bloques, opciones 2-5, sin bloque), corrección con y sin clave, DNI repetidos, revisión manual guardada, nueva corrección, recálculo y migración produce los estados, notas, informes y códigos esperados por la especificación; las pruebas de integración pasan.

- [x] **T029 — Verificar constitución y regresión completa**
  - **RF:** RF-1 a RF-19
  - **Depende de:** T028
  - **Hecho cuando:** `python -m pytest -q` pasa entero y las pruebas confirman funcionamiento sin red, ausencia de datos personales reales, resultados excluidos de control de versiones, núcleo importable sin tkinter, textos en tres idiomas sin literales fuera de i18n y ausencia de `examen_omr` en el paquete `correctest`.

- [x] **T030 — Cerrar documentación y trazabilidad**
  - **RF:** RF-1 a RF-19
  - **Depende de:** T029
  - **Hecho cuando:** todas las tareas de este archivo están marcadas, cada RF-1 a RF-19 tiene al menos una tarea y una prueba asociadas y las desviaciones respecto a `spec.md` están resueltas o registradas en la especificación.

## Fase 5 — Actualizaciones (hoja de respuestas correctas, textos, scroll y 50 ítems)

- [x] **T031 — Leer el DNI centinela y extraer respuestas correctas de una hoja rellenada**
  - **RF:** RF-20, RF-3, RF-4, RF-5
  - **Depende de:** T008, T012, T013
  - **Hecho cuando:** `reading.py` lee el DNI `00000000` sin letra y sin NIE ni marcas dudosas; `keys.py` acepta PDF de una página e imágenes PNG/JPG/JPEG/TIFF/BMP, identifica el examen por marcas, exige una opción válida por pregunta y devuelve un error con los números de pregunta ante blanco, X, doble marca, X+opción o marca débil; las pruebas pasan.

- [x] **T032 — Añadir a la GUI la lectura de respuestas correctas desde hoja**
  - **RF:** RF-20, RF-17, RNF-6
  - **Depende de:** T031
  - **Hecho cuando:** «Corregir exámenes» ofrece un botón para elegir una hoja PDF/imagen, rellena solo el campo del examen detectado si es válida y, si falla, muestra el motivo y las preguntas afectadas sin tocar campos; las pruebas de GUI (u omitidas si no hay Tk) y de lógica pasan.

- [x] **T033 — Actualizar terminología, texto inicial, i18n y lema**
  - **RF:** RF-11, RF-17, RF-20, RNF-6
  - **Depende de:** T032
  - **Hecho cuando:** el texto inicial es el aprobado y está traducido en es/eu/en; todas las etiquetas y mensajes visibles de la aplicación y de los informes usan «respuestas correctas»; los identificadores internos y formatos permanecen; la cabecera y «Acerca de» muestran el lema exacto en inglés en los tres idiomas; las pruebas de idioma pasan.

- [x] **T034 — Añadir barra lateral y ventana adaptativa y verificar compatibilidad con 50 ítems**
  - **RF:** RF-17, RF-1, RF-20
  - **Depende de:** T032, T033
  - **Hecho cuando:** las dos pestañas tienen barra vertical; la ventana se ajusta al tamaño de la pantalla; la corrección lee y puntúa plantillas de hasta 50 preguntas; las pruebas de GUI y de integración pasan o se omiten explícitamente si no hay Tk.

- [x] **T035 — Cerrar la documentación y verificar la regresión de 002**
  - **RF:** RF-1 a RF-20
  - **Depende de:** T031, T032, T033, T034
  - **Hecho cuando:** la spec, el plan, este archivo y el README están actualizados; `python -m pytest -q` pasa entero; la trazabilidad de RF-1 a RF-20 y los casos límite nuevos están cubiertos por pruebas.

## Fase 6 — Ampliación del análisis de ítems (fiabilidad y avisos)

- [x] **T036 — Añadir fiabilidad KR-20 y avisos de distractores al análisis de ítems**
  - **RF:** RF-14, RNF-6
  - **Depende de:** T017
  - **Hecho cuando:** la pestaña Análisis de ítems muestra por examen la fiabilidad KR-20 con dos decimales o «No calculable» en los casos previstos (menos de 2 ítems, menos de 2 hojas o varianza total nula) y una columna «Avisos» por pregunta con discriminación baja (< 0,20) y distractores sin elecciones; los textos están en castellano, euskera e inglés; las pruebas de valores conocidos, casos no calculables, avisos y traducciones pasan.
