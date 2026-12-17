# Especificación 002 — Corregir un lote de exámenes

- **Estado:** implementada
- **Funcionalidad:** `002-corregir-lote`
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Naturaleza:** describe el QUÉ y el POR QUÉ. Las decisiones técnicas, la arquitectura y los nombres de archivos se recogen en el plan.

## Contexto y objetivo

CorrecTest corrige exámenes tipo test en papel a partir de escaneos o fotografías y produce las notas, los informes y una lista de las dudas que debe resolver una persona. Funciona íntegramente en el equipo de quien lo usa, sin red, sin cuentas, sin servicios externos y sin inteligencia artificial.

La corrección manual de un lote es lenta y propensa a errores: localizar el modelo de cada hoja, leer las marcas, comprobar los DNI, aplicar penalizaciones, combinar notas de varios exámenes y transcribir resultados. El objetivo de esta funcionalidad es automatizar ese proceso completo sin renunciar a la fiabilidad: el programa nunca inventa una respuesta ni un DNI dudoso, y todo lo que no puede leer con seguridad queda señalado para revisión humana.

La funcionalidad parte de plantillas ya preparadas y de escaneos existentes. La creación de plantillas nuevas, la preparación de documentos PDF y la inicialización de una carpeta de examen son funcionalidades distintas y quedan fuera de esta especificación.

En la interfaz visible para las personas, la clave de respuestas se denomina «respuestas correctas». Los identificadores internos, las claves de configuración de `examen.toml`/`correccion.toml`, los estados guardados y los nombres de opciones de la línea de órdenes conservan sus nombres técnicos (`clave`, `claves`, `clave_texto`, `sin_clave`, `falta_clave`) para mantener la compatibilidad.

## Usuarios

| Usuario | Necesidad principal | Vía de uso |
|---|---|---|
| Personal docente responsable del examen | Corregir lotes grandes, decidir las respuestas correctas, la puntuación y la ponderación, y obtener notas fiables. | Aplicación de escritorio; puede usar también la línea de órdenes. |
| Persona revisora o de apoyo | Resolver respuestas dudosas, DNI incompletos o repetidos sin tocar los escaneos originales. | Página local de revisión abierta desde la aplicación o en el navegador. |
| Usuario técnico o automatización | Integrar la corrección en un flujo repetible y conocer el estado del lote mediante códigos de salida y un resumen estructurado. | Línea de órdenes. |
| Alumnado | Recibir un informe individual legible con sus respuestas y su nota. | Destinatario de los informes; no interactúa con la funcionalidad. |

## Historias de usuario

- **HU-1:** Como docente, quiero corregir de una vez un lote que contiene varios modelos, bloques o exámenes para obtener todas las notas sin hacerlo examen por examen.
- **HU-2:** Como docente, quiero poder leer primero sin clave de respuestas y añadirla después para recalcular las notas sin volver a leer los escaneos.
- **HU-3:** Como docente, quiero cargar las respuestas correctas desde una hoja de cálculo, un archivo de texto o una hoja de respuestas rellenada para no teclearlas una por una.
- **HU-4:** Como docente, quiero que cualquier respuesta o DNI dudoso quede pendiente y no se invente, para revisarlo yo mismo antes de dar notas definitivas.
- **HU-5:** Como persona revisora, quiero ver un recorte de la zona dudosa y guardar mi decisión una sola vez para que se aplique al volver a corregir y sobreviva a correcciones posteriores.
- **HU-6:** Como docente, quiero combinar las notas de varios exámenes con el criterio que elija (media simple, por número de preguntas o pesos personalizados) para obtener una nota final coherente.
- **HU-7:** Como docente, quiero un informe maestro con el resumen, las notas por alumno, las respuestas leídas, el análisis de cada pregunta y las incidencias, además de un informe individual por alumno.
- **HU-8:** Como docente, quiero que un DNI repetido dentro de un mismo bloque se marque como incidencia y se identifique el documento afectado, sin dejar de obtener el resto de resultados, para corregirlo en revisión o retirar la página o documento duplicado.
- **HU-9:** Como usuario técnico, quiero que la línea de órdenes comunique de forma inequívoca si el lote está completo, si requiere revisión o si hay un error de configuración, y quiero un resumen legible por programas.
- **HU-10:** Como docente, quiero que la aplicación esté disponible en castellano, euskara e inglés y que todo el proceso sea local y respete los datos personales.
- **HU-11:** Como docente, quiero leer las respuestas correctas escaneando una hoja de respuestas rellenada con el DNI 00000000 y sin letra, para cargarlas sin teclearlas ni preparar un Excel.

## Requisitos funcionales

La notación de los criterios sigue EARS en español: **[Ubicuo]** para requisitos permanentes, **[Evento]** para respuesta a un suceso, **[Estado]** mientras se mantiene una condición, **[Condicional]** para casos opcionales o condicionales y **[No deseado]** para errores o situaciones indeseadas.

### RF-1. Alcance y configuración de la corrección

El sistema debe corregir un lote completo a partir de plantillas preparadas y escaneos, aplicando la configuración de claves, puntuación y ponderación.

- **CA-1.1 [Ubicuo]** El sistema debe aceptar una o más plantillas preparadas, una carpeta o un archivo de escaneos, una carpeta de salida, claves de respuestas opcionales, valores de puntuación y un modo de ponderación.
- **CA-1.2 [Ubicuo]** El sistema debe admitir plantillas con modelo de la A a la F, bloque del 1 al 4 o sin bloque, entre 1 y 50 preguntas y entre 2 y 5 opciones de respuesta, además de la columna X para anular.
- **CA-1.3 [Condicional]** Toda plantilla cargada, aunque sea la única, debe estar preparada y no puede existir más de una plantilla con el mismo código de examen; si no se cumple, el sistema debe informar de un error de configuración y no iniciar la corrección.
- **CA-1.4 [Ubicuo]** El sistema debe usar las opciones de respuesta declaradas en cada plantilla; si una plantilla no las declara, se usan las opciones de la configuración global, que por defecto son A, B, C y D.
- **CA-1.5 [No deseado]** Si falta una entrada obligatoria, una ruta no existe, una plantilla no es válida o algún valor de configuración es inválido, entonces el sistema debe mostrar un error comprensible y no generar ni modificar resultados.
- **CA-1.6 [Ubicuo]** El sistema debe tratar las plantillas y los escaneos originales como solo lectura y nunca debe modificarlos.
- **CA-1.7 [No deseado]** Si la entrada es una carpeta y la carpeta de salida es la misma o está contenida en ella, entonces el sistema debe rechazar la operación con un error de configuración en cualquier vía de uso y no iniciar la corrección.

### RF-2. Entrada de escaneos y tratamiento por hoja

El sistema debe recorrer la entrada y convertir cada documento admitido en hojas individuales, aislando los errores de un documento para no perder el resto del lote.

- **CA-2.1 [Evento]** Cuando la entrada es una carpeta, el sistema debe procesar solo los archivos regulares situados directamente en ella, sin recorrer subdirectorios; debe ignorar subdirectorios, enlaces simbólicos, archivos ocultos por atributo del sistema o por nombre iniciado con punto y archivos auxiliares del sistema operativo.
- **CA-2.2 [Evento]** Cuando un archivo es un PDF de varias páginas, el sistema debe tratar cada página como una hoja independiente identificada por el archivo y el número de página; cuando es una imagen JPG, JPEG, PNG, TIFF o BMP, debe tratar el archivo como una hoja. Las extensiones deben reconocerse sin distinguir mayúsculas de minúsculas.
- **CA-2.3 [Condicional]** Si un archivo visible tiene un formato no admitido, está dañado o no se puede leer, entonces el sistema debe registrar un error para ese documento, continuar con los demás y devolver los resultados del resto.
- **CA-2.4 [No deseado]** Si la ruta de entrada no existe, no hay ningún archivo visible o no hay ningún archivo de formato admitido, entonces el sistema debe informar de un error de entrada con código 1 y no generar resultados.
- **CA-2.5 [Evento]** Cuando un mismo lote mezcla PDF e imágenes, el sistema debe aceptarlos conjuntamente.
- **CA-2.6 [Condicional]** Si un PDF está cifrado, no tiene páginas o no se puede abrir, entonces el sistema debe registrar un error para el documento completo; si una página concreta está corrupta o no se puede leer, debe registrar el error solo para esa página y continuar con las demás páginas y archivos. Las páginas de tamaños u orientaciones distintos deben tratarse individualmente.
- **CA-2.7 [Evento]** Cuando existen archivos admitidos pero todas las hojas fallan en su lectura, el sistema debe generar el informe maestro, el resumen estructurado y las incidencias con los errores, devolver código 2 y no generar informes individuales.

