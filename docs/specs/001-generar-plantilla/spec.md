# Especificación 001 — Generar una plantilla de hoja de respuestas

- **Estado:** implementada
- **Funcionalidad:** `001-generar-plantilla`
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Naturaleza:** describe el QUÉ y el POR QUÉ. Las decisiones técnicas, la arquitectura y los nombres de archivos se recogen en el plan.

## Contexto y objetivo

CorrecTest corrige exámenes tipo test en papel a partir de escaneos o fotografías. Para que la corrección automática sea fiable, cada examen necesita una hoja de respuestas impresa con una estructura conocida: rejilla de opciones, casillas de DNI/NIE, marcas de identificación y datos que permitan a la corrección adaptarse a cada hoja sin configuraciones manuales.

El objetivo de esta funcionalidad es generar una plantilla nueva de hoja de respuestas en PDF, lista para imprimir y para corregir después con CorrecTest. El personal docente elige el modelo, el bloque, el número de preguntas, las opciones de respuesta, los textos opcionales, las instrucciones y, si lo desea, un logo propio de su universidad; el sistema produce la hoja con el formato institucional, el logo de la EHU por defecto o el logo indicado, y todos los elementos que la corrección necesita.

La funcionalidad genera una hoja nueva. No incluye preparar un PDF existente añadiéndole marcas o casillas de DNI/NIE, ni inicializar la carpeta de un examen, ni corregir exámenes. La corrección se especifica en la funcionalidad 002-corregir-lote, que consume las plantillas generadas por esta.

## Usuarios

| Usuario | Necesidad principal | Vía de uso |
|---|---|---|
| Personal docente | Crear hojas de respuestas nuevas para distintos modelos, bloques y configuraciones de examen. | Aplicación de escritorio y línea de órdenes. |
| Persona de apoyo a la docencia | Generar plantillas con los parámetros indicados por el responsable del examen. | Aplicación de escritorio. |
| Usuario técnico o automatización | Generar plantillas de forma repetible dentro de un flujo sin interacción. | Línea de órdenes. |
| Alumnado | Disponer de una hoja clara y fácil de rellenar. | Destinatario del documento impreso; no interactúa con la funcionalidad. |

## Historias de usuario

- **HU-1:** Como docente, quiero generar una plantilla de hoja de respuestas en PDF indicando modelo, bloque, número de ítems y opciones para tener hojas listas para imprimir.
- **HU-2:** Como docente, quiero poder generar hojas con distintos modelos y bloques para repartir versiones diferentes del mismo examen.
- **HU-3:** Como docente, quiero indicar asignatura y convocatoria para que aparezcan impresas en la hoja.
- **HU-4:** Como docente, quiero usar las instrucciones por defecto y poder cambiarlas por otras más adecuadas a mi examen.
- **HU-5:** Como docente, quiero que la hoja incluya casillas para DNI/NIE y marcas de identificación para poder corregirla después con CorrecTest sin pasos adicionales.
- **HU-6:** Como docente, quiero reutilizar las plantillas generadas para imprimir tantas copias como necesite.
- **HU-7:** Como persona de apoyo, quiero que la aplicación me avise si un valor no es válido o un texto no cabe en la hoja, sin dejar a medias un PDF engañoso.
- **HU-8:** Como usuario técnico, quiero generar plantillas sin interacción mediante la línea de órdenes y saber si ha terminado bien o con error.
- **HU-9:** Como usuario, quiero que la aplicación y la hoja generada estén disponibles en castellano, euskara e inglés y que el proceso sea local.
- **HU-10:** Como docente de otra universidad, quiero sustituir el logo de la EHU por el de mi institución en la plantilla, manteniendo el de la EHU como opción por defecto.

## Requisitos funcionales

La notación de los criterios sigue EARS en español: **[Ubicuo]** para requisitos permanentes, **[Evento]** para respuesta a un suceso, **[Estado]** mientras se mantiene una condición, **[Condicional]** para casos opcionales o condicionales, **[No deseado]** para errores o situaciones indeseadas y **[Opcional]** para funcionalidades opcionales del sistema.

### RF-1. Alcance, parámetros y salida

