# Especificación 005 — Identidad institucional de la UPV/EHU

- **Estado:** implementada
- **Funcionalidad:** `005-identidad-institucional`
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Naturaleza:** describe el QUÉ y el POR QUÉ. Las decisiones técnicas se recogen en el plan.

## Contexto y objetivo

CorrecTest incluye el logo de la EHU como valor por defecto de las plantillas de respuestas y
muestra en la interfaz de escritorio la identidad institucional de la universidad en la que
trabaja la persona autora. La aplicación presenta una franja institucional discreta en la parte
inferior de la ventana principal y un bloque de autoría e institución en la ventana «Acerca de».

La mención es de afiliación institucional: no implica aval, financiación ni titularidad no
confirmada. El uso del logo se limita a identificar a la institución en la interfaz, del mismo
modo que en las plantillas y el manual.

## Relación con otras especificaciones

- **Interfaz transversal a 001, 002 y 003:** la franja institucional y el bloque de «Acerca de»
  viven en la ventana principal de la aplicación; no alteran la generación de plantillas, la
  corrección del lote ni la pestaña «Ayuda y comentarios».
- **Coherente con 001:** las plantillas usan el logo de la EHU como valor por defecto y permiten
  elegir otro logo.

## Decisiones de producto confirmadas

- **Ubicación principal (opción B, discreta):** franja blanca de 36 px en la parte inferior
  de la ventana principal con el logo de la EHU a la izquierda, el nombre institucional y, a
  la derecha, el copyright del autor (`© 2026 Rubén Olveira-Araujo`), la versión y la
  licencia. No se añade el logo a la cabecera.
- **Cabecera:** se conserva el aspecto de la cabecera azul, con el lema fijo un poco más
  grande (Segoe UI 10 pt cursiva, antes 8 pt) para mejorar su legibilidad sin aumentar la
  altura de la barra, y se retira de ella la firma «by Rubén Olveira-Araujo» para dejar aire
  entre la marca y los botones de idioma y «Acerca de». La firma sigue en «Acerca de». El lema
  de «Acerca de» mantiene su tamaño.
- **Acerca de:** cabecera azul con el logo de la EHU sobre tarjeta blanca redondeada a la
  derecha y, debajo, una tarjeta blanca «Autoría e institución» con:
  - Rubén Olveira-Araujo.
  - Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU).
  - Facultad de Ciencias Sociales y de la Comunicación.
  - Departamento de Comunicación Audiovisual y Publicidad.
  - ORCID `0000-0003-4797-8746` como enlace abierto solo al pulsarlo.
- **Acrónimo:** en la interfaz se usa únicamente **EHU** como acrónimo institucional, no
  «UPV/EHU».
- **Ayuda y comentarios:** no se añade ninguna línea institucional en esa pestaña.
- **Plantillas:** las plantillas de respuestas mantienen el logo de la EHU por defecto y la
  posibilidad de elegir otro logo; no se añade un segundo logo.

## Requisitos funcionales

### RF-1. Franja institucional inferior

El sistema debe mostrar en la parte inferior de la ventana principal una franja institucional
discreta con el logo de la EHU, el nombre de la universidad, el copyright del autor y la
versión con la licencia.

- **CA-1.1 [Ubicuo]** La ventana principal debe incluir una franja inferior de fondo blanco con
  el logo de la EHU a la izquierda, el nombre institucional traducido, el copyright del autor
  y la indicación `CorrecTest {versión} · Licencia MIT`.
- **CA-1.2 [Ubicuo]** El nombre institucional visible debe ser «Universidad del País Vasco /
  Euskal Herriko Unibertsitatea (EHU)» en castellano, «Euskal Herriko Unibertsitatea /
  Universidad del País Vasco (EHU)» en euskera y «University of the Basque Country / Euskal
  Herriko Unibertsitatea (EHU)» en inglés.
- **CA-1.3 [Ubicuo]** La franja debe permanecer visible en las tres pestañas y al cambiar de
  idioma, y no debe reducir la funcionalidad de las barras de desplazamiento.
- **CA-1.4 [No deseado]** Si el recurso del logo no se pudiera cargar, la franja debe mostrarse
  igualmente con el nombre institucional y la versión, sin lanzar errores.
- **CA-1.5 [Ubicuo]** La franja debe mostrar el copyright «© 2026 Rubén Olveira-Araujo»,
  idéntico en los tres idiomas, y el conjunto de logo, nombre institucional, copyright,
  versión y licencia debe caber a 900 px de ancho sin solaparse en castellano, euskera e
  inglés.

### RF-2. Cabecera sin firma

El sistema debe mantener la cabecera con el lema algo más grande y retirar de ella la firma
del autor.

- **CA-2.1 [Ubicuo]** La cabecera debe mostrar «CorrecTest», el lema fijo en inglés y, a la
  derecha, «Idioma: …» y «Acerca de», sin la firma «by Rubén Olveira-Araujo».
- **CA-2.2 [Ubicuo]** El lema de marca debe seguir mostrándose siempre en inglés en los tres
  idiomas de la interfaz.
- **CA-2.3 [Ubicuo]** El cambio de idioma debe conservar los textos y datos ya introducidos y
  reconstruir la franja inferior con los textos traducidos.