### RF-3. Identificación del examen y lectura de la hoja

El sistema debe identificar qué examen corresponde a cada hoja y leer sus casillas con tolerancia a escaneos imperfectos, sin adivinar cuando la lectura no sea fiable.

- **CA-3.1 [Evento]** Cuando procesa una hoja preparada, el sistema debe identificar su modelo y bloque a partir de las marcas de la plantilla y leerla con la plantilla correspondiente.
- **CA-3.2 [Condicional]** Si no se distinguen las marcas de esquina o el código detectado no pertenece a ninguna plantilla configurada, entonces el sistema debe registrar un error para esa hoja, indicar el motivo y continuar con el resto del lote.
- **CA-3.3 [Ubicuo]** El sistema debe leer hojas con rotaciones, inclinaciones, perspectiva, sombras y degradación razonables propias de una foto o un escaneo.
- **CA-3.4 [Condicional]** Si la alineación resulta deficiente o no permite una lectura fiable, entonces el sistema debe marcar la hoja como errónea, pedir que se vuelva a escanear y no asignar respuestas inventadas.
- **CA-3.5 [Evento]** Al leer una hoja, el sistema debe producir una imagen de control anotada con la respuesta leída o la duda en cada pregunta, para incorporarla a los informes.

### RF-4. Reglas de lectura de respuestas

El sistema debe aplicar a cada pregunta las reglas de la hoja: dos filas de marcas por pregunta, preferencia de la fila inferior y tratamiento explícito de la anulación X, las marcas incompatibles, las marcas múltiples y las marcas débiles.

- **CA-4.1 [Estado]** Mientras la fila inferior de una pregunta contenga alguna marca clara, débil o parcial, el sistema debe decidir la respuesta únicamente con esa fila e ignorar la superior.
- **CA-4.2 [Evento]** Cuando la fila que decide carece de marcas débiles o parciales y contiene exactamente una opción marcada y ninguna X, el sistema debe registrar esa opción como respuesta.
- **CA-4.3 [Evento]** Cuando la fila que decide carece de marcas débiles o parciales y contiene una X sin ninguna opción marcada, el sistema debe registrar la pregunta como en blanco.
- **CA-4.4 [Evento]** Cuando ninguna de las dos filas contiene marcas, el sistema debe registrar la pregunta como en blanco.
- **CA-4.5 [Condicional]** Si la fila que decide contiene alguna marca débil o parcial, entonces debe dejar la pregunta pendiente de revisión con el motivo «marca débil o parcial» y no elegir ninguna opción, aunque haya además marcas claras en esa fila o en la superior.
- **CA-4.6 [Condicional]** Si la fila que decide no tiene marcas débiles o parciales y contiene más de una opción marcada, entonces debe dejar la pregunta pendiente de revisión con el motivo «varias opciones en la misma fila» y no elegir ninguna.
- **CA-4.7 [Condicional]** Si la fila que decide no tiene marcas débiles o parciales y contiene una X junto con al menos una opción marcada, entonces debe dejar la pregunta pendiente de revisión con el motivo «marcas incompatibles» y no elegir ninguna.
- **CA-4.8 [Ubicuo]** El sistema debe considerar la X como indicador de anulación o blanco, nunca como una opción de respuesta válida.
- **CA-4.9 [Condicional]** Si la fila superior contiene una X y la inferior contiene una opción, entonces se aplica la preferencia de la fila inferior y la respuesta es la opción marcada abajo.

### RF-5. Lectura y validación del DNI/NIE

El sistema debe obtener el DNI o NIE de cada hoja a partir de sus casillas y comprobarlo; si no puede hacerlo con seguridad, debe dejarlo pendiente de revisión.

- **CA-5.1 [Ubicuo]** El sistema debe leer el DNI o NIE de las casillas destinadas a ello y comprobar la letra de control tanto para DNI de ocho dígitos como para NIE con prefijo X, Y o Z seguido de siete dígitos.
- **CA-5.2 [Condicional]** Si falta la letra, el número está incompleto, hay marcas débiles o varias marcas en una columna, las casillas no se distinguen o la letra no cuadra con el número, entonces el sistema debe dejar el DNI pendiente de revisión con su motivo y no asignar ninguno.
- **CA-5.3 [Condicional]** Si existe una corrección manual guardada para el DNI de esa hoja, el sistema debe guardar y mostrar ese valor tal cual, recortando únicamente espacios al principio y al final, conservando espacios interiores y sin validar su formato ni su letra de control. Un valor vacío o formado solo por espacios equivale a retirar la corrección manual.
- **CA-5.4 [Condicional]** Si una hoja no tiene DNI tras aplicar la lectura y las correcciones, entonces debe permanecer sin DNI, no debe aparecer en la tabla de alumnos y su informe individual debe identificarse por la hoja de origen.
- **CA-5.5 [Ubicuo]** La normalización de un DNI para agrupar alumnos, comparar DNI repetidos y construir nombres de informe debe consistir únicamente en recortar espacios extremos y convertir a mayúsculas, conservando espacios interiores; no debe modificar el valor guardado ni implicar validación alguna del texto introducido manualmente. En el resumen y en el informe individual se muestra el valor guardado; en la tabla de alumnos se usa la clave normalizada.
- **CA-5.6 [Ubicuo]** El sistema debe mostrar los DNI manuales como texto literal y nunca interpretarlos como fórmulas, y no debe usar el texto literal como ruta o nombre de archivo sin el saneado previo de RF-15.

### RF-6. Claves de respuestas

El sistema debe gestionar una clave por examen, validarla y permitir que sea opcional.

- **CA-6.1 [Ubicuo]** El sistema debe aceptar para cada examen una clave formada por una secuencia de respuestas, una por pregunta, usando las opciones válidas del examen o el guion `-` para indicar pregunta anulada.
- **CA-6.2 [Evento]** Al normalizar una clave, el sistema debe ignorar espacios y mayúsculas o minúsculas; una clave vacía o formada solo por interrogantes de relleno debe interpretarse como ausencia de clave.
- **CA-6.3 [Condicional]** Si una clave no tiene tantas posiciones como preguntas tiene el examen, contiene caracteres no permitidos o anula todas las preguntas, entonces el sistema debe rechazarla como error de configuración indicando el examen afectado y no modificar resultados.
- **CA-6.4 [Condicional]** Si una plantilla declara sus propias opciones de respuesta, la clave de ese examen debe validarse contra esas opciones y no contra las opciones globales.
- **CA-6.5 [Ubicuo]** Cada examen configurado puede tener clave o carecer de ella de forma independiente.
- **CA-6.6 [Evento]** Cuando la clave está disponible antes de corregir, las notas se calculan en la misma pasada; cuando no lo está, el sistema solo lee las respuestas, deja el examen en estado «Sin clave» y registra la falta de clave como incidencia.

### RF-7. Puntuación de una hoja corregida

El sistema debe calcular aciertos, fallos, blancos y nota de cada hoja que tenga respuestas resueltas y clave.

- **CA-7.1 [Ubicuo]** El sistema debe penalizar o bonificar cada pregunta según los valores configurados de acierto, fallo y blanco.
- **CA-7.2 [Ubicuo]** El sistema debe excluir por completo del recuento y de la puntuación las preguntas anuladas con `-` en la clave.
- **CA-7.3 [Evento]** Cuando una respuesta es correcta debe sumar un acierto y el valor de acierto; cuando es incorrecta debe sumar un fallo y el valor de fallo; cuando está en blanco debe sumar un blanco y el valor de blanco.
- **CA-7.4 [Ubicuo]** El sistema debe calcular la nota como el mínimo entre la nota máxima y el cociente del máximo entre cero y los puntos obtenidos entre el producto de las preguntas válidas por el valor de acierto, multiplicado por la nota máxima, y redondeada a dos decimales.
- **CA-7.5 [Ubicuo]** Los valores por defecto deben ser: opciones A, B, C y D; acierto 1; fallo -1/3; blanco 0; nota máxima 10.
- **CA-7.6 [Condicional]** Si el valor de acierto o la nota máxima no son mayores que cero, o algún valor de puntuación no es un número finito, entonces el sistema debe rechazar la configuración y no calcular notas.

### RF-8. Estados e incidencias de las hojas

El sistema debe asignar a cada hoja un estado de corrección y, de forma independiente, la relación de incidencias que la afectan, para que ambas dimensiones sean observables y coherentes.