El sistema debe generar una plantilla nueva en PDF A4 a partir de un conjunto de parámetros validados, escribiendo el resultado en la ruta de salida indicada.

- **CA-1.1 [Ubicuo]** El sistema debe generar una hoja de respuestas nueva en un único archivo PDF de una página, en formato A4 vertical, lista para imprimir y posteriormente corregir.
- **CA-1.2 [Ubicuo]** El sistema debe aceptar como parámetros el modelo, el bloque, la cantidad de ítems, el número de opciones de respuesta, la asignatura, la fecha o convocatoria, las instrucciones de respuesta, la ruta de salida y, opcionalmente, la ruta de un logo propio.
- **CA-1.3 [Ubicuo]** El sistema debe admitir modelos de la A a la F, bloque del 1 al 4 o sin bloque, entre 1 y 50 ítems y entre 2 y 5 opciones de respuesta; la columna X para anular debe añadirse siempre y no cuenta como opción elegible.
- **CA-1.4 [Ubicuo]** Los valores por defecto deben ser: modelo A, 30 ítems, 4 opciones de respuesta (A a D), asignatura y convocatoria vacías, instrucciones por defecto y logo de la EHU. El bloque por defecto es 1 en la aplicación de escritorio y «sin bloque» en la línea de órdenes.
- **CA-1.5 [Ubicuo]** Cada operación debe generar una sola plantilla; la generación en lote de varios PDF en una misma operación no forma parte de esta funcionalidad.
- **CA-1.6 [No deseado]** Si el modelo no es una letra de A a F, el bloque no es un entero de 1 a 4 ni la opción «sin bloque», la cantidad de ítems no es un entero de 1 a 50 o el número de opciones no es un entero de 2 a 5, entonces el sistema debe mostrar un error indicando el parámetro y el rango admitido, y no generar ni modificar el archivo de salida.
- **CA-1.7 [No deseado]** Si la ruta de salida falta, está vacía o contiene solo espacios, entonces el sistema debe mostrar un error y no generar la plantilla.
- **CA-1.8 [Evento]** Cuando la ruta de salida incluye una carpeta que no existe, el sistema debe crear las carpetas necesarias y escribir la plantilla en el destino indicado.
- **CA-1.9 [Evento]** Cuando el archivo de salida ya existe, el sistema debe sobrescribirlo sin aviso ni confirmación previa, tanto desde la aplicación como desde la línea de órdenes.
- **CA-1.10 [Ubicuo]** En la aplicación de escritorio, si la ruta de salida no termina en `.pdf`, el sistema debe completarla con la extensión `.pdf`; en la línea de órdenes debe escribir exactamente en la ruta indicada, sin añadir ni sustituir la extensión.

### RF-2. Encabezado, logo y textos opcionales

El sistema debe imprimir en la cabecera de la hoja la identificación del examen y los textos opcionales solicitados, con el logo institucional de la EHU por defecto o el logo propio indicado.

- **CA-2.1 [Evento]** Al generar la plantilla, el sistema debe imprimir en la cabecera el modelo indicado y, si existe bloque, el número de bloque; cuando el bloque es «sin bloque», la cabecera no debe mostrar bloque.
- **CA-2.2 [Ubicuo]** Toda plantilla generada debe incluir el logo de la EHU en la esquina superior izquierda, salvo que se indique un logo propio; en ese caso debe incluir el logo propio en esa misma zona. El logo debe conservar su proporción y encajar en el espacio disponible sin invadir el resto de elementos.
- **CA-2.3 [Condicional]** Si se indica asignatura o fecha o convocatoria, el sistema debe recortar los espacios exteriores, convertir el texto a mayúsculas e imprimirlo debajo del modelo, primero la asignatura y después la fecha o convocatoria; los textos vacíos o con solo espacios deben considerarse no indicados y no imprimirse.
- **CA-2.4 [Condicional]** Si la línea de modelo y bloque junto con la asignatura y la convocatoria ocupan más de 5 líneas impresas tras ajustar el texto al ancho disponible, entonces el sistema debe rechazar la generación con un error indicando que el encabezado es demasiado largo y no generar la plantilla.
- **CA-2.5 [Ubicuo]** Todos los textos visibles de la hoja —título, encabezado de la sección de instrucciones, rótulos de modelo y bloque, leyenda y rótulos de la zona de DNI/NIE, rótulo de letra y cualquier texto fijo— deben existir en castellano, euskara e inglés y generarse en el idioma activo en el momento de generarse.
- **CA-2.6 [Evento]** Al cambiar el idioma en la aplicación, las plantillas que se generen después deben usar el nuevo idioma activo; las plantillas ya generadas no deben modificarse.
- **CA-2.7 [Condicional]** Si se indica un logo propio, el sistema debe aceptar únicamente archivos PNG, JPG o JPEG (sin distinguir mayúsculas), leerlos como imagen y comprobar que tienen contenido; el logo debe quedar incorporado dentro del PDF resultante. Si el archivo no existe, no se puede leer, está vacío o no es PNG/JPG/JPEG, el sistema debe mostrar un error y no generar ni modificar la plantilla.

