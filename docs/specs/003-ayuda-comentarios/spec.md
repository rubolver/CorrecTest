# Especificación 003 — Ayuda y comentarios

- **Estado:** implementada
- **Funcionalidad:** `003-ayuda-comentarios`
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Naturaleza:** describe el QUÉ y el POR QUÉ. Las decisiones técnicas, la arquitectura y los nombres de archivos se recogerán en el plan.

## Contexto y objetivo

CorrecTest necesita un cauce sencillo para que las personas que lo usan puedan comunicar problemas y proponer mejoras sin salir de la aplicación. La pestaña «Ayuda y comentarios» centraliza esa comunicación y ofrece información de diagnóstico útil para el personal responsable del proyecto, sin convertir a CorrecTest en una aplicación conectada ni hacer que envíe datos por su cuenta.

La funcionalidad respeta el principio 1 de la constitución: el programa no se conecta por sí mismo a internet; solo abre un enlace en el navegador cuando la persona usuaria lo pide expresamente. El diagnóstico se muestra siempre antes de copiarlo o enviarlo y nunca incluye datos personales del alumnado.

## Decisiones de producto confirmadas

- **Canal:** Google Forms, alojado en una cuenta propia del proyecto. La aplicación no crea formularios ni envía respuestas; solo abre sus enlaces en el navegador cuando la persona usuaria pulsa la acción correspondiente.
- **Formularios:** dos formularios de Google Forms distintos, uno para informar de problemas y otro para sugerir mejoras, ambos en castellano. La pestaña se muestra en el idioma activo de la aplicación, pero los formularios externos están en castellano.
- **URLs configuradas:**
  - Informar de un problema: <https://docs.google.com/forms/d/e/1FAIpQLSfHYKVoF9sYplj-dAGNpHDXcugCD20VJ3lp12Yfp7ZHRx_QKw/viewform>
  - Sugerir una mejora: <https://docs.google.com/forms/d/e/1FAIpQLSeBbt3iyAhOmtImXmSU9widoFybr1kcfk8OySPzl987H5vpRw/viewform>
- **Datos personales:** no se solicita ningún dato personal. Los formularios se configuran sin recogida automática de correo y la pestaña muestra un aviso breve de protección de datos.
- **Compromiso de respuesta:** no se promete un plazo ni respuesta individual; se indica que las incidencias y sugerencias se revisan según disponibilidad.
- **Novedades:** el texto de novedades está incluido en el programa y se actualiza únicamente al publicar una nueva versión. La aplicación no comprueba actualizaciones ni descarga contenido. El texto inicial aprobado se recoge en RF-7 y debe existir en castellano, euskera e inglés.

## Usuarios

| Usuario | Necesidad principal | Vía de uso |
|---|---|---|
| Personal docente y persona de apoyo | Comunicar un problema o sugerir una mejora y aportar contexto técnico sin compartir datos personales. | Aplicación de escritorio, pestaña «Ayuda y comentarios». |
| Persona responsable del proyecto | Recibir informes comprensibles y con diagnóstico útil, sin ruido ni datos del alumnado. | Formularios externos configurados por el proyecto. |
| Usuario técnico o automatización | No necesita una orden específica; la ayuda y los comentarios son una función de escritorio. | No aplica en esta funcionalidad. |

## Historias de usuario

- **HU-1:** Como docente, quiero disponer de una pestaña de ayuda para informar de un problema o sugerir una mejora sin buscar un correo ni salir de la aplicación.
- **HU-2:** Como docente, quiero ver y copiar un diagnóstico técnico claro para pegarlo en el formulario, sabiendo que no contiene datos personales ni nombres de usuario.
- **HU-3:** Como docente, quiero que la aplicación no envíe nada automáticamente y poder revisar el texto antes de compartirlo.
- **HU-4:** Como docente, quiero que la pestaña siga siendo útil si no tengo internet o si mi navegador no se abre, mostrándome el enlace para copiarlo.
- **HU-5:** Como docente, quiero consultar las novedades y próximas funcionalidades incluidas en esta versión, sin que la aplicación se conecte para buscarlas.
- **HU-6:** Como persona usuaria de euskera o inglés, quiero que todos los textos de la pestaña estén en mi idioma.
- **HU-7:** Como persona responsable, quiero que la versión mostrada en el diagnóstico coincida siempre con la versión real publicada.