- **CA-8.1 [Ubicuo]** Cada hoja leída debe tener uno de tres estados de corrección —«Pendiente de revisión», «Sin clave de respuestas» o «Corregida»— y una lista independiente de incidencias; los informes deben mostrar estado e incidencias por separado.
- **CA-8.2 [Condicional]** Si una hoja tiene al menos una respuesta pendiente de revisión, entonces debe estar en estado «Pendiente de revisión», con independencia de que exista clave, y no debe mostrar aciertos, fallos, blancos ni nota.
- **CA-8.3 [Condicional]** Si una hoja no tiene respuestas pendientes y su examen carece de clave, entonces debe estar en estado «Sin clave de respuestas», no debe mostrar aciertos, fallos, blancos ni nota y la falta de clave debe registrarse como incidencia que impide obtener su nota.
- **CA-8.4 [Condicional]** Si una hoja no tiene respuestas pendientes y su examen tiene clave, entonces debe estar en estado «Corregida» y debe mostrar aciertos, fallos, blancos y nota, que serán definitivos solo si no concurre una incidencia bloqueante.
- **CA-8.5 [Estado]** Mientras una hoja tenga pendiente el DNI pero sus respuestas estén resueltas, su estado de corrección debe seguir siendo el que corresponda a sus respuestas; la falta de DNI es una incidencia no bloqueante que no impide calcular su nota.
- **CA-8.6 [Condicional]** Si existe una corrección manual almacenada con un valor inválido, entonces la hoja debe conservar el estado y la nota que correspondan a la lectura automática como resultado provisional, visible en el resumen de la hoja y en su informe individual, pero no debe contar para la nota final ni entrar en el análisis de ítems hasta que la incidencia se resuelva.
- **CA-8.7 [Evento]** Cuando una revisión manual resuelve las dudas de una hoja, al volver a corregir el lote debe actualizarse su estado y sus resultados; el recálculo no aplica correcciones manuales nuevas.
- **CA-8.8 [Ubicuo]** Una nota solo debe ser computable para la nota final cuando la hoja está en estado «Corregida» y carece de incidencias bloqueantes, entendidas como corrección manual inválida o DNI repetido.
- **CA-8.9 [Ubicuo]** El sistema debe registrar y mostrar cada incidencia por separado en Incidencias, revisión y resumen estructurado; para el contenido de una celda de la tabla de alumnos se aplica la precedencia «REPETIDO» > «Pendiente» > «Sin clave» > nota numérica.

### RF-9. Revisión de incidencias y correcciones manuales

El sistema debe ofrecer un medio local para que una persona resuelva las respuestas dudosas, los DNI incompletos, los DNI repetidos y las correcciones manuales inválidas, y debe conservar esas decisiones.

- **CA-9.1 [Evento]** Cuando una respuesta o un DNI queda pendiente, el sistema debe crear una entrada de revisión con la hoja de origen, la pregunta o el campo afectado, el motivo y un recorte de la zona dudosa; cuando existe una corrección manual inválida, debe crear además una entrada que identifique la hoja, el campo y el valor inválido guardado; cuando existe un DNI repetido, debe crear una entrada con los documentos y exámenes afectados.
- **CA-9.2 [Ubicuo]** La página de revisión debe permitir elegir una opción válida o «blanco» para cada pregunta pendiente, escribir un DNI como texto libre sin validación de formato ni letra para cada DNI pendiente y retirar cualquier corrección manual guardada, ya sea de respuesta o de DNI, para volver a la lectura automática; debe poder guardarse solo una parte de las respuestas.
- **CA-9.3 [Evento]** Cuando la página de revisión se abre servida por la aplicación y se pulsa guardar, las correcciones deben guardarse directamente en la ubicación técnica interna de la carpeta de resultados y mostrarse confirmación; cuando se abre como archivo local, la página debe descargar las correcciones para que la persona las coloque en la ubicación técnica interna que indique la aplicación, no en la raíz visible de resultados.
- **CA-9.4 [Evento]** Cuando se vuelve a corregir el lote, las correcciones manuales guardadas deben aplicarse con preferencia sobre la lectura automática: una opción válida sustituye a la respuesta leída, «blanco» deja la pregunta en blanco y un DNI sustituye al leído tal cual, sin validación de formato ni letra.
- **CA-9.5 [Ubicuo]** Las correcciones manuales guardadas deben sobrevivir a nuevas ejecuciones de la corrección y a los recálculos, y no deben borrarse al regenerar los informes.
- **CA-9.6 [Condicional]** Si una corrección manual almacenada contiene un valor que no es una opción válida del examen ni la indicación de blanco, entonces el sistema no debe aplicarla, debe conservar el resultado de la lectura automática como resultado provisional, resaltar el campo afectado en la página de revisión con el valor inválido guardado y registrarlo como incidencia con su motivo; el lote debe quedar pendiente hasta que se corrija o se retire la corrección.
- **CA-9.7 [Ubicuo]** La página de revisión debe mostrar las hojas afectadas por un DNI repetido, con su documento de origen, página si procede y código de examen, para permitir corregir el DNI de alguna de ellas.
- **CA-9.8 [Evento]** Cuando se retira una corrección manual de respuesta, la pregunta vuelve a la lectura automática; si la lectura automática estaba pendiente, la pregunta permanece pendiente y no se resuelve por el hecho de retirar la corrección.
- **CA-9.9 [No deseado]** Si el archivo de correcciones manuales tiene cabeceras incorrectas, delimitadores o codificación no válidos, columnas ausentes o filas estructuralmente corruptas, entonces el sistema debe informar de un error de lectura indicando la línea o causa, terminar con código 1 y no modificar resultados; solo los valores inválidos dentro de filas bien formadas se tratan como incidencia conforme a CA-9.6.

### RF-10. Recálculo de notas sin releer los escaneos

El sistema debe permitir actualizar claves, puntuación y ponderación sobre una corrección ya leída sin volver a procesar las imágenes.

- **CA-10.1 [Evento]** Cuando se solicita recalcular, el sistema debe actualizar las claves, los valores de puntuación y la ponderación a partir de los datos ya leídos, sin volver a acceder a los escaneos ni releer o reaplicar el archivo de correcciones manuales guardadas.
- **CA-10.2 [Evento]** Al recalcular, el sistema debe volver a determinar el estado y las notas de todas las hojas con las correcciones ya aplicadas, recalcular las notas finales y regenerar el informe maestro, los informes individuales y el resumen.
- **CA-10.3 [Ubicuo]** El recálculo debe mantener las respuestas pendientes como pendientes, los errores como errores, las incidencias ya registradas y las correcciones manuales ya aplicadas.
- **CA-10.4 [No deseado]** Si la carpeta de resultados no contiene una corrección anterior, entonces el sistema debe informar de que primero hay que corregir el lote y no debe crear resultados.
- **CA-10.5 [No deseado]** Si una clave, un valor de puntuación o una ponderación no son válidos, entonces el sistema debe mostrar el error y dejar intactos los resultados anteriores.

### RF-11. Carga de respuestas correctas desde archivo en la aplicación

La aplicación de escritorio debe permitir rellenar las respuestas correctas de los exámenes cargados a partir de una hoja de cálculo o de un archivo CSV o de texto.

- **CA-11.1 [Evento]** Cuando se elige un archivo de respuestas correctas válido, el sistema debe interpretarlo y cargar las respuestas de los exámenes configurados que reconozca; los códigos desconocidos deben ignorarse con un aviso y sus campos correspondientes quedan sin cambios.
- **CA-11.2 [Opcional]** El sistema debe admitir exactamente estos formatos: una columna por examen con el código en la cabecera y una fila por pregunta; una tabla con columnas de examen, pregunta y respuesta correcta, donde una celda de examen vacía continúa el examen anterior; una fila por examen con el código y la clave completa; una única columna o fila con las respuestas en orden cuando solo hay una plantilla; y una hoja de cálculo por examen con el código como nombre de la hoja.
- **CA-11.3 [Ubicuo]** El sistema debe aceptar respuestas en minúsculas o mayúsculas separadas por espacios, comas o punto y coma, y el guion `-` para preguntas anuladas.
- **CA-11.4 [No deseado]** Si el archivo no se puede leer, no se reconoce ninguna respuesta correcta de exámenes configurados o alguna respuesta reconocida no es válida para su examen, entonces el sistema debe mostrar el error y no modificar ninguno de los campos de respuestas correctas.
- **CA-11.5 [Evento]** Cuando la carga termina correctamente, el sistema debe rellenar únicamente los campos de los exámenes reconocidos, dejar sin cambios los demás y esperar a que la persona pulse corregir o recalcular.
- **CA-11.6 [Condicional]** Si un archivo contiene entradas duplicadas para un mismo examen con el mismo valor, el sistema debe aceptarlas como una sola; si contienen valores distintos, debe producir un error de carga sin modificar campos.