### RF-3. Instrucciones de respuesta

El sistema debe incluir instrucciones de respuesta en la hoja, usando unas por defecto o las indicadas por la persona usuaria.

- **CA-3.1 [Ubicuo]** El sistema debe ofrecer unas instrucciones por defecto en el idioma activo que expliquen que se rellene con negro la respuesta deseada, que la segunda fila de una pregunta sirve para cambiar una respuesta ya marcada y que la columna X sirve para invalidar una respuesta marcada.
- **CA-3.2 [Evento]** Cuando se indican instrucciones personalizadas, el sistema debe interpretar cada línea como una instrucción, recortar los espacios exteriores y descartar las líneas vacías; si no queda ninguna instrucción, debe usar las instrucciones por defecto.
- **CA-3.3 [Condicional]** Si tras ajustar las instrucciones al ancho disponible ocupan más de 4 líneas impresas, entonces el sistema debe rechazar la generación con un error indicando que las instrucciones son demasiado largas y no generar la plantilla.
- **CA-3.4 [Evento]** Al imprimir, cada instrucción debe mostrarse con un indicador de viñeta al comienzo de su primera línea y el texto continuar en las líneas necesarias dentro del ancho de la hoja.
- **CA-3.5 [Evento]** En la aplicación de escritorio, el botón de restaurar instrucciones por defecto debe reemplazar el contenido del campo de instrucciones por las instrucciones por defecto del idioma activo.
- **CA-3.6 [Evento]** Al cambiar el idioma en la aplicación, si las instrucciones son todavía las por defecto sin editar deben actualizarse al nuevo idioma; si la persona las ha editado, el texto escrito debe conservarse. El resto de campos introducidos también deben conservarse.

### RF-4. Rejilla de respuestas

El sistema debe imprimir la rejilla de respuestas con la estructura necesaria para que luego pueda leerse con seguridad en la corrección.

- **CA-4.1 [Ubicuo]** El sistema debe imprimir una pregunta por cada ítem, numeradas consecutivamente desde 1 hasta la cantidad indicada.
- **CA-4.2 [Ubicuo]** Cada pregunta debe tener dos filas de casillas: una para la respuesta inicial y otra para cambiarla si ya estaba rellena.
- **CA-4.3 [Ubicuo]** Cada fila debe contener una casilla por opción de respuesta, con letras desde A hasta la última opción indicada (A-B, A-C, A-D o A-E), más una casilla X para anular.
- **CA-4.4 [Ubicuo]** El sistema debe distribuir las preguntas en columnas de como máximo 10 preguntas, repartiéndolas de la forma más equilibrada posible entre todas las columnas necesarias: hasta 10 preguntas ocupan una columna, de 11 a 20 ocupan dos, de 21 a 30 ocupan tres, de 31 a 40 ocupan cuatro y de 41 a 50 ocupan cinco.
- **CA-4.5 [Ubicuo]** En la cabecera de cada columna deben imprimirse las letras de las opciones de respuesta y la X, alineadas con sus casillas.
- **CA-4.6 [Ubicuo]** La rejilla debe ser legible y estar dispuesta de modo que la corrección pueda distinguir la marca de una opción, la segunda fila, la X y una casilla en blanco. Cuando hay cuatro o cinco columnas, la separación entre casillas y bloques debe compactarse de forma proporcional para que todas las cajas quepan dentro de A4 sin solaparse ni invadir la zona de DNI/NIE y mantengan la legibilidad.