## Requisitos funcionales

La notación de los criterios sigue EARS en español: **[Ubicuo]** para requisitos permanentes, **[Evento]** para respuesta a un suceso, **[Estado]** mientras se mantiene una condición, **[Condicional]** para casos opcionales o condicionales y **[No deseado]** para errores o situaciones indeseadas.

### RF-1. Pestaña «Ayuda y comentarios»

El sistema debe ofrecer una pestaña específica de ayuda y comentarios integrada en la aplicación de escritorio.

- **CA-1.1 [Ubicuo]** La aplicación de escritorio debe mostrar una pestaña denominada «Ayuda y comentarios», accesible junto a las pestañas existentes, sin cambiar el funcionamiento de estas.
- **CA-1.2 [Ubicuo]** La pestaña debe incluir, como mínimo: acciones para informar de un problema y sugerir una mejora, información de diagnóstico visible y una acción para copiarla, el aviso de protección de datos y compromiso de respuesta, y la sección de novedades.
- **CA-1.3 [Ubicuo]** Al abrir la aplicación, al abrir la pestaña o al cambiar de idioma no se debe abrir el navegador ni realizar ninguna conexión de red; las aperturas de enlaces solo deben producirse por una acción explícita de la persona usuaria.
- **CA-1.4 [Ubicuo]** La pestaña debe ser usable sin conexión a internet: el diagnóstico se puede ver y copiar localmente y los enlaces se pueden mostrar y copiar sin acceder a ellos.
- **CA-1.5 [Ubicuo]** La sección de novedades debe ser el primer bloque visible de la pestaña; a continuación deben aparecer, en este orden, las acciones de incidencia y sugerencia, el aviso de protección de datos y compromiso de respuesta, y la información de diagnóstico.

### RF-2. Informar de un problema y sugerir una mejora

El sistema debe facilitar el acceso a los formularios externos de incidencias y sugerencias sin enviar datos por sí mismo.

- **CA-2.1 [Evento]** Cuando la persona usuaria pulsa «Informar de un problema», el sistema debe abrir en el navegador predeterminado el formulario de Google Forms configurado para incidencias; cuando pulsa «Sugerir una mejora», debe abrir el formulario configurado para sugerencias. Ambos formularios están alojados en una cuenta propia del proyecto y están en castellano.
- **CA-2.2 [Ubicuo]** La aplicación no debe enviar respuestas, telemetría ni el diagnóstico al formulario ni a ningún otro destino; la persona usuaria envía el formulario manualmente en el navegador y pega allí el diagnóstico si lo desea.
- **CA-2.3 [Ubicuo]** El enlace de cada formulario debe estar disponible para copiarlo en la propia pestaña, sin depender de que el navegador se abra correctamente.
- **CA-2.4 [No deseado]** Si la apertura del navegador falla porque el sistema devuelve error, devuelve falso o no hay navegador disponible, la pestaña debe mostrar un aviso claro y el enlace del formulario en un campo seleccionable con una acción para copiarlo.

### RF-3. Texto exacto del diagnóstico

El sistema debe generar un diagnóstico técnico breve, legible y copiable, con un formato exacto y predecible.

- **CA-3.1 [Ubicuo]** El texto de diagnóstico debe tener exactamente estas seis líneas, en este orden, con los valores indicados y sin cabecera ni pie adicionales:

```text
Versión de CorrecTest: {version}
Sistema operativo: {os}
Versión de Python: {python}
Idioma: {language}
Orden ejecutada: {command}
Mensaje de error: {error}
```

- **CA-3.2 [Ubicuo]** Los valores deben cumplir estas reglas:
  - `{version}` es la versión de CorrecTest mostrada por la aplicación, por ejemplo `0.1.0`.
  - `{os}` es el nombre y la versión del sistema operativo, sin nombre de equipo ni de usuario, por ejemplo `Windows 11 (10.0.26100)`.
  - `{python}` es la versión de Python en formato `X.Y.Z`, por ejemplo `3.13.18`.
  - `{language}` es el nombre del idioma activo y su código, por ejemplo `Castellano (es)`, `Euskara (eu)` o `English (en)`.
  - `{command}` es la orden ejecutada disponible en el contexto; si no hay ninguna, el texto traducido de «No disponible».
  - `{error}` es el mensaje de error disponible en el contexto; si no hay ninguno, el texto traducido de «No disponible».