La lectura de respuestas correctas desde una hoja rellenada se especifica en RF-20.

### RF-12. Nota final por alumno y ponderación

El sistema debe calcular una nota final por alumno cuando un mismo DNI tiene notas en varios exámenes.

- **CA-12.1 [Ubicuo]** El sistema debe agrupar las notas por DNI normalizado, entendiendo por tal el resultado de recortar espacios extremos y convertir a mayúsculas sin eliminar espacios interiores, y debe aplicar el modo de ponderación configurado.
- **CA-12.2 [Evento]** Cuando el modo es «media simple» o no se especifica ninguno, el sistema debe calcular la media aritmética de las notas numéricas disponibles dando el mismo peso a cada examen.
- **CA-12.3 [Evento]** Cuando el modo es «según número total de preguntas», el sistema debe ponderar cada nota por el número total de preguntas de su plantilla, incluidas las anuladas con `-`, aunque estas sigan excluidas del cálculo de aciertos, fallos, blancos y nota.
- **CA-12.4 [Evento]** Cuando el modo es «pesos personalizados», el sistema debe usar el peso indicado para cada examen configurado, con valor 1 para los exámenes sin peso explícito; un peso cero excluye ese examen del cálculo.
- **CA-12.5 [Ubicuo]** En el cálculo de la nota final solo deben intervenir las notas definitivas disponibles; «Pendiente», «Sin clave», «REPETIDO», la nota provisional de una hoja con corrección manual inválida y la ausencia de nota no deben contar.
- **CA-12.6 [Ubicuo]** La nota final debe redondearse a dos decimales; si solo hay una nota numérica disponible debe coincidir con ella y, si no hay ninguna, debe quedar vacía.
- **CA-12.7 [No deseado]** Si el modo de ponderación no es válido, un peso no es numérico o finito, algún peso es negativo, algún código de peso no corresponde a ningún examen configurado o la suma de los pesos de todos los exámenes configurados, una vez aplicados los valores por defecto, no es mayor que cero, entonces el sistema debe rechazar la configuración y no modificar resultados.
- **CA-12.8 [Ubicuo]** El informe maestro debe explicar el modo de ponderación aplicado para que cualquier lectura de las notas finales sea interpretable.

### RF-13. DNI repetidos dentro de un bloque

El sistema debe distinguir entre un alumno que se examina de varios bloques, lo cual es normal, y una repetición dentro de un mismo bloque, que es una incidencia.

- **CA-13.1 [Ubicuo]** El sistema debe permitir que un mismo DNI aparezca en bloques distintos sin marcarlo como incidencia; las notas de cada bloque deben mostrarse y participar con normalidad en la nota final según la ponderación configurada.
- **CA-13.2 [Condicional]** Si un mismo DNI aparece más de una vez dentro de un mismo bloque, aunque sea en modelos distintos como A1 y B1, o dentro del grupo sin bloque, entonces el sistema debe marcar como incidencia todas las hojas afectadas.
- **CA-13.3 [Evento]** Aunque exista un DNI repetido, el sistema debe seguir procesando el lote completo, devolver los resultados de todas las hojas, incluidas las afectadas, y generar los informes.
- **CA-13.4 [Ubicuo]** El sistema debe identificar cada hoja afectada por su documento de origen, incluida la página si procede, y por su código de examen, y debe mostrarlo en las incidencias, en el resumen y en la página de revisión.
- **CA-13.5 [Estado]** Mientras la incidencia siga activa, las notas de los exámenes afectados deben marcarse como «REPETIDO» en la tabla de alumnos y excluirse de la nota final; las demás notas válidas del alumno deben seguir calculándose con normalidad.
- **CA-13.6 [Ubicuo]** Los informes individuales de las hojas afectadas deben conservarse y mostrar su lectura, respuestas, imagen corregida y nota provisional si está corregida, señalados como DNI repetido.
- **CA-13.7 [Evento]** Cuando se corrige el DNI de una de las hojas afectadas desde la revisión o se retira la página o el documento duplicado del lote y se vuelve a corregir, la incidencia debe desaparecer si ya no quedan DNI repetidos en el bloque y las notas deben volver a contar con normalidad. Para un PDF multipágina, retirar una página duplicada exige sustituir el documento de entrada por una copia sin esa página; la aplicación no modifica el original y advierte de que retirar el documento completo afecta a todas sus páginas.
- **CA-13.8 [Ubicuo]** Mientras haya un DNI repetido, la línea de órdenes debe comunicar que el lote requiere revisión y el resumen debe incluir el DNI repetido y los documentos afectados.
- **CA-13.9 [Ubicuo]** El sistema debe considerar las plantillas sin bloque como un grupo propio e independiente de los bloques 1 a 4, tanto para detectar DNI repetidos como para agrupar los informes individuales.

### RF-14. Informe maestro de la corrección

El sistema debe generar un libro de hoja de cálculo maestro que concentre los resultados de todo el lote y sea legible por una persona.

- **CA-14.1 [Evento]** Al finalizar una corrección o un recálculo, el sistema debe generar el informe maestro con pestañas de Resumen, Alumnos, Respuestas, Análisis de ítems e Incidencias.
- **CA-14.2 [Evento]** La pestaña Resumen debe mostrar una fila por cada hoja leída con el documento de origen, el examen, el DNI, aciertos, fallos, blancos y nota cuando existan cálculos, el estado de corrección, las incidencias de la hoja y la referencia al informe individual correspondiente.
- **CA-14.3 [Evento]** La pestaña Alumnos debe mostrar una fila por cada DNI conocido, una columna por código de examen presente en el lote y la nota final; para cada celda debe aplicarse la precedencia «REPETIDO» > «Pendiente» > «Sin clave» > nota numérica, mostrando nota solo cuando sea computable conforme a CA-8.8; los alumnos sin DNI no deben aparecer en esta pestaña.
- **CA-14.4 [Evento]** La pestaña Respuestas debe mostrar por hoja la respuesta registrada en cada pregunta, distinguiendo las respuestas pendientes con un signo de interrogación y las blancas con un guion, y destacando las pendientes.
- **CA-14.5 [Evento]** La pestaña Análisis de ítems debe mostrar solo las hojas en estado «Corregida» sin incidencias bloqueantes, para cada examen con clave y al menos una de esas hojas, cada pregunta no anulada con su dificultad como porcentaje de aciertos con un decimal, su discriminación como correlación entre acertar esa pregunta y acertar el resto con dos decimales cuando sea calculable, y el recuento de elección de cada opción y de blancos; si no hay datos suficientes debe mostrar un mensaje explicativo.
- **CA-14.6 [Evento]** La pestaña Incidencias debe listar separadamente las respuestas y DNI pendientes con su motivo, las hojas con error con su motivo, las hojas sin clave por falta de clave, las correcciones manuales inválidas con su hoja, campo y valor guardado, las correcciones asociadas a un documento cambiado, y los DNI repetidos con sus documentos afectados; si no hay ninguna debe indicar que no hay incidencias.
- **CA-14.7 [Evento]** Al regenerar el informe maestro tras corregir o recalcular, su contenido debe reflejar solo la corrección actual, sin filas ni datos obsoletos.
- **CA-14.8 [Ubicuo]** El sistema debe escribir los DNI y demás textos introducidos manualmente como texto literal escapado, nunca como fórmulas, en las hojas de cálculo y archivos de intercambio.
- **CA-14.9 [Evento]** La pestaña Análisis de ítems debe mostrar, por cada examen con datos, la fiabilidad KR-20 calculada sobre las mismas hojas definitivas e ítems válidos que la dificultad y la discriminación, usando la varianza poblacional de las puntuaciones totales; mostrará el valor con dos decimales cuando sea calculable y «No calculable» cuando haya menos de 2 ítems, menos de 2 hojas o varianza total nula.
- **CA-14.10 [Evento]** La pestaña Análisis de ítems debe añadir por pregunta una columna «Avisos» que indique «Discriminación baja (< 0,20)» cuando la discriminación sea calculable y menor que 0,20, y «Distractor sin elecciones: …» o «Distractores sin elecciones: …» cuando alguna opción incorrecta de la plantilla del examen no haya sido elegida por ninguna hoja; si hay varios avisos se separarán con «; » y si no hay avisos la celda quedará vacía. Todos los textos estarán disponibles en castellano, euskera e inglés.