### RF-5. Casillas de DNI/NIE

El sistema debe incluir en la hoja las casillas necesarias para que el DNI o NIE se pueda leer y comprobar en la corrección.

- **CA-5.1 [Ubicuo]** Toda plantilla generada debe incluir casillas para marcar el prefijo de NIE (X, Y o Z), ocho columnas de dígitos del 0 al 9 y las posiciones de la letra de control.
- **CA-5.2 [Ubicuo]** Las casillas de DNI/NIE deben ocupar una zona propia de la hoja, separada de la rejilla de respuestas y alineada con el resto de la plantilla para que la corrección pueda localizarlas.
- **CA-5.3 [Ubicuo]** La leyenda de la zona de DNI/NIE y sus rótulos de prefijo, dígitos y letra deben generarse en el idioma activo y existir en castellano, euskara e inglés.

### RF-6. Identificación de la hoja y compatibilidad con la corrección

El sistema debe generar hojas que la funcionalidad de corrección pueda reconocer, adaptar y leer automáticamente sin configuración adicional.

- **CA-6.1 [Ubicuo]** Toda plantilla generada debe incluir cuatro marcas de esquina que codifiquen el modelo y el bloque, de modo que la corrección pueda identificar automáticamente a qué examen corresponde cada hoja.
- **CA-6.2 [Ubicuo]** El PDF generado debe conservar de forma embebida la definición de la hoja —modelo, bloque, opciones de respuesta, número de ítems, asignatura, convocatoria e instrucciones— para que la corrección se adapte automáticamente al número de opciones y de preguntas de la plantilla.
- **CA-6.3 [Evento]** Una plantilla generada con «sin bloque» debe indicar en su cabecera que no tiene bloque y seguir siendo identificable y corregible; a efectos de agrupación en la corrección, «sin bloque» constituye un grupo propio e independiente de los bloques 1 a 4.
- **CA-6.4 [Condicional]** Si se genera una plantilla cuyas opciones de respuesta son distintas de las cuatro opciones por defecto, el documento generado debe conservar esas opciones y la corrección debe usarlas con preferencia sobre cualquier configuración global.
- **CA-6.5 [Ubicuo]** La plantilla generada no debe contener datos de alumnado; debe poder imprimirse y reutilizarse para todas las copias del examen.

### RF-7. Generación desde la aplicación de escritorio

La aplicación de escritorio debe ofrecer una pestaña para configurar y generar la plantilla, con valores por defecto y avisos claros.

- **CA-7.1 [Ubicuo]** La aplicación debe ofrecer en la pestaña de generación los campos de modelo (A-F), bloque (sin bloque o 1-4), cantidad de ítems (1-50), opciones de respuesta (2-5), asignatura, fecha o convocatoria, instrucciones, logo opcional y ruta de salida, además de las acciones de examinar ruta, elegir logo, restaurar el logo de la EHU, generar y abrir el PDF generado.
- **CA-7.2 [Ubicuo]** Al abrir la aplicación, los valores iniciales deben ser modelo A, bloque 1, 30 ítems, 4 opciones, asignatura y convocatoria vacías, instrucciones por defecto, logo de la EHU y una ruta de salida propuesta en el Escritorio.
- **CA-7.3 [Ubicuo]** La aplicación debe permitir escribir directamente la ruta de salida o elegirla mediante el diálogo del sistema, y debe ofrecer una alternativa de selector propio de la aplicación si el diálogo del sistema no estuviera disponible.
- **CA-7.4 [No deseado]** Si algún valor no es válido, la ruta está vacía, el logo no es válido, no se puede escribir el archivo o algún texto no cabe en la hoja, entonces la aplicación debe mostrar un diálogo de error con el motivo y no generar la plantilla.
- **CA-7.5 [Evento]** Cuando la generación termina correctamente, la aplicación debe mostrar una confirmación con la ruta del archivo y un resumen de modelo, bloque si existe, número de ítems y número de opciones, y debe habilitar la acción de abrir el PDF generado.
- **CA-7.6 [Evento]** Cuando la persona pulsa abrir el PDF generado, la aplicación debe abrirlo con el visor de documentos del sistema.
- **CA-7.7 [Ubicuo]** Los campos de modelo, bloque y opciones deben ofrecer únicamente valores válidos seleccionables; la cantidad de ítems debe ser editable dentro del rango permitido y rechazar cualquier valor fuera de rango o no entero.
- **CA-7.8 [Evento]** Al cambiar de idioma, la ruta o selección de logo propio debe conservarse y el texto de la interfaz debe traducirse; la acción de restaurar debe volver a seleccionar el logo de la EHU.
- **CA-7.9 [Ubicuo]** La pestaña de generación debe disponer de desplazamiento vertical para que todos sus campos y botones sean accesibles en pantallas pequeñas, manteniendo fijas la cabecera y las pestañas de la aplicación; la ventana debe abrirse con un tamaño ajustado al espacio disponible de la pantalla.
- **CA-7.10 [Ubicuo]** La cabecera de la aplicación y el diálogo «Acerca de» deben mostrar el lema exacto `Automated Multiple-Choice Exam Correction for Higher Education` en los tres idiomas de la interfaz.