- **CA-3.3 [Ubicuo]** Los valores `{command}` y `{error}` deben recortarse en sus extremos y sus saltos de línea internos deben sustituirse por espacios para que cada campo ocupe una sola línea. Si quedan vacíos tras el recorte, se muestra el texto traducido de «No disponible».
- **CA-3.4 [Ubicuo]** En euskera e inglés deben existir traducciones equivalentes de las etiquetas de las seis líneas y del texto «No disponible», manteniendo el mismo orden de campos y el mismo formato de valores.
- **CA-3.5 [Evento]** La pestaña debe mostrar el texto completo del diagnóstico en un área seleccionable y de solo lectura, y ofrecer una acción «Copiar diagnóstico» que copie exactamente ese texto al portapapeles solo cuando la persona usuaria la pulse. El texto debe ser visible antes de copiarlo o enviarlo.
- **CA-3.6 [Ubicuo]** El diagnóstico debe generarse en el núcleo de la aplicación, sin depender de tkinter ni de la interfaz, y debe poder obtenerse y probarse sin abrir ventanas.

### RF-4. Datos prohibidos y sanitización del diagnóstico

El sistema debe garantizar que el diagnóstico nunca exponga datos personales ni información sensible del alumnado.

- **CA-4.1 [Ubicuo]** El diagnóstico nunca debe incluir imágenes, DNI/NIE, notas, nombres de archivos de alumnado ni contenido de las carpetas `resultados/` o `.correctest/`. El generador no debe leer imágenes, resultados ni archivos de alumnado para construirlo.
- **CA-4.2 [Ubicuo]** Cualquier valor del diagnóstico que contenga un patrón de DNI o NIE debe sustituirlo por el texto traducido de `[dato personal oculto]`. Se consideran patrones prohibidos, sin distinguir mayúsculas, las secuencias de ocho dígitos con o sin letra final y las secuencias con prefijo X, Y o Z seguidas de siete dígitos y una letra.
- **CA-4.3 [Ubicuo]** Las rutas que aparezcan en el diagnóstico deben sanitizarse así:
  - la carpeta personal del usuario actual se sustituye por `~`;
  - cualquier segmento de usuario en rutas con forma `C:\Users\<usuario>\...`, `/home/<usuario>/...` o `/Users/<usuario>/...` se sustituye por `<usuario>`;
  - en `{command}` y `{error}`, todo nombre de archivo se sustituye por `<archivo>`;
  - cualquier ruta situada dentro de `resultados/` o `.correctest/` se sustituye por `<carpeta de resultados>` o `<carpeta interna>`, respectivamente.
- **CA-4.4 [Ubicuo]** La sanitización debe aplicarse a todos los valores del diagnóstico, incluidos `{command}` y `{error}`, antes de mostrar o copiar el texto; los textos sustitutos deben existir en castellano, euskera e inglés.
- **CA-4.5 [Ubicuo]** El diagnóstico no debe guardarse en archivos, no debe incorporarse a `resultados/` ni a `.correctest/` y no debe incluirse en informes de corrección.

### RF-5. Comportamiento local, navegador y fallback

El sistema debe respetar la ausencia de red propia y ofrecer una alternativa cuando el navegador no esté disponible.

- **CA-5.1 [Ubicuo]** La aplicación no debe realizar por sí misma peticiones HTTP, comprobaciones de conectividad, descargas ni llamadas a servicios externos; no debe usar inteligencia artificial ni telemetría.
- **CA-5.2 [Evento]** La única interacción externa de esta funcionalidad es abrir en el navegador predeterminado el enlace del formulario elegido, y solo después de una pulsación explícita de la persona usuaria.
- **CA-5.3 [No deseado]** Si no hay internet, la persona usuaria no puede abrir el formulario desde la aplicación, pero la pestaña mantiene el enlace visible y copiable; la aplicación no intenta detectar la conectividad por su cuenta.
- **CA-5.4 [No deseado]** Si la apertura del navegador falla, se muestra el aviso indicado en CA-2.4 y se ofrece el enlace en un campo seleccionable y una acción para copiarlo.
- **CA-5.5 [Evento]** La acción «Copiar diagnóstico» debe funcionar sin conexión y no debe realizar ninguna petición de red.