### RF-15. Informes individuales por hoja

El sistema debe generar un informe individual por cada hoja leída, organizado por bloque, con la información suficiente para que el alumnado entienda su corrección.

- **CA-15.1 [Evento]** Al finalizar una corrección o un recálculo, el sistema debe generar un informe individual por cada hoja leída, incluidas las pendientes, las que no tienen clave y las afectadas por cualquier incidencia, agrupadas por bloque; los modelos de un mismo bloque deben compartir ubicación y las hojas sin bloque deben tener su propia agrupación, independiente de los bloques 1 a 4.
- **CA-15.2 [Evento]** Cada informe individual debe contener una hoja de resumen con el archivo de origen, examen, asignatura y convocatoria si existen, DNI o indicación de no detectado, estado de corrección, incidencias, puntuación utilizada, resultados y observaciones; una hoja de respuestas por pregunta con la respuesta leída, la correcta y el resultado (Acierto, Fallo, Blanco, Anulada, Revisar o Sin clave); y la imagen corregida anotada incrustada.
- **CA-15.3 [Condicional]** Si no hay imagen de control disponible para una hoja, entonces el informe debe explicarlo en el lugar previsto para la imagen sin impedir el resto del informe.
- **CA-15.4 [Ubicuo]** El informe individual debe nombrarse con una base saneada derivada del DNI cuando se conoce o de la hoja de origen y su página cuando no; si un mismo DNI se repite dentro del bloque, los informes deben distinguirse por el código de examen y, en cualquier caso, debe garantizarse unicidad sin distinguir mayúsculas dentro de cada carpeta mediante sufijos numéricos. La base saneada debe eliminar separadores de ruta, caracteres reservados y nombres especiales del sistema, y nunca debe usarse el DNI literal como ruta.
- **CA-15.5 [Estado]** Mientras una hoja esté pendiente, su informe debe indicar qué preguntas están pendientes; si está sin clave, debe explicar que solo se han leído las respuestas y que falta la clave como incidencia; si está corregida, debe mostrar aciertos, fallos, blancos y nota; si tiene una incidencia bloqueante, debe mostrar la nota provisional y la relación de incidencias que impiden considerarla definitiva.
- **CA-15.6 [Ubicuo]** El informe individual debe mostrar el DNI guardado como texto literal y aplicar las mismas reglas de escapado que el informe maestro.

### RF-16. Resumen para automatización y códigos de salida

El sistema debe exponer el resultado del lote de forma inequívoca tanto para personas como para programas.

- **CA-16.1 [Evento]** Al finalizar la corrección o el recálculo, el sistema debe generar un resumen estructurado con el número de hojas leídas, corregidas, pendientes de respuestas, con DNI por completar y sin clave, la lista de incidencias por hoja con su motivo —incluidas hojas con error, correcciones manuales inválidas, correcciones asociadas a documento cambiado y DNI repetidos con sus documentos afectados— y el resultado de la migración cuando proceda.
- **CA-16.2 [Evento]** La línea de órdenes debe terminar con código 0 cuando no exista ninguna incidencia de las enumeradas en CA-16.3.
- **CA-16.3 [Evento]** La línea de órdenes debe terminar con código 2 cuando exista alguna respuesta o DNI pendiente, alguna hoja con error, alguna corrección manual inválida, alguna corrección asociada a documento cambiado, algún DNI repetido o alguna hoja en estado «Sin clave», después de procesar todo el lote y generar los resultados posibles.
- **CA-16.4 [No deseado]** Si hay un error de configuración, de entradas, de formato del archivo de correcciones o de parámetros que impida iniciar o recalcular, entonces la línea de órdenes debe terminar con código 1 y no dejar resultados parciales.
- **CA-16.5 [Ubicuo]** El recálculo debe aplicar los mismos criterios de estado y de código de salida que la corrección inicial.

### RF-17. Flujo de corrección en la aplicación de escritorio

La aplicación de escritorio debe permitir realizar toda la corrección sin usar la línea de órdenes y debe guiar a la persona en los casos pendientes.

- **CA-17.1 [Ubicuo]** La aplicación debe permitir añadir y quitar plantillas, introducir las respuestas correctas o cargarlas desde archivo o desde una hoja rellenada, marcar explícitamente un examen como «Sin respuestas correctas» o borrar su valor guardado, ajustar puntuación y ponderación, elegir carpeta de escaneos y carpeta de resultados, y ejecutar las acciones de corregir, recalcular, revisar incidencias y abrir la carpeta de resultados.
- **CA-17.2 [No deseado]** Si falta la plantilla, la carpeta de escaneos o la carpeta de salida, o alguna ruta no existe, entonces la aplicación debe avisar y no iniciar la corrección.
- **CA-17.3 [No deseado]** Si la carpeta de resultados está dentro de la carpeta de escaneos o es la misma, entonces la aplicación debe rechazar la operación con un error y no iniciar la corrección.
- **CA-17.4 [Estado]** Mientras se corrige o recalcula, la aplicación debe mostrar progreso y estado sin congelar la ventana.
- **CA-17.5 [Evento]** Al terminar, la aplicación debe mostrar el resumen de hojas leídas, corregidas, sin clave, pendientes de respuestas, DNI por completar, correcciones manuales inválidas, DNI repetidos y errores, además de la tabla de notas por alumno, y habilitar las acciones siguientes según corresponda.
- **CA-17.6 [Evento]** Cuando haya respuestas pendientes, DNI pendientes, DNI repetidos, correcciones manuales inválidas o correcciones asociadas a documento cambiado, la aplicación debe ofrecer abrir la página de revisión y mantenerla accesible para guardar correcciones directamente; si no hay incidencias de ese tipo, la acción debe estar deshabilitada.
- **CA-17.7 [Evento]** Cuando el resultado incluya hojas sin respuestas correctas, la aplicación debe marcar la falta de respuestas correctas como incidencia e indicar que se pueden escribir o cargar y recalcular sin volver a leer los escaneos para resolverla.
- **CA-17.8 [Ubicuo]** Las pestañas de la aplicación deben disponer de desplazamiento vertical para que todos sus controles sean accesibles en pantallas pequeñas, manteniendo fijas la cabecera y las pestañas; la ventana debe abrirse con un tamaño ajustado al espacio disponible de la pantalla.
- **CA-17.9 [Ubicuo]** La pestaña «Corregir exámenes» debe mostrar como texto inicial exacto, en castellano: «Añade las plantillas PDF de tus exámenes (la plantilla original que aporta la aplicación, sin rellenar ni modificar), elige la carpeta de escaneos (donde están los archivos PDF, PNG, JPG, JPEG, TIFF o BMP de los exámenes; solo esos archivos) y la de resultados (donde se guardarán los resultados del análisis), y pulsa «Corregir exámenes». Para calcular las notas, indica las respuestas correctas de cada examen (puedes escribirlas, cargarlas desde Excel/CSV o leerlas de una hoja rellenada). Si aún no las tienes, puedes corregir ahora y añadirlas más tarde con «Recalcular notas» sin volver a escanear.» En euskera e inglés debe existir su traducción equivalente.
- **CA-17.10 [Ubicuo]** Las etiquetas, encabezados, botones, ayudas, mensajes y estados visibles de la aplicación y de los informes que antes decían «clave» o «claves» deben usar «respuestas correctas» y su traducción equivalente en euskera e inglés; los identificadores internos y formatos de archivo no cambian.
- **CA-17.11 [Ubicuo]** La cabecera de la aplicación y el diálogo «Acerca de» deben mostrar el lema exacto `Automated Multiple-Choice Exam Correction for Higher Education` en los tres idiomas de la interfaz.

### RF-18. Repetición de la corrección y conservación de datos

El sistema debe permitir corregir repetidamente el mismo lote sin perder trabajo manual ni mezclar resultados de ejecuciones anteriores.