### RF-8. Generación desde la línea de órdenes

El sistema debe permitir generar plantillas sin interacción desde la línea de órdenes, con parámetros equivalentes a los de la aplicación y códigos de salida inequívocos.

- **CA-8.1 [Ubicuo]** La línea de órdenes debe permitir indicar la ruta de salida y, de forma opcional, el modelo, el bloque, la cantidad de ítems, el número de opciones, la asignatura, la fecha o convocatoria, las instrucciones separadas por saltos de línea, la ruta de un logo propio y el idioma de la ejecución.
- **CA-8.2 [Ubicuo]** Los valores por defecto de la línea de órdenes deben ser modelo A, sin bloque, 30 ítems, 4 opciones, asignatura y convocatoria vacías, instrucciones por defecto, logo de la EHU y castellano como idioma; la ruta de salida debe ser obligatoria.
- **CA-8.3 [Evento]** Cuando la generación termina correctamente, la línea de órdenes debe terminar con código 0 y mostrar un mensaje que incluya la ruta creada y el resumen de modelo, bloque si existe, número de ítems y número de opciones.
- **CA-8.4 [No deseado]** Si los parámetros no son válidos, los textos no caben, falta un recurso requerido o falla la escritura, entonces la línea de órdenes debe terminar con código 1, mostrar el error y no dejar una plantilla considerada como generada.
- **CA-8.5 [Ubicuo]** La línea de órdenes no debe abrir interfaces gráficas ni requerir interacción durante la generación.
- **CA-8.6 [Evento]** Cuando se indica un idioma admitido —castellano, euskara o inglés—, la línea de órdenes debe usarlo como idioma activo de la ejecución, de modo que la hoja generada y los mensajes visibles se emitan en ese idioma.
- **CA-8.7 [No deseado]** Si el idioma indicado en la línea de órdenes no es castellano, euskara ni inglés, entonces el sistema debe mostrar un error y no generar la plantilla.
- **CA-8.8 [Condicional]** Cuando se indica la opción de logo propio en la línea de órdenes, el sistema debe usar esa imagen con las mismas reglas de formato y validación que la aplicación de escritorio; si no se indica, debe usar el logo de la EHU.

### RF-9. Validación, errores y robustez

El sistema debe detectar los errores antes de producir un resultado engañoso y comunicar con claridad qué debe corregirse.

- **CA-9.1 [No deseado]** Si el logo de la EHU por defecto no está disponible o no se puede leer, o si el logo propio indicado no existe, no se puede leer, está vacío o no es PNG/JPG/JPEG, entonces el sistema debe mostrar un error y no generar la plantilla.
- **CA-9.2 [No deseado]** Si no se puede crear la carpeta de destino o no se puede escribir el archivo por permisos, espacio u otra causa, entonces el sistema debe mostrar un error y no informar de éxito.
- **CA-9.3 [Ubicuo]** Los mensajes de validación deben identificar el campo afectado y el rango o condición admitida.
- **CA-9.4 [Condicional]** Si un parámetro no es válido y la ruta de salida ya contenía un archivo, la validación debe producirse antes de escribir y el archivo existente no debe modificarse.
- **CA-9.5 [Ubicuo]** El PDF generado debe ser autocontenido: todos los recursos visuales necesarios deben quedar incorporados en el archivo, de modo que pueda imprimirse o abrirse en otro equipo sin recursos adicionales.