### RF-6. Aviso de protección de datos y compromiso de respuesta

La pestaña debe informar de forma clara sobre qué datos se comparten y qué compromiso existe.

- **CA-6.1 [Ubicuo]** La pestaña debe mostrar el siguiente aviso de protección de datos, traducido a castellano, euskera e inglés: «No incluyas datos personales (nombres, DNI/NIE, notas, imágenes ni archivos de alumnado). El envío se realiza a través de Google Forms, un servicio externo del proyecto.»
- **CA-6.2 [Ubicuo]** La pestaña debe mostrar el siguiente compromiso de respuesta, traducido a castellano, euskera e inglés: «Las incidencias y sugerencias se revisan según disponibilidad; no se garantiza respuesta individual ni un plazo concreto.»
- **CA-6.3 [Ubicuo]** La aplicación no debe solicitar nombres, correos electrónicos, teléfonos ni cuentas para usar la pestaña, y los formularios externos deben configurarse sin recogida automática de correo.

### RF-7. Sección de novedades

El sistema debe mostrar en la pestaña las novedades de la versión y el anuncio de próximas funcionalidades incluidos en el propio programa.

- **CA-7.1 [Ubicuo]** La pestaña debe incluir una sección titulada «Novedades» (traducida a euskera e inglés) en el idioma activo, estructurada en dos bloques: las novedades de la versión actual encabezadas por «Versión {version}» y un apartado «Próximamente» con un anuncio de evolución e invitación a sugerir mejoras a través de la pestaña.
- **CA-7.2 [Ubicuo]** El contenido de novedades debe estar incluido en el programa y actualizarse únicamente al publicar una nueva versión; la aplicación no debe comprobar actualizaciones, descargar textos ni leer novedades desde internet o desde un archivo externo.
- **CA-7.3 [Ubicuo]** Si la lista de novedades de la versión está vacía, la sección debe mostrar un texto traducido indicando que no hay novedades anunciadas, sin eliminar el apartado «Próximamente».
- **CA-7.4 [Evento]** Al cambiar el idioma de la aplicación, la sección de novedades debe mostrar el texto correspondiente al nuevo idioma activo.
- **CA-7.5 [Ubicuo]** El contenido inicial de la sección es el siguiente. El marcador `{version}` debe conservarse en las traducciones y sustituirse al mostrarse por la versión real de la aplicación desde la fuente única de versión; las versiones en euskera e inglés deben ser traducciones equivalentes:

```text
Novedades
Versión {version}

- Corrige lotes de exámenes tipo test a partir de fotos o PDF escaneados.
- Genera hojas de respuestas listas para imprimir, con identificación de modelo y bloque y casillas para DNI/NIE.
- Señala las respuestas dudosas para que las revises, en lugar de adivinarlas.
- Todo funciona en tu ordenador: el programa no envía por sí mismo imágenes ni datos.

Próximamente
CorrecTest seguirá creciendo con nuevas funcionalidades. Lo que llegue primero dependerá de lo que necesites: cuéntanos qué echas en falta desde esta pestaña.
```

### RF-8. Integración, cambio de idioma y no regresión

El sistema debe integrar la pestaña en la aplicación existente sin afectar al resto de funciones.

- **CA-8.1 [Ubicuo]** La pestaña «Ayuda y comentarios» debe convivir con las pestañas existentes y respetar la barra de desplazamiento vertical y la ventana adaptativa ya disponibles.
- **CA-8.2 [Evento]** Al cambiar de idioma en la aplicación, todos los textos nuevos de la pestaña, el aviso, el compromiso, las novedades y las etiquetas del diagnóstico deben actualizarse al nuevo idioma activo sin perder el estado de las demás pestañas.
- **CA-8.3 [Ubicuo]** El resto de funcionalidades de generación, corrección, revisión y recálculo no deben verse alteradas por la nueva pestaña.