- **CA-18.1 [Evento]** Cuando se vuelve a corregir sobre la misma carpeta de resultados, el sistema debe releer la entrada actual, regenerar los entregables y sustituir los informes individuales anteriores que ya no correspondan al lote.
- **CA-18.2 [Evento]** Al repetir la corrección, las correcciones manuales guardadas que sigan siendo aplicables deben conservarse y aplicarse de nuevo conforme a CA-18.5 y CA-18.6.
- **CA-18.3 [Evento]** Cuando la aplicación repite una corrección sobre una carpeta con resultados previos y un campo de clave está vacío y no marcado explícitamente como «Sin clave», debe rellenarse con la clave guardada; si el campo tiene texto introducido por la persona o se marcó como «Sin clave», se respeta esa decisión.
- **CA-18.4 [Ubicuo]** El sistema debe mantener separados los archivos técnicos internos de los entregables visibles, de modo que la carpeta de resultados muestre el informe maestro, los informes individuales y, si procede, la página de revisión.
- **CA-18.5 [Evento]** Al guardar una corrección manual, el sistema debe asociarla al documento de origen, página, examen detectado y huella del contenido de la hoja, además del campo corregido.
- **CA-18.6 [Condicional]** Si una corrección manual corresponde a una hoja ausente del lote, el sistema debe conservarla sin aplicarla y sin bloquear; si el mismo documento y página identifican un contenido distinto o el examen detectado cambió, no debe aplicarla y debe registrar una incidencia de documento cambiado; si apunta a una pregunta fuera del rango del examen, debe registrarla como corrección manual inválida.

### RF-19. Migración de resultados de versiones anteriores

El sistema debe migrar automáticamente las carpetas de resultados creadas por versiones anteriores para que sigan siendo utilizables sin perder correcciones ni tener que releer los escaneos.

- **CA-19.1 [Evento]** Cuando se consulta, recalcula o vuelve a corregir una carpeta de resultados de una versión anterior reconocida, el sistema debe detectar sus archivos técnicos en la ubicación antigua y moverlos automáticamente a la ubicación interna actual, dejando en la raíz los entregables y cualquier archivo ajeno desconocido sin tocar; solo se mueven los archivos técnicos reconocidos de las estructuras documentadas de versiones previas.
- **CA-19.2 [Condicional]** Si un mismo archivo técnico existe en la ubicación antigua y en la nueva, el archivo de correcciones manuales debe fusionarse por entradas —conservando las claves presentes solo en el archivo antiguo y prevaleciendo la entrada del archivo más reciente para una misma hoja y campo—, y para el resto de archivos técnicos debe conservarse el más reciente según su fecha de modificación.
- **CA-19.3 [Ubicuo]** Al migrar, el sistema debe actualizar las referencias internas a las imágenes de control u otros recursos reubicados para que los informes y el recálculo sigan funcionando.
- **CA-19.4 [Evento]** Tras la migración, el sistema debe permitir recalcular las notas sin volver a leer los escaneos y volver a corregir el lote con normalidad.
- **CA-19.5 [Ubicuo]** La migración no debe modificar las plantillas ni los escaneos originales ni eliminar los entregables visibles.
- **CA-19.6 [No deseado]** Si la migración se interrumpe o falla por permisos, espacio u otra causa, entonces el sistema debe realizarla mediante copia temporal y confirmación final, conservar un estado completo antiguo o nuevo sin mezcla parcial e informar del error con código 1.

### RF-20. Lectura de respuestas correctas desde una hoja rellenada

La aplicación de escritorio debe permitir obtener las respuestas correctas de un examen leyendo una hoja de respuestas rellenada y marcada con el DNI centinela `00000000` sin letra, sin necesidad de preparar un Excel ni teclear la secuencia.

- **CA-20.1 [Ubicuo]** La aplicación debe ofrecer en «Corregir exámenes» una acción para leer las respuestas correctas desde una hoja rellenada. La acción debe requerir que haya al menos una plantilla PDF preparada cargada; si no la hay, debe avisar sin abrir el selector de archivos. Esta vía es solo de escritorio; la línea de órdenes no necesita ofrecerla.
- **CA-20.2 [Evento]** El selector debe aceptar un único archivo con extensión `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tif`, `.tiff` o `.bmp`, sin distinguir mayúsculas. Si es una imagen, debe contener una sola hoja; si es un PDF, debe tener exactamente una página. Un PDF de varias páginas o un archivo de otro formato debe rechazarse con un error claro sin modificar ningún campo.
- **CA-20.3 [Evento]** Al leer la hoja, la aplicación debe identificar el examen por las marcas de esquina y usar la plantilla preparada cargada correspondiente. Si no se distinguen las marcas, la hoja no está preparada, el código detectado no está entre las plantillas cargadas o no se puede alinear, debe mostrar un error y no modificar campos.
- **CA-20.4 [Ubicuo]** La hoja solo es válida como hoja de respuestas correctas si el DNI se lee con ocho dígitos `00000000`, sin prefijo NIE y sin letra de control, con casillas nítidas y sin marcas dudosas o dobles. Cualquier otro DNI, NIE, letra presente, dígito incorrecto o lectura dudosa debe rechazarse con un error que indique el motivo.
- **CA-20.5 [Evento]** Cuando la hoja y el DNI centinela son válidos, la aplicación debe leer cada pregunta con las reglas de RF-4 y exigir que cada una tenga exactamente una opción válida marcada. Cada pregunta debe producir una letra de las opciones de la plantilla; no se admite clave parcial.
- **CA-20.6 [No deseado]** Si alguna pregunta queda en blanco, marcada solo con X, con varias opciones, con X junto a una opción, con marca débil o parcial, o no se puede decidir con seguridad, entonces debe tratarse como incidencia de carga: mostrar un error que identifique los números de pregunta afectados y sus motivos, no cargar ninguna respuesta, no modificar los campos existentes y no iniciar el cálculo de notas.
- **CA-20.7 [Evento]** Cuando todas las preguntas y el DNI son válidos, la aplicación debe rellenar únicamente el campo de respuestas correctas del examen detectado con la secuencia de letras en mayúsculas, dejar los demás campos sin cambios, mostrar una confirmación con el examen y el número de respuestas, y esperar a que la persona pulse «Corregir exámenes» o «Recalcular notas».
- **CA-20.8 [No deseado]** Si el archivo no existe, no se puede abrir o leer, está dañado o no contiene una imagen válida, la aplicación debe mostrar un error y no modificar ningún campo.
- **CA-20.9 [Ubicuo]** La lectura debe ser solo de lectura sobre el archivo elegido y no debe crear resultados ni archivos en la carpeta de salida. La hoja centinela no debe incorporarse a los resultados ni a los informes.
- **CA-20.10 [Ubicuo]** Los botones, diálogos, errores y confirmaciones de esta vía deben existir en castellano, euskara e inglés y usar el idioma activo en el momento de la lectura.

## Requisitos no funcionales

- **RNF-1. Funcionamiento local y sin dependencia de red.** El sistema debe corregir lotes completos sin conexión, sin cuentas y sin servicios externos; no debe usar inteligencia artificial ni enviar datos a terceros.
- **RNF-2. Privacidad y seguridad de los datos personales.** El sistema debe tratar imágenes, DNI y notas como datos personales: no debe enviarlos fuera del equipo ni usar telemetría, y debe impedir que la página de revisión sea accesible desde otro equipo o por peticiones no autorizadas; las peticiones mal formadas o excesivas deben rechazarse sin escribir datos. Las pruebas y la documentación deben usar únicamente datos ficticios. Los directorios de resultados y cualquier salida con datos personales deben estar excluidos del control de versiones y nunca deben commitearse.
- **RNF-3. Integridad y ausencia de pérdidas.** El sistema nunca debe modificar los escaneos ni las plantillas originales; las correcciones manuales deben persistir; ante errores de configuración, parámetros o escritura no debe dejar resultados a medias ni sobrescribir los anteriores. La salida se genera en una ubicación temporal y se sustituye al completarse; una carpeta de resultados queda bloqueada frente a accesos concurrentes durante corrección, recálculo o migración.
- **RNF-4. Formatos abiertos y transparentes.** Los resultados entregables deben ser archivos legibles por personas con herramientas comunes (hojas de cálculo y páginas web locales), y los datos técnicos internos deben ser archivos abiertos y no una base de datos oculta. Los textos introducidos manualmente deben escribirse escapados y como texto literal, nunca como fórmulas.
- **RNF-5. Fiabilidad de la lectura.** El sistema debe probarse con casos desfavorables como fotos giradas o torcidas, marcas débiles, doble marca, sombras y ruido; ante la duda debe derivar siempre a revisión humana y nunca inventar una respuesta o un DNI.
- **RNF-6. Idioma y accesibilidad de los mensajes.** Todo texto visible para el usuario debe existir en castellano, euskara e inglés, con castellano como idioma por defecto; los nombres semánticos internos de estados y resultados son claves de negocio traducibles, no literales fijos en castellano. En la aplicación de escritorio, el cambio de idioma debe aplicarse al momento a la interfaz y a los diálogos sin perder los datos ya introducidos, y a los informes que se generen o regeneren después del cambio, sin reescribir automáticamente entregables ya existentes; al reabrir debe iniciarse en castellano. La línea de órdenes usa castellano por defecto y los documentos que genera usan el idioma activo en el momento de generarse. Se aplica la excepción de la constitución para el lema de marca fijo en inglés.
- **RNF-7. Compatibilidad con lotes existentes.** El sistema debe aceptar las plantillas preparadas, los escaneos y las correcciones manuales generadas por versiones anteriores de CorrecTest sin convertirlos manualmente y debe migrar automáticamente las carpetas de resultados según RF-19.
- **RNF-8. Consistencia entre vías de uso.** Para el mismo lote, claves, puntuación y ponderación, la línea de órdenes y la aplicación de escritorio deben producir los mismos estados, notas, informes, contadores y avisos.
- **RNF-9. Retroalimentación y claridad de errores.** Los errores deben identificar qué hoja, examen, clave o parámetro los provoca y explicar cómo resolverlos; las operaciones largas deben mostrar progreso en la aplicación de escritorio. La línea de órdenes no necesita barra de progreso y comunica el resultado final, el resumen y los errores.