## Requisitos no funcionales

- **RNF-1. Funcionamiento local y sin dependencia de red.** La generación debe funcionar sin conexión, sin cuentas y sin servicios externos; no debe usar inteligencia artificial ni enviar datos a terceros.
- **RNF-2. Privacidad.** La funcionalidad no debe solicitar ni incorporar datos personales del alumnado y no debe enviar información fuera del equipo.
- **RNF-3. Integridad y ausencia de corrupción.** La generación no debe modificar ningún archivo distinto de la ruta de salida; si falla la escritura, no debe informarse de éxito ni dejar una plantilla utilizable como si estuviera completa.
- **RNF-4. Formatos abiertos y legibilidad.** El resultado debe ser un PDF estándar legible, imprimible y utilizable con visores comunes, con texto y elementos claramente distinguibles en blanco y negro.
- **RNF-5. Fiabilidad de la lectura posterior.** La plantilla generada debe poder corregirse con la funcionalidad 002, incluidas hojas giradas, fotografiadas con perspectiva o degradadas, marcas de DNI correctas y las distintas configuraciones de opciones e ítems.
- **RNF-6. Idioma y accesibilidad de los mensajes.** Todo texto visible para el usuario —incluidos los de la interfaz, los diálogos, la línea de órdenes y todos los textos, rótulos fijos y leyendas de la hoja generada— debe existir en castellano, euskara e inglés, con castellano como idioma por defecto. En la aplicación de escritorio, el cambio de idioma debe aplicarse al momento a la interfaz y a los diálogos sin perder los datos introducidos, y las plantillas que se generen después deben usar el nuevo idioma activo; al reabrir debe iniciarse en castellano. La línea de órdenes debe permitir elegir el idioma de la ejecución —castellano, euskara o inglés—, usar castellano por defecto y emitir en ese idioma la hoja generada y los mensajes visibles. Las plantillas ya generadas no se reescriben al cambiar de idioma. Se aplica la excepción de la constitución para el lema de marca fijo en inglés.
- **RNF-7. Consistencia entre vías de uso.** Para los mismos parámetros explícitos e idioma, la aplicación de escritorio y la línea de órdenes deben producir plantillas equivalentes en contenido, estructura y capacidad de corrección, respetando las diferencias de valores por defecto y extensión descritas en esta especificación.
- **RNF-8. Claridad de errores.** Los errores deben identificar qué parámetro, texto o recurso los provoca y qué rango o condición se espera.
- **RNF-9. Compatibilidad con la corrección existente.** Las plantillas generadas deben poder cargarse en la funcionalidad de corrección sin conversiones ni ediciones manuales, y la corrección debe respetar las opciones y la estructura declaradas en la plantilla.

## Dependencias y licencias

Esta funcionalidad no introduce por sí misma una pila técnica nueva: reutiliza la pila libre y gratuita de CorrecTest declarada en el proyecto. Toda dependencia que se añada para implementar esta especificación debe ser libre y gratuita, y debe quedar anotada en esta sección con su nombre y licencia antes de incorporarse.

## Casos límite