- **CA-2.4 [Ubicuo]** El lema de la cabecera principal debe mostrarse en Segoe UI 10 pt
  cursiva, ligeramente mayor que el tamaño anterior (8 pt), sin cambiar la altura de la barra
  ni la tipografía del lema de «Acerca de», y debe caber junto a los botones «Idioma: …» y
  «Acerca de» a 900 px de ancho en castellano, euskera e inglés.

### RF-3. «Acerca de» con identidad institucional

El sistema debe identificar a la persona autora, a la universidad, a la facultad y al
departamento en la ventana «Acerca de».

- **CA-3.1 [Ubicuo]** La cabecera de «Acerca de» debe mostrar el logo de la EHU sobre una
  tarjeta blanca redondeada a la derecha y conservar «CorrecTest», el lema y la firma del autor.
- **CA-3.2 [Ubicuo]** El cuerpo debe incluir una tarjeta titulada «Autoría e institución» con
  el nombre «Rubén Olveira-Araujo», el nombre institucional traducido con el acrónimo EHU, la
  facultad («Facultad de Ciencias Sociales y de la Comunicación» en castellano), el
  departamento («Departamento de Comunicación Audiovisual y Publicidad» en castellano) y el
  texto `ORCID: 0000-0003-4797-8746`.
- **CA-3.3 [Evento]** Cuando la persona usuaria pulsa el texto del ORCID, el sistema debe abrir
  en el navegador predeterminado `https://orcid.org/0000-0003-4797-8746`. No debe abrirlo por
  iniciativa propia al abrir la ventana.
- **CA-3.4 [Ubicuo]** La versión, la descripción y el texto completo de la licencia MIT deben
  conservarse sin cambios de contenido; el cuadro de la licencia podrá ser más compacto y
  desplazable.
- **CA-3.5 [Evento]** La ventana debe seguir cerrándose con el botón «Cerrar» y con Escape, y
  centrarse respecto a la ventana principal.

### RF-4. Idioma y no regresión

El sistema debe integrar todos los textos nuevos en los tres idiomas sin afectar al resto de
la aplicación.

- **CA-4.1 [Ubicuo]** Todo texto visible nuevo debe pasar por el catálogo de i18n y tener
  traducción en castellano, euskera e inglés.
- **CA-4.2 [Ubicuo]** La generación de plantillas, corrección, revisión, recálculo, línea de
  órdenes, formatos externos y pestaña «Ayuda y comentarios» no deben cambiar su
  comportamiento.

## Requisitos no funcionales

- **RNF-1. Sin recursos ni dependencias nuevas:** se reutiliza `correctest/recursos/logo_EHU.png` y
  Pillow, ya declarado en `pyproject.toml`. No se añaden archivos de imagen ni paquetes.
- **RNF-2. Logo sin alterar:** el logo se muestra centrado en una tarjeta blanca, conservando
  sus proporciones, sin recortarlo ni recolorearlo. El icono de la aplicación no cambia.
- **RNF-3. Funcionamiento local:** la interfaz no realiza conexiones de red; el enlace ORCID
  solo abre el navegador tras una pulsación expresa.
- **RNF-4. Núcleo independiente:** el cambio vive en la interfaz gráfica; el núcleo no importa
  tkinter ni Pillow por este motivo.
- **RNF-5. Accesibilidad y compatibilidad:** la ventana debe seguir siendo usable a 900 px de
  ancho y el enlace ORCID debe ser activable con teclado y ratón.

## Dependencias y licencias

No se añaden dependencias. Se usa la imagen institucional ya existente en `correctest/recursos/` y
Pillow (licencia HPND), ya incluida en el proyecto. El enlace ORCID es un servicio externo
que solo se abre en el navegador cuando la persona usuaria lo pulsa.

## Casos límite

| Caso | Comportamiento esperado | Referencia |
|---|---|---|
| Falta `logo_EHU.png` o no se puede leer | La cabecera, la franja y «Acerca de» se muestran sin logo; no hay error. | CA-1.4 |
| Cambio de idioma | La franja y la ventana principal se reconstruyen en el idioma activo; el lema sigue en inglés. | CA-1.3, CA-2.2, CA-4.1 |
| Pulsación en el ORCID | Se abre el navegador en el perfil ORCID; no se envía ningún dato del programa. | CA-3.3 |
| Ventana a 900 px de ancho | La cabecera sin firma (con el lema en 10 pt) y la franja (con el copyright del autor) siguen mostrando sus textos completos y sin solaparse. | CA-1.5, CA-2.4, RNF-5 |
| Cancelar «Acerca de» con Escape | La ventana se cierra sin modificar el estado de la aplicación. | CA-3.5 |

## Criterios de aceptación

- **PA-1:** la franja inferior aparece en la ventana principal con logo, nombre institucional, copyright del autor, versión y licencia, y cabe a 900 px en los tres idiomas.
- **PA-2:** la cabecera no contiene la firma y mantiene título, lema en 10 pt cursiva, idioma y «Acerca de» sin solaparse a 900 px.
- **PA-3:** «Acerca de» contiene el logo, la tarjeta de autoría e institución con universidad, facultad y departamento, y el ORCID; pulsar el ORCID abre exactamente la URL del perfil.
- **PA-4:** todos los textos nuevos existen y cambian en castellano, euskera e inglés.
- **PA-5:** la suite completa de pruebas pasa sin regresiones.