## Dependencias y licencias

Esta funcionalidad no introduce por sí misma una pila técnica nueva: reutiliza la pila libre y gratuita de CorrecTest declarada en el proyecto. Toda dependencia que se añada para implementar esta especificación debe ser libre y gratuita, y debe quedar anotada en esta sección con su nombre y licencia antes de incorporarse.

## Casos límite

| Caso | Comportamiento esperado | Referencia |
|---|---|---|
| La entrada no existe, está vacía o solo contiene archivos ignorados u ocultos | Error de entrada, código 1, sin resultados. | RF-2, RF-16 |
| La entrada solo contiene archivos visibles de formatos no admitidos | Error de entrada, código 1, sin resultados. | RF-2, RF-16 |
| Hay archivos admitidos y además archivos visibles no admitidos | Error por cada archivo no admitido, se procesa el resto y el lote queda pendiente con código 2. | RF-2, RF-16 |
| La carpeta de escaneos contiene subdirectorios o enlaces simbólicos | Se ignoran y no se recorren. | RF-2 |
| Varias páginas de un PDF | Cada página es una hoja independiente aunque comparta archivo de origen. | RF-2 |
| Un PDF está cifrado, vacío o no se puede abrir | Error para el documento completo. | RF-2 |
| Una página concreta de un PDF está corrupta | Error solo para esa página; las demás páginas y archivos continúan. | RF-2 |
| Todas las hojas de los archivos admitidos fallan | Informe maestro con Incidencias y mensajes explicativos, resumen con errores, sin informes individuales, código 2. | RF-2, RF-14, RF-16 |
| Una hoja está torcida, girada o degradada | Se intenta la lectura; si es fiable se corrige y si no se marca error o duda según corresponda. | RF-3, RNF-5 |
| No se ven las marcas o el código no está configurado | Error para esa hoja; no se detiene el lote. | RF-3 |
| Pregunta en blanco en ambas filas | Blanco. | RF-4 |
| X en la fila superior y una opción marcada en la inferior | Prevalece la opción de la fila inferior. | RF-4 |
| Fila inferior con marca débil o parcial y fila superior con opción clara | Prevalece la fila inferior y la pregunta queda pendiente por marca débil o parcial. | RF-4 |
| Varias opciones marcadas en la fila que decide | Pendiente de revisión por varias opciones, sin respuesta asignada. | RF-4 |
| X junto con una o varias opciones en la fila que decide | Pendiente de revisión por marcas incompatibles, sin respuesta asignada. | RF-4 |
| Clave vacía o con solo interrogantes | Examen «Sin clave»; se leen las respuestas, no se puntúa, se marca incidencia por falta de clave y el lote queda pendiente. | RF-6, RF-8, RF-16 |
| Un lote solo tiene hojas «Sin clave» y ninguna otra incidencia | Se leen las respuestas y se generan los resultados posibles, pero la falta de clave es incidencia y el código de salida es 2. | RF-8, RF-16 |
| Clave más corta, más larga, con carácter no válido o toda a guiones | Error de configuración rechazado sin modificar resultados. | RF-6 |
| Plantilla con menos opciones que la configuración global | Se validan y leen las opciones de la plantilla. | RF-1, RF-6 |
| Se carga una única plantilla sin preparar | Error de configuración, código 1, sin resultados. | RF-1 |
| Una hoja tiene respuestas pendientes y además su examen no tiene clave | Prevalece el estado «Pendiente de revisión» y no hay nota. | RF-8 |
| Hoja sin DNI pero respuestas resueltas | Se corrige y se calcula su nota; no aparece en la tabla de alumnos y su informe se nombra por la hoja de origen y su página. | RF-5, RF-8, RF-15 |
| Varias páginas sin DNI de un mismo PDF o nombres saneados coincidentes | Los informes se distinguen mediante sufijos numéricos que garantizan unicidad sin distinguir mayúsculas en la carpeta. | RF-15 |
| DNI incompleto, con letra que no cuadra o con marcas dudosas | Queda pendiente de revisión como incidencia independiente de las respuestas. | RF-5 |
| Corrección manual de respuesta con una opción válida | Sustituye la lectura automática al volver a corregir. | RF-9 |
| Corrección manual de respuesta como «blanco» | Deja la pregunta en blanco y resuelve la duda. | RF-9 |
| Retirar una corrección manual de respuesta | Vuelve a la lectura automática; si esta estaba pendiente, la pregunta sigue pendiente. | RF-9 |
| Corrección manual almacenada con un valor inválido para ese examen | No se aplica; la nota de la lectura automática queda como provisional, se resalta en revisión, se registra como incidencia, no cuenta para la nota final ni para el análisis de ítems y el lote queda pendiente hasta corregirla o retirarla. | RF-8, RF-9, RF-12, RF-14, RF-16 |
| Varias incidencias en una misma hoja | Todas se registran por separado; la celda de alumnos aplica «REPETIDO» > «Pendiente» > «Sin clave» > nota y solo es computable sin incidencias bloqueantes. | RF-8, RF-14 |
| Corrección manual de DNI con espacios extremos o interiores | Se recorta solo el exterior, se conservan los interiores y se muestra el valor guardado; para agrupar, comparar y nombrar se usan mayúsculas y recorte exterior. | RF-5, RF-9, RF-12, RF-15 |
| Corrección manual de DNI vacía o solo con espacios | Equivale a retirar la corrección y prevalece la lectura automática. | RF-5, RF-9 |
| DNI manual con caracteres de ruta, comillas, punto y coma o prefijo de fórmula | Se muestra y guarda como texto escapado, nunca como fórmula; el nombre del informe usa una base segura independiente del texto literal. | RF-5, RF-14, RF-15, RNF-4 |
| Corrección manual de DNI | Se acepta tal cual, sin validar formato ni letra; sustituye al DNI leído y, si resuelve un duplicado, se recalcula la incidencia al volver a corregir. | RF-5, RF-9, RF-13 |
| Archivo de correcciones manuales malformado | Error de lectura con causa, código 1, resultados anteriores intactos. | RF-9, RF-16 |
| Corrección de una hoja que ya no está en el lote | Se conserva, no se aplica y no bloquea. | RF-18 |
| Mismo archivo y página con contenido distinto o examen detectado distinto | La corrección antigua no se aplica y se registra incidencia de documento cambiado. | RF-14, RF-18 |
| Corrección que apunta a una pregunta fuera de rango | Se registra como corrección manual inválida. | RF-9, RF-18 |
| Un mismo DNI en bloques distintos | No es incidencia; ambos bloques se muestran y cuentan en la nota final con la ponderación configurada. | RF-13 |
| Un mismo DNI dos veces en el mismo bloque, en el mismo modelo o en modelos distintos | Incidencia de DNI repetido: se procesa y devuelve todo, se identifica cada documento afectado, se marca «REPETIDO», la nota queda provisional y no cuenta para la nota final mientras siga duplicada. | RF-8, RF-13 |
| Un mismo DNI en una plantilla sin bloque y en una plantilla del bloque 1 | No es DNI repetido: las plantillas sin bloque constituyen un grupo propio e independiente de los bloques 1 a 4. | RF-13, RF-15 |
| Página duplicada dentro de un PDF multipágina | Se corrige el DNI en revisión o se sustituye el PDF de entrada por una copia sin esa página; el original no se modifica. | RF-13, RNF-3 |
| Alumno con una nota numérica y otro examen pendiente o sin clave | La nota final se calcula solo con las notas numéricas definitivas disponibles. | RF-12 |
| Peso personalizado cero para el único examen con nota del alumno | La nota final queda vacía. | RF-12 |
| Peso negativo, no numérico, no finito, código desconocido o suma total cero | Error de configuración sin modificar resultados. | RF-12 |
| Ponderación por número de preguntas con preguntas anuladas | El peso usa el total de preguntas de la plantilla, incluidas las anuladas; estas siguen excluidas de la nota. | RF-12 |
| Valores altos de fallo o blanco | La nota queda limitada al intervalo de cero a nota máxima. | RF-7 |
| Cargar claves con códigos desconocidos o claves de solo algunos exámenes | Códigos desconocidos se ignoran con aviso; se cargan las claves reconocidas y los demás campos quedan sin cambios. | RF-11 |
| Cargar claves con entradas duplicadas | Si coinciden se aceptan; si se contradicen, error sin modificar campos. | RF-11 |
| Recalcular sobre una carpeta sin corrección previa | Error; no se crean resultados. | RF-10, RF-16 |
| Recalcular con clave o puntuación inválida | Error; los resultados anteriores quedan intactos. | RF-10 |
| Recalcular después de guardar correcciones manuales nuevas en revisión | El recálculo no las aplica; es necesario volver a corregir el lote. | RF-8, RF-10 |
| El lote no tiene ninguna hoja corregida definitiva con clave | El análisis de ítems indica que no hay datos suficientes. | RF-14 |
| Carpeta de resultados dentro de la de escaneos o igual a ella | Se rechaza con error de configuración, código 1, en aplicación y línea de órdenes cuando la entrada es una carpeta. | RF-1, RF-17 |
| Fallo de escritura, permisos, espacio o interrupción durante la regeneración | Se conservan íntegros los resultados anteriores y se informa del error. | RNF-3, RF-16 |
| Dos accesos simultáneos sobre la misma carpeta de resultados | El segundo recibe error claro; no se mezclan resultados. | RNF-3 |
| Repetir la corrección en la misma carpeta de resultados | Se conservan las correcciones manuales aplicables y las claves guardadas en campos vacíos no marcados como «Sin clave»; se regenera todo sin informes huérfanos. | RF-18 |
| Quitar explícitamente la clave de un examen en la aplicación | El examen queda «Sin clave» (visible como «Sin respuestas correctas») y no se autorrellena su campo en la siguiente corrección. | RF-17, RF-18 |
| Leer respuestas correctas de una hoja con DNI `00000000` sin letra y todas las preguntas con una opción válida | Se detecta el examen por sus marcas y se rellena solo su campo de respuestas correctas; los demás campos no cambian y no se calculan notas hasta pulsar corregir o recalcular. | RF-20 |
| La supuesta hoja de respuestas correctas tiene otro DNI, NIE, letra o marcas dudosas en el DNI | Error indicando el motivo; no se modifica ningún campo. | RF-20 |
| La hoja de respuestas correctas tiene una pregunta en blanco, marcada con X, con varias opciones, con X más opción o con marca débil | Incidencia de carga: se indican las preguntas afectadas y el motivo, no se carga ninguna respuesta y no se modifica ningún campo ni se calculan notas. | RF-20 |
| Hoja de respuestas correctas en formato PDF con varias páginas, imagen corrupta o extensión no admitida | Error; no se modifica ningún campo. | RF-20 |
| Hoja de respuestas correctas de un examen cuya plantilla no está cargada o sin marcas de esquina | Error indicando el motivo; no se modifica ningún campo. | RF-20 |
| Se elige una hoja de respuestas correctas válida para un examen que ya tenía respuestas guardadas | Se sustituye únicamente el campo de ese examen tras una lectura válida; si la lectura falla, se conserva el valor anterior. | RF-20 |
| Abrir, recalcular o volver a corregir una carpeta de resultados de una versión anterior | Se migran automáticamente los archivos técnicos reconocidos a la ubicación interna actual, fusionando correcciones por entrada y conservando el resto de archivos más recientes por fecha; después se puede recalcular sin releer los escaneos. | RF-19 |
| Migración interrumpida o fallida | Estado completo antiguo o nuevo, sin mezcla parcial, con error notificado. | RF-19, RNF-3 |
| Cambiar de idioma con datos ya introducidos | La interfaz y los diálogos se traducen al momento sin perder datos; los informes ya generados no se reescriben automáticamente y los futuros usan el nuevo idioma. | RNF-6 |
| Reiniciar la aplicación después de cambiar de idioma | La aplicación vuelve a iniciarse en castellano. | RNF-6 |