| Caso | Comportamiento esperado | Referencia |
|---|---|---|
| Modelo fuera de A-F, bloque fuera de 1-4, ítems fuera de 1-50 u opciones fuera de 2-5 | Error indicando parámetro y rango; no se genera ni modifica la plantilla. | RF-1, RF-9 |
| Cantidad de ítems no entera o vacía en la aplicación | Error de validación; no se genera. | RF-1, RF-7 |
| Modelo en minúsculas en la línea de órdenes | Se normaliza a mayúsculas antes de validar. | RF-1, RF-8 |
| Ruta de salida vacía o solo con espacios | Error; no se genera. | RF-1, RF-7 |
| Ruta de salida sin carpeta existente | Se crean las carpetas necesarias y se escribe el PDF. | RF-1 |
| El archivo de salida ya existe | Se sobrescribe sin confirmación. | RF-1 |
| Ruta de salida sin extensión `.pdf` en la aplicación | Se añade `.pdf`. | RF-1, RF-7 |
| Ruta de salida sin extensión `.pdf` en la línea de órdenes | Se escribe exactamente en la ruta indicada. | RF-1, RF-8 |
| Solo hay un ítem | Una columna con una pregunta y sus dos filas. | RF-4 |
| Hay 10 ítems | Una columna con diez preguntas. | RF-4 |
| Hay 11, 20, 21 o 30 ítems | Se reparten en dos o tres columnas lo más equilibradas posible, sin superar 10 por columna. | RF-4 |
| Hay 31, 40, 41 o 50 ítems | Se reparten en cuatro o cinco columnas lo más equilibradas posible, sin superar 10 por columna; la geometría se compacta proporcionalmente sin solapes ni invasión de la zona de DNI/NIE y la plantilla sigue siendo legible y corregible. | RF-4, RNF-5 |
| Se indican 50 ítems con 5 opciones | Cinco columnas de 10 preguntas y seis casillas por fila (A-E y X), todas dentro de A4 y legibles. | RF-4, RNF-5 |
| Se eligen 2, 3, 4 o 5 opciones | Se imprimen las letras A-B, A-C, A-D o A-E y siempre la columna X. | RF-4 |
| Sin bloque | La cabecera no muestra bloque; la plantilla sigue siendo identificable y corregible. | RF-2, RF-6 |
| Asignatura o convocatoria vacías o con solo espacios | No se imprimen. | RF-2 |
| Asignatura o convocatoria con minúsculas | Se imprimen en mayúsculas bajo el modelo. | RF-2 |
| Asignatura y convocatoria demasiado largas para el encabezado | Error; no se genera. | RF-2 |
| Instrucciones vacías o solo con espacios | Se usan las instrucciones por defecto en el idioma activo. | RF-3 |
| Instrucciones con líneas vacías intercaladas | Se descartan las líneas vacías y se conservan las demás. | RF-3 |
| Instrucciones personalizadas demasiado largas | Error; no se genera. | RF-3, RF-7 |
| Cambio de idioma con instrucciones por defecto sin editar | Las instrucciones se traducen al nuevo idioma y el resto de datos se conserva. | RF-3, RNF-6 |
| Cambio de idioma con instrucciones editadas | Se conserva el texto editado y el resto de datos. | RF-3, RNF-6 |
| Generación de la plantilla en castellano, euskara o inglés | Todos los textos visibles, incluidos título, instrucciones, rótulos de modelo y bloque, leyenda y rótulos de DNI/NIE y letra, se emiten en el idioma activo. | RF-2, RF-5, RNF-6 |
| Línea de órdenes sin idioma indicado | Genera la hoja y emite los mensajes visibles en castellano. | RF-8, RNF-6 |
| Línea de órdenes con idioma admitido | Genera la hoja y emite los mensajes visibles en ese idioma. | RF-8, RNF-6 |
| Línea de órdenes con idioma no admitido | Error; no se genera la plantilla. | RF-8, RF-9 |
| Cambio de idioma después de generar una plantilla | La plantilla ya generada no se modifica; las siguientes usan el nuevo idioma activo. | RF-2, RNF-6 |
| Falta el logo institucional de la EHU o no se puede leer | Error; no se genera. | RF-9 |
| Se indica un logo propio PNG o JPEG válido | Se usa en lugar del logo de la EHU, con proporción conservada, y queda incorporado al PDF. | RF-2 |
| Se indica un logo propio inexistente, corrupto, vacío, SVG u otro formato no admitido | Error indicando el motivo; no se genera ni modifica la plantilla. | RF-2, RF-8, RF-9 |
| Se genera con logo propio y se cambia de idioma o se restaura la EHU | El cambio de idioma conserva la selección; restaurar vuelve al logo de la EHU por defecto. | RF-7 |
| La carpeta de salida no tiene permisos o falla la escritura | Error; no se informa de éxito. | RF-9, RNF-3 |
| Generación desde la aplicación con acierto | Confirmación con ruta y resumen; se habilita abrir el PDF generado. | RF-7 |
| Generación desde la línea de órdenes con acierto | Código 0 y resumen por salida estándar. | RF-8 |
| Generación con error desde la línea de órdenes | Código 1 y error por salida de errores. | RF-8 |
| La plantilla generada se intenta corregir con 2 a 5 opciones | La corrección usa las opciones impresas en la plantilla y no las globales. | RF-6, RNF-9 |
| Impresión de varias copias de la misma plantilla | Se puede reutilizar el mismo PDF para todas las copias. | RF-6 |