## Requisitos no funcionales

- **RNF-1. Funcionamiento local y sin dependencias nuevas.** La funcionalidad debe resolverse con la biblioteca estándar y los recursos ya existentes; no debe añadir dependencias ni usar servicios externos integrados. La única salida es abrir un enlace en el navegador bajo una acción explícita.
- **RNF-2. Privacidad y minimización.** El diagnóstico solo debe contener los seis campos definidos y nunca imágenes, DNI/NIE, notas, nombres de archivos de alumnado ni contenido de `resultados/` o `.correctest/`. La pestaña no debe guardar el diagnóstico ni los comentarios en disco.
- **RNF-3. Idioma y catálogo único.** Todo texto visible nuevo —pestaña, botones, avisos, compromiso, novedades, etiquetas del diagnóstico, sustitutos de sanitización y mensajes de error— debe existir en castellano, euskera e inglés y pasar por el catálogo de i18n de la aplicación. Se mantiene la excepción de marca del lema fijo en inglés de la constitución.
- **RNF-4. Núcleo independiente de la interfaz.** El generador del diagnóstico debe vivir en el núcleo y poder importarse y ejecutarse sin tkinter; la interfaz solo debe solicitar el texto, mostrarlo, copiarlo y abrir enlaces.
- **RNF-5. Versión consistente.** La versión que muestra el diagnóstico debe coincidir con la versión real de la aplicación y proceder de una única fuente de verdad; no debe haber dos cifras de versión mantenidas por separado.
- **RNF-6. Compatibilidad y no regresión.** La nueva funcionalidad no debe cambiar los formatos externos, los estados guardados, los códigos de salida ni el comportamiento de corrección de las specs 001 y 002.

## Casos límite

| Caso | Comportamiento esperado | Referencia |
|---|---|---|
| Se abre la pestaña «Ayuda y comentarios» | Se muestran las secciones y el diagnóstico local; no se abre el navegador ni se hace ninguna petición de red. | RF-1, RF-5 |
| La persona pulsa «Informar de un problema» o «Sugerir una mejora» con navegador disponible | Se abre el formulario correspondiente en el navegador predeterminado; la aplicación no envía datos por su cuenta. | RF-2, RF-5 |
| El navegador no se puede abrir o devuelve error | Se muestra un aviso claro y el enlace queda visible, seleccionable y copiable. | RF-2, RF-5 |
| No hay conexión a internet | La aplicación no intenta conectarse ni detectar la red; el diagnóstico se ve y se copia y el enlace permanece visible para copiarlo y abrirlo cuando haya conexión. | RF-2, RF-5 |
| El comando o el error contienen un DNI/NIE ficticio o real | El patrón se sustituye por `[dato personal oculto]` antes de mostrar o copiar el diagnóstico. | RF-4 |
| El comando o el error contienen una ruta con nombre de usuario | La carpeta personal se sustituye por `~` y cualquier segmento de usuario por `<usuario>`; no aparece ningún nombre de usuario. | RF-4 |
| El comando o el error contienen nombres de archivos de alumnado o rutas de `resultados/` o `.correctest/` | Los nombres de archivo se sustituyen por `<archivo>` y las rutas internas por `<carpeta de resultados>` o `<carpeta interna>`. | RF-4 |
| El diagnóstico se genera sin comando o sin error disponible | Los campos correspondientes muestran el texto traducido de «No disponible». | RF-3 |
| El comando o el error tienen varias líneas | Los saltos de línea internos se convierten en espacios y cada campo ocupa una sola línea. | RF-3 |
| Se cambia el idioma con la pestaña abierta | Se actualizan etiquetas, avisos, novedades y etiquetas del diagnóstico al nuevo idioma; el estado de las demás pestañas se conserva. | RF-8, RNF-3 |
| No hay novedades anunciadas | La sección muestra el mensaje traducido de que no hay novedades. | RF-7 |
| Se pulsa «Copiar diagnóstico» sin conexión | Se copia el texto exacto al portapapeles sin tráfico de red. | RF-3, RF-5 |
| Se pulsa «Copiar diagnóstico» repetidamente | Se copia siempre el mismo texto generado para el contexto actual, sin duplicarlo ni modificarlo. | RF-3 |

## Criterios de finalización

- **CF-1. Cobertura funcional.** Los requisitos RF-1 a RF-8 y sus criterios de aceptación están implementados y son trazables a tareas y pruebas.
- **CF-2. Cobertura no funcional.** Los requisitos RNF-1 a RNF-6 están verificados, en particular la ausencia de red propia, la ausencia de datos personales en el diagnóstico, la independencia del núcleo respecto a tkinter y la disponibilidad en los tres idiomas.
- **CF-3. Pruebas automatizadas en verde.** La suite completa pasa; las pruebas de aceptación mínimas de la sección siguiente están incluidos y no hay regresiones en las funcionalidades existentes.
- **CF-4. Documentación y trazabilidad.** `tasks.md` está actualizado y cada requisito tiene al menos una tarea y una prueba asociadas.
- **CF-5. Sin datos reales.** Las pruebas usan únicamente datos ficticios, DNI/NIE inventados y rutas de ejemplo sin usuarios reales.

## Pruebas de aceptación mínimas

| ID | Prueba obligatoria | Criterio de aceptación |
|---|---|---|
| **PA-1** | Diagnóstico sin datos personales | Con valores de ejemplo que incluyan DNI/NIE ficticios (`12345678Z`, `X1234567L`, ocho dígitos sin letra) y rutas con nombre de usuario (`C:\Users\Ana\Documentos\...`, `/home/ana/...`), el texto generado no contiene ningún patrón de DNI/NIE ni rutas con nombre de usuario; las coincidencias se sustituyen por los textos sanitizados definidos en RF-4. |
| **PA-2** | Fallback de apertura del navegador | Simulando que la apertura del navegador devuelve falso o lanza una excepción, la pestaña muestra el aviso correspondiente y el enlace del formulario queda visible y copiable; no se pierde el texto del enlace. |
| **PA-3** | Traducción completa | Todas las claves nuevas de i18n —pestaña, botones, avisos, compromiso, novedades, etiquetas del diagnóstico y sustitutos de sanitización— tienen texto no vacío en castellano, euskera e inglés. |
| **PA-4** | Núcleo sin tkinter | El módulo del núcleo que genera el diagnóstico se importa y ejecuta en un entorno sin tkinter (o con tkinter bloqueado en la prueba); ninguna prueba del generador abre ventanas ni importa tkinter. |
| **PA-5** | Formato exacto y valores por defecto | El diagnóstico tiene exactamente las seis líneas y el orden definidos en CA-3.1; con valores conocidos de versión, sistema, Python, idioma, comando y error produce el texto exacto esperado, y sin comando/error usa «No disponible» traducido. |
| **PA-6** | Versión coherente | La versión del diagnóstico y la versión mostrada por la aplicación proceden de la misma fuente única y coinciden. |
| **PA-7** | Novedades locales y sin red | La sección de novedades muestra el texto incluido en el programa en el idioma activo y no realiza ninguna petición, comprobación ni descarga al abrirse o cambiar de idioma. |

## Fuera de alcance

- Crear, configurar o alojar los formularios de Google Forms desde la aplicación; los formularios y sus URL se gestionan fuera del programa en la cuenta propia del proyecto.
- Recoger, almacenar, notificar o responder respuestas dentro de la aplicación; las respuestas se consultan en Google Forms.
- Enviar automáticamente diagnósticos, informes de errores, capturas, imágenes o telemetría.
- Adjuntar archivos, capturas o imágenes a los formularios desde la aplicación.
- Comprobar actualizaciones, descargar novedades o consultar el estado de los formularios por internet.
- Añadir una orden de línea de órdenes para abrir la pestaña de ayuda; la funcionalidad es de escritorio.
- Añadir autenticación, cuentas propias, correo electrónico integrado o chat.
- Recoger datos personales o mostrar un formulario de consentimiento con base jurídica detallada; solo se incluye el aviso breve de protección de datos confirmado.

## Dudas abiertas

Ninguna.