## Fuera de alcance

- Generar plantillas nuevas de hojas de respuestas en PDF.
- Leer respuestas correctas desde una hoja rellenada en la línea de órdenes; esta vía es solo de la aplicación de escritorio.
- Preparar un PDF existente añadiéndole marcas de esquina, casillas de DNI u otros elementos.
- Inicializar una carpeta de examen o crear su configuración inicial a partir de plantillas.
- Reconocer marcas favorables por heurísticas que elijan una opción cuando la lectura es dudosa; toda duda va a revisión.
- Editar o mejorar los escaneos originales, recortar o eliminar páginas de un PDF o hacer OCR de texto libre ajeno a las casillas.
- Resolver automáticamente cuál de dos hojas con el mismo DNI es la correcta.
- Ofrecer por ahora una acción explícita en la revisión para descartar una hoja duplicada sin borrar el escaneo original; de momento se resuelve corrigiendo el DNI en revisión o sustituyendo el documento de entrada por una copia sin la página duplicada y volviendo a corregir.
- Servicios en red, nube, cuentas de usuario, trabajo colaborativo remoto, telemetría o inteligencia artificial.
- Gestión académica completa: expedientes, actas oficiales, subida de notas a plataformas externas o comunicación con el alumnado.
- Formatos de entrada no admitidos actualmente, como fotos HEIC, y la conversión automática entre formatos.
- Cambiar los formatos externos de intercambio o los nombres públicos del producto sin actualizar esta especificación y el plan.

## Criterios de finalización

- **CF-1. Cobertura funcional.** Todos los requisitos funcionales RF-1 a RF-20 y sus criterios de aceptación están implementados y son trazables a tareas y pruebas.
- **CF-2. Cobertura no funcional.** Los requisitos RNF-1 a RNF-9 están verificados, en particular el funcionamiento sin red, la no modificación de originales, la exclusión de resultados del control de versiones y la disponibilidad en los tres idiomas.
- **CF-3. Pruebas automatizadas en verde.** La suite completa pasa; cada regla de lectura, puntuación, ponderación, revisión, repetición, migración y exportación tiene pruebas que incluyen los casos límite de esta especificación, incluidos archivos malformados, errores de escritura, concurrencia y correcciones obsoletas.
- **CF-4. Pruebas desfavorables de lectura.** Existen pruebas con fotos giradas, inclinadas o degradadas, marcas débiles, dobles marcas y X junto a opción que demuestran que las dudosas quedan pendientes y las válidas se leen correctamente.
- **CF-5. Prueba integral con datos ficticios.** Un lote de extremo a extremo con varios modelos, bloques y exámenes verifica: corrección con y sin clave como incidencia, estados e incidencias separadas, revisión de respuestas y DNI, correcciones manuales inválidas, DNI repetidos dentro y fuera de bloque, plantillas sin bloque como grupo propio, recálculo sin releer, las tres ponderaciones, contenido del informe maestro y de los informes individuales, página de revisión, códigos de salida 0, 1 y 2, migración automática de una carpeta anterior, conservación de resultados ante fallos, lectura válida e inválida de respuestas correctas desde una hoja rellenada y plantillas de hasta 50 preguntas.
- **CF-6. Integridad de datos.** Las pruebas confirman que los escaneos originales no cambian, que las correcciones manuales sobreviven a volver a corregir, recalcular y migrar resultados anteriores, y que un error de configuración o escritura no altera resultados previos.
- **CF-7. Sin datos reales.** Ni el repositorio ni las pruebas contienen DNI, nombres, imágenes de alumnado real ni resultados generados con datos personales; los directorios de resultados están excluidos del control de versiones.
- **CF-8. Documentación y seguimiento.** El plan técnico y las tareas están actualizados y toda desviación respecto a esta especificación se ha resuelto actualizando primero la especificación.

## Dudas abiertas

No hay dudas abiertas pendientes: las cuestiones de la revisión QA quedaron resueltas y recogidas en los requisitos, requisitos no funcionales y casos límite anteriores.