## Fuera de alcance

- Preparar un PDF existente añadiéndole marcas de esquina, casillas de DNI/NIE u otros elementos.
- Inicializar la carpeta de un examen o crear su configuración a partir de una plantilla.
- Corregir exámenes, calcular notas o generar informes; pertenece a la funcionalidad 002-corregir-lote.
- Generar varios PDF distintos en una sola operación.
- Editar un PDF ya generado o permitir cambiar su contenido después de crearlo.
- Usar logos en formato SVG, editar colores o tipografías de la hoja, o cambiar el logo incrustado en el ejecutable o el instalador; el logo EHU sigue siendo el valor por defecto.
- Tamaños de papel distintos de A4 vertical u hojas de varias páginas.
- Generar claves de respuestas, plantillas de corrección o material de examen distinto de la hoja de respuestas.
- Formatos de salida distintos de PDF.
- Servicios en red, nube, cuentas de usuario, telemetría o inteligencia artificial.
- Imprimir directamente en una impresora desde la aplicación; la aplicación abre el PDF generado para que la persona lo imprima.

## Criterios de finalización

- **CF-1. Cobertura funcional.** Los requisitos RF-1 a RF-9 y sus criterios de aceptación están implementados y son trazables a tareas y pruebas.
- **CF-2. Cobertura no funcional.** Los requisitos RNF-1 a RNF-9 están verificados, en particular el funcionamiento sin red, la privacidad, la disponibilidad en los tres idiomas —incluidos los textos visibles de la plantilla y la opción de idioma de la línea de órdenes— y la equivalencia entre vías con los mismos parámetros.
- **CF-3. Pruebas automatizadas en verde.** La suite completa pasa; cada regla de validación, distribución, instrucciones, textos opcionales, logo por defecto o propio, errores y códigos de salida tiene pruebas que incluyen los casos límite de esta especificación.
- **CF-4. Plantilla corregible.** Existen pruebas que generan plantillas con distintos modelos, bloques, números de ítems y opciones, incluidas «sin bloque», y comprueban que se cargan y se leen correctamente con la funcionalidad de corrección, también en condiciones desfavorables de rotación o degradación. Las pruebas comprueban además que, en cada uno de los tres idiomas, todos los textos visibles de la plantilla —incluidos los rótulos fijos y las leyendas— se emiten en ese idioma, y que las plantillas de hasta 50 ítems se generan y corrigen correctamente.
- **CF-5. Prueba integral por ambas vías.** Un lote de pruebas genera plantillas desde la aplicación y desde la línea de órdenes, verifica los valores por defecto de cada vía, la opción de idioma de la línea de órdenes y su valor por defecto, la confirmación o salida, la apertura del PDF en la aplicación y los códigos de salida 0 y 1.
- **CF-6. Integridad y errores.** Las pruebas confirman que los parámetros inválidos no generan ni modifican la salida, que el archivo existente se sobrescribe cuando la entrada es válida y que los fallos de recursos o escritura se comunican sin informar de éxito.
- **CF-7. Sin datos reales.** Ni el repositorio ni las pruebas contienen DNI, nombres o imágenes de alumnado real.
- **CF-8. Documentación y seguimiento.** El plan técnico y las tareas están actualizados y toda desviación respecto a esta especificación se ha resuelto actualizando primero la especificación.

## Dudas abiertas

No hay dudas abiertas pendientes. El alcance y las diferencias entre vías de uso quedaron confirmados con la persona responsable y se recogen en los requisitos y casos límite anteriores.
