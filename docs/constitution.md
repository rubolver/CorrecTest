# Constitución de CorrecTest

Seis principios que no se negocian. Cada uno se puede comprobar con una acción concreta. Si una tarea obliga a romper uno, se detiene y se decide aquí primero, nunca en el código.

## 1. Stack simple, local y libre

CorrecTest funciona en el equipo de quien lo usa, sin red, sin cuentas y sin servicios externos. El programa no se conecta por sí mismo a internet: solo abre un enlace en el navegador cuando el usuario lo pide expresamente. Usa Python 3.11+ y dependencias libres y gratuitas, pocas y declaradas en `pyproject.toml`. No usa IA ni modelos para leer marcas.

*Se verifica:* el programa corrige un lote sin conexión a internet; no hay llamadas de red propias en `correctest/`; abrir un enlace en el navegador solo ocurre por una acción explícita del usuario; cada dependencia nueva tiene licencia libre anotada en la spec.

## 2. La spec manda sobre el código

Todo comportamiento está en la spec activa antes de implementarse. Si el código y la spec discrepan, el código está mal hasta que la spec se cambie de forma explícita. Una decisión que falta en la spec se pregunta, no se supone.

*Se verifica:* cada cambio de comportamiento enlaza con un punto de `docs/specs/`; `tasks.md` solo marca como hechas tareas de la spec.

## 3. La lógica no depende de la interfaz

La lectura, la corrección y los informes viven en el núcleo y no importan tkinter ni imprimen en pantalla. La CLI y la app de escritorio solo llaman al núcleo y muestran el resultado; no duplican reglas.

*Se verifica:* el núcleo se importa y se ejecuta sin tkinter instalado; cada regla de corrección existe en un único módulo; las pruebas del núcleo no abren ventanas.

## 4. Sin pruebas verdes, no hay terminado

`python -m pytest -q` pasa entero antes de dar una tarea por cerrada. Todo error corregido añade una prueba que lo reproduce. La lectura de marcas se prueba también con casos desfavorables (foto torcida, marca débil, doble marca), no solo con hojas limpias. Las pruebas usan datos ficticios.

*Se verifica:* la suite pasa; cada corrección de error trae su prueba; no hay DNI, nombres ni imágenes de alumnos reales en el repositorio.

## 5. Datos personales y persistencia: locales, abiertos y sin pérdidas

Los datos se guardan en archivos que cualquier persona puede abrir (CSV, JSON, Excel, HTML), en `resultados/` y `.correctest/`, sin base de datos oculta. Nunca se modifican los escaneos originales. Los resultados contienen datos personales: no salen del equipo ni entran en el repositorio. Las correcciones manuales se guardan aparte y sobreviven a volver a corregir. Ante una marca o un DNI dudoso, el programa no adivina: lo deja para revisión.

*Se verifica:* volver a ejecutar `grade` no borra `.correctest/correcciones.csv`; los escaneos originales conservan su contenido; `resultados/` está en `.gitignore`; una marca dudosa produce una entrada en `revision.html` y no un valor inventado.

## 6. Idioma: código en inglés, mensajes y documentos en tres idiomas

Identificadores, docstrings y comentarios van en inglés. Todo texto visible para el usuario —interfaz, diálogos, mensajes de la línea de órdenes y documentos generados, incluidas las plantillas de hojas de respuestas, sus rótulos fijos y leyendas, los informes y las páginas de revisión— pasa por `correctest/i18n.py` y existe en castellano, euskera e inglés. En la aplicación de escritorio, las plantillas y documentos se generan en el idioma activo seleccionado en el programa; la línea de órdenes permite elegir el idioma y usa castellano por defecto. Cambiar de idioma no reescribe documentos ya generados. Los nombres técnicos públicos (paquete, órdenes, archivos de formato) son `correctest` y sus derivados. Como excepción de marca, el lema «Automated Multiple-Choice Exam Correction for Higher Education» se muestra siempre en inglés en los tres idiomas de la interfaz y no se traduce.

*Se verifica:* no hay literales visibles fuera de `i18n.py`, incluidos los rótulos dibujados en plantillas y documentos, salvo el lema de marca fijo en inglés; cada clave de `i18n.py` tiene sus tres idiomas; generar una plantilla en cada idioma produce todos sus textos en ese idioma; no hay identificadores ni comentarios en español en `correctest/`; no aparece el nombre `examen_omr`.