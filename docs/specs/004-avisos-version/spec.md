# Especificación 004 — Aviso de versiones publicadas

- **Estado:** implementada
- **Funcionalidad:** `004-avisos-version`
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Naturaleza:** describe el QUÉ y el POR QUÉ. Las decisiones técnicas, la arquitectura y los nombres de archivos se recogerán en el plan.

## Contexto y objetivo

CorrecTest publica sus nuevas versiones en GitHub, con su nota de versión y sus ejecutables. La pestaña «Ayuda y comentarios» incluye una sección «Novedades» con el texto incorporado en el propio programa, que solo cambia al publicar una nueva versión, y un enlace visible para que la persona usuaria pueda abrir en su navegador la página de versiones publicadas cuando lo pida. La aplicación no comprueba actualizaciones, no consulta la última versión, no descarga ni instala nada y no cambia el principio 1 de la constitución: sigue sin conectarse a internet por su cuenta y solo abre un enlace externo tras una acción expresa.

## Relación con otras especificaciones

- **Forma parte de la pestaña de 003-ayuda-comentarios:** la acción «Ver versiones publicadas en GitHub» se sitúa al final de la sección «Novedades» de esa pestaña, cuyos demás requisitos y alcance se mantienen.
- **Independiente de 001 y 002:** la generación de plantillas y la corrección del lote no dependen de esta especificación.

## Decisiones de producto confirmadas

- **Alcance mínimo:** el aviso consiste en una acción visible que abre la página de versiones publicadas del repositorio del proyecto en GitHub, en el navegador predeterminado, solo cuando la persona usuaria la pulsa.
- **Sin comprobación:** la aplicación no consulta la última versión ni lee notas desde internet. El aviso no dice «hay una versión nueva» ni compara versiones.
- **Repositorio público:** el repositorio del proyecto será público al publicar la primera versión; la página de versiones publicadas estará accesible sin cuenta ni sesión.
- **Sin lista de correo propia:** los avisos por correo se cubren con la suscripción a las versiones desde GitHub o con un lector de feed; el proyecto no recoge direcciones de correo para esto.
- **Ubicación:** la acción vive al final de la sección «Novedades», justo después del texto de «Próximamente» y antes de las acciones de incidencia y sugerencia; «Novedades» continúa siendo el primer bloque visible de la pestaña.
- **Texto de la acción:** «Ver versiones publicadas en GitHub», con traducción equivalente en euskera e inglés.
- **Enlace solo si falla la apertura:** la dirección de la página de versiones no se muestra de forma permanente; se muestra junto con el aviso únicamente cuando falla la apertura del navegador. Si una pulsación posterior consigue abrirlo, el aviso y la dirección se ocultan.

## Usuarios

| Usuario | Necesidad principal | Vía de uso |
|---|---|---|
| Personal docente y persona de apoyo | Consultar desde la aplicación si hay versiones publicadas y acceder a sus notas y descargas. | Aplicación de escritorio, pestaña «Ayuda y comentarios». |
| Persona responsable del proyecto | Publicar las versiones en un único lugar y no convertir la aplicación en una app conectada. | Página de versiones publicadas en GitHub; política de versiones del proyecto. |
| Usuario técnico o automatización | No necesita una orden específica; el acceso es una función de escritorio. | No aplica en esta funcionalidad. |

## Historias de usuario

- **HU-1:** Como docente, quiero abrir desde la pestaña de ayuda la página donde se publican las versiones para ver las novedades y descargar la que me interese, sin buscar la dirección a mano.
- **HU-2:** Como docente, quiero que si mi navegador no se abre pueda copiar el enlace para abrirlo yo mismo más tarde.
- **HU-3:** Como docente, quiero que abrir la pestaña o cambiar el idioma no abra ventanas ni haga conexiones por sí solo.
- **HU-4:** Como persona usuaria de euskera o inglés, quiero que la acción esté en mi idioma.
- **HU-5:** Como persona responsable, quiero que esta acción no convierta a la aplicación en una app que comprueba actualizaciones ni descarga contenido.

## Requisitos funcionales

La notación de los criterios sigue EARS en español: **[Ubicuo]** para requisitos permanentes, **[Evento]** para respuesta a un suceso, **[Estado]** mientras se mantiene una condición, **[Condicional]** para casos opcionales o condicionales y **[No deseado]** para errores o situaciones indeseadas.

### RF-1. Acción para ver las versiones publicadas

El sistema debe ofrecer en la pestaña «Ayuda y comentarios» una acción visible para abrir la página de versiones publicadas del proyecto.

- **CA-1.1 [Ubicuo]** La pestaña debe incluir, al final de la sección «Novedades», una acción denominada «Ver versiones publicadas en GitHub», traducida al euskera y al inglés.
- **CA-1.2 [Evento]** Cuando la persona usuaria pulsa la acción, el sistema debe abrir en el navegador predeterminado la página de versiones publicadas del proyecto, cuya dirección es `https://github.com/rubolver/CorrecTest/releases`.
- **CA-1.3 [Ubicuo]** La aplicación no debe consultar la última versión, leer notas de versión desde internet, comparar versiones ni mostrar mensajes del tipo «hay una versión nueva» o «estás al día».
- **CA-1.4 [Ubicuo]** La acción debe estar disponible y usable sin conexión a internet; si no hay conexión, la aplicación no intenta detectarla ni impedir la acción.
- **CA-1.5 [Ubicuo]** El sistema no debe descargar, descomprimir, verificar ni instalar ningún archivo a partir de esta acción.
- **CA-1.6 [Ubicuo]** La acción debe situarse justo después del texto de «Próximamente» y antes de las acciones de incidencia y sugerencia.

### RF-2. Apertura solo bajo acción expresa y comportamiento sin navegador

El sistema debe abrir el navegador únicamente cuando la persona usuaria pulsa la acción, y ofrecer alternativa si la apertura falla.

- **CA-2.1 [Ubicuo]** Al abrir la aplicación, abrir la pestaña «Ayuda y comentarios» o cambiar el idioma, el sistema no debe abrir el navegador ni realizar ninguna conexión de red.
- **CA-2.2 [Evento]** Cada vez que la persona usuaria pulsa la acción, el sistema debe intentar abrir la página de versiones publicadas en el navegador predeterminado.
- **CA-2.3 [No deseado]** Si la apertura del navegador falla porque el sistema devuelve error, devuelve falso o no hay navegador disponible, la pestaña debe mostrar un aviso claro y la dirección de la página de versiones en un campo seleccionable con una acción para copiarla.
- **CA-2.4 [Ubicuo]** La dirección de la página de versiones no debe mostrarse en la pestaña mientras no se haya producido un fallo de apertura del navegador.
- **CA-2.5 [Evento]** Cuando, tras un fallo de apertura, una pulsación posterior de la acción abra el navegador correctamente, el sistema debe ocultar el aviso y la dirección de la página de versiones.
- **CA-2.6 [Ubicuo]** La aplicación no debe enviar a GitHub ni a ningún otro destino datos del alumnado, del equipo, del diagnóstico ni de la corrección; la única comunicación es la que hace el navegador de la persona usuaria al abrir la dirección.

### RF-3. Idioma e integración sin regresiones

El sistema debe integrar la acción en los tres idiomas y sin alterar el resto de la pestaña ni de la aplicación.

- **CA-3.1 [Ubicuo]** Todos los textos visibles nuevos —acción, aviso de fallo y texto de la acción de copiar— deben existir en castellano, euskera e inglés, en el catálogo de textos de la aplicación, y actualizarse al cambiar el idioma activo sin perder el estado de las demás pestañas.
- **CA-3.2 [Ubicuo]** El orden, contenido y comportamiento existentes de la pestaña «Ayuda y comentarios» deben conservarse: «Novedades» como primer bloque, los formularios de incidencia y sugerencia, el aviso de protección de datos y compromiso, y el diagnóstico.
- **CA-3.3 [Ubicuo]** El resto de funcionalidades de generación, corrección, revisión y recálculo, la línea de órdenes y los formatos externos no deben verse alterados.

## Requisitos no funcionales

- **RNF-1. Funcionamiento local y sin dependencias nuevas.** La funcionalidad debe resolverse con la biblioteca estándar y los recursos ya existentes; no debe añadir dependencias ni ejecutar servicios externos integrados. La única salida es abrir un enlace en el navegador bajo una acción explícita.
- **RNF-2. Privacidad y minimización.** La acción no debe solicitar ni enviar datos personales ni guardar estado en disco. La aplicación no recoge telemetría ni datos de uso.
- **RNF-3. Idioma y catálogo único.** Todo texto visible nuevo debe existir en castellano, euskera e inglés y pasar por el catálogo de i18n de la aplicación. Se mantiene la excepción de marca del lema fijo en inglés de la constitución.
- **RNF-4. Núcleo independiente de la interfaz.** La dirección de versiones publicadas y los textos asociados deben poder obtenerse desde el núcleo sin importar tkinter; la interfaz solo debe presentar la acción, abrir el enlace y copiarlo.
- **RNF-5. Compatibilidad y no regresión.** La funcionalidad no debe cambiar los formatos externos, los estados guardados, los códigos de salida, la versión ni el comportamiento de corrección de las especificaciones 001, 002 y 003.

## Dependencias y licencias

No se añaden dependencias externas nuevas: se usa la biblioteca estándar y el mecanismo de apertura de enlaces ya disponible en la aplicación. La página de versiones publicadas es un servicio externo de GitHub que solo se visita cuando la persona usuaria pulsa la acción y se abre en su navegador.

## Casos límite

| Caso | Comportamiento esperado | Referencia |
|---|---|---|
| Se abre la aplicación, la pestaña o se cambia el idioma | No se abre el navegador ni se realiza ninguna conexión; la dirección de versiones no se muestra. | RF-2, CA-2.1, CA-2.4 |
| La persona pulsa la acción con navegador disponible | Se abre la página de versiones publicadas en el navegador predeterminado; no se muestra aviso ni dirección. | RF-1, CA-1.2, CA-2.4 |
| El navegador no se puede abrir o devuelve error | Se muestra un aviso claro y la dirección queda visible, seleccionable y copiable. | RF-2, CA-2.3 |
| Tras un fallo, una pulsación posterior abre el navegador | El aviso y la dirección se ocultan. | RF-2, CA-2.5 |
| No hay conexión a internet | La aplicación no intenta conectarse ni detectar la red; el navegador muestra su propio error si la persona pulsa la acción. | RF-1, CA-1.4 |
| El repositorio aún no tiene versiones publicadas o la página no está disponible | El navegador muestra lo que corresponda; la aplicación no interpreta ni comprueba el contenido. | RF-1, CA-1.3 |
| Se pulsa la acción repetidamente | Se intenta abrir el navegador cada vez; no se guarda estado. | RF-2, CA-2.2 |
| Se pulsa «Copiar enlace» sin conexión | Se copia la dirección exacta al portapapeles sin tráfico de red. | RF-2, CA-2.3 |

## Criterios de finalización

- **CF-1. Cobertura funcional.** Los requisitos RF-1 a RF-3 y sus criterios de aceptación están implementados y son trazables a tareas y pruebas.
- **CF-2. Cobertura no funcional.** Los requisitos RNF-1 a RNF-5 están verificados, en particular la ausencia de red propia, la ausencia de dependencias nuevas, la independencia del núcleo respecto a tkinter y la disponibilidad en los tres idiomas.
- **CF-3. Pruebas automatizadas en verde.** La suite completa pasa; las pruebas de aceptación mínimas están incluidas y no hay regresiones en las funcionalidades existentes.
- **CF-4. Documentación y trazabilidad.** `tasks.md` está actualizado y cada requisito tiene al menos una tarea y una prueba asociadas.
- **CF-5. Sin datos reales.** Las pruebas usan únicamente datos ficticios y no abren ventanas ni conexiones reales.

## Pruebas de aceptación mínimas

| ID | Prueba obligatoria | Criterio de aceptación |
|---|---|---|
| **PA-1** | Apertura bajo acción expresa | Simulando el mecanismo de apertura del navegador, al pulsar la acción se solicita una única apertura de `https://github.com/rubolver/CorrecTest/releases`; abrir la pestaña o cambiar el idioma no solicita ninguna apertura. |
| **PA-2** | Fallback de navegador | Antes de cualquier fallo la dirección no se muestra; simulando que la apertura devuelve falso o lanza una excepción, la pestaña muestra el aviso correspondiente y la dirección queda visible y copiable; tras un intento posterior con éxito, aviso y dirección se ocultan. |
| **PA-3** | Sin red propia ni descarga | Al abrir la pestaña, cambiar de idioma y pulsar la acción no se realiza ninguna petición HTTP desde la aplicación ni se escribe ningún archivo; las pruebas no abren conexiones reales. |
| **PA-4** | Traducción completa | Todas las claves nuevas de i18n existen con texto no vacío en castellano, euskera e inglés. |
| **PA-5** | Núcleo sin tkinter y versión | La dirección y los textos asociados se obtienen desde el núcleo sin importar tkinter; la versión de la aplicación no cambia. |
| **PA-6** | No regresión de la pestaña | La sección «Novedades» sigue siendo el primer bloque y el orden y comportamiento de formularios, aviso de privacidad y diagnóstico se mantienen. |

## Fuera de alcance

- Comprobar actualizaciones, consultar la última versión publicada, comparar versiones o mostrar si hay una versión nueva.
- Consumir la API de GitHub, leer notas de versión desde internet o descargar contenido dentro de la aplicación.
- Descargar, verificar, descomprimir o instalar actualizaciones automáticamente, o abrir el instalador.
- Notificaciones del sistema operativo, avisos automáticos al arrancar o comprobaciones periódicas.
- Gestionar listas de correo, suscripciones, formularios de suscripción o envío de correos desde la aplicación.
- Añadir órdenes de línea de órdenes o cambiar la interfaz de las otras pestañas.
- Modificar los formularios de incidencia y sugerencia existentes o la especificación 003.

## Dudas abiertas

Ninguna.
