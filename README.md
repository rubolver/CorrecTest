# CorrecTest (correctest)

**Automated Multiple-Choice Exam Correction for Higher Education**

Corrige exámenes tipo test en papel a partir de escaneos o fotos y genera hojas de respuestas
nuevas. Funciona en local, sin IA: el programa no se conecta por sí mismo a internet; solo abre
un enlace en el navegador cuando la persona usuaria lo solicita desde «Ayuda y comentarios».

## Aplicación de escritorio

Las versiones publicadas en [GitHub Releases](https://github.com/rubolver/CorrecTest/releases)
incluyen el paquete completo `CorrecTest_1.0.0.zip`, con los ejecutables y los manuales, y además
los archivos individuales:

- `CorrecTest.exe`: versión portable; se ejecuta sin instalar.
- `CorrecTest_Instalador.exe`: instala CorrecTest en el usuario actual y crea accesos directos.
- `Manual_CorrecTest.pdf` (castellano), `Manual_CorrecTest_eu.pdf` (euskera), `Manual_CorrecTest_en.pdf` (inglés) y `Guia_Rapida_CorrecTest.pdf` (guía rápida imprimible).

Si compilas el proyecto localmente con `construir_ejecutables.ps1`, ambos ejecutables se generan en `dist/`.

La aplicación tiene tres pestañas y dispone de barra de desplazamiento vertical en todas para
poder acceder a todos los controles en portátiles y pantallas pequeñas. La ventana se abre
ajustada al espacio disponible de la pantalla.

Junto al botón «Acerca de» de la cabecera hay un botón de idioma que alterna entre
**Castellano** (idioma por defecto), **Euskara** e **English** con cada clic. El cambio se
aplica al momento a toda la interfaz, a los diálogos, a las instrucciones por defecto de las
hojas, a las plantillas y a los informes Excel y a la página de revisión; los datos ya
introducidos se conservan. Al volver a abrir el programa se inicia siempre en castellano.

En la franja inferior de la ventana se muestra el logotipo de la EHU, el nombre institucional
(Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU)), el copyright del autor
(© 2026 Rubén Olveira-Araujo), la versión y la licencia. La ventana «Acerca de» incluye además
el bloque «Autoría e institución» con el nombre de la persona autora, la universidad, la
facultad, el departamento, el ORCID y el DOI de versión como enlaces. El lema de marca se
mantiene siempre en inglés.

1. **Generar plantilla**: elige modelo (A-F), bloque (1-4 o «Sin bloque»), cantidad de ítems
   (1-50; por defecto 30), número de opciones de respuesta (2-5, de A-B a A-E; siempre se añade
   la columna X para anular), asignatura y fecha o convocatoria (ambas opcionales: si se rellenan
   aparecen bajo el modelo, en mayúsculas) y las instrucciones de respuesta (vienen unas por
   defecto). La hoja incluye arriba a la izquierda el logo de la EHU por defecto; el botón
   «Elegir logo…» permite usar otro logo PNG, JPG o JPEG y «Usar logo de la EHU» restaura el
   predeterminado. La ruta por defecto es el Escritorio;
   el botón «Examinar…» abre el diálogo estándar de Windows (Este equipo, OneDrive, red, etc.).
   Si ese diálogo diera algún problema en el equipo, se puede marcar la casilla «Usar el selector
   propio de la aplicación», que ofrece accesos rápidos a Escritorio, Descargas, Documentos,
   Imágenes, etc. Guarda un PDF A4 listo para imprimir con encabezado, rejilla de respuestas,
   casillas de DNI/NIE y marcas de esquina.
2. **Corregir exámenes**: añade una o varias plantillas PDF (la plantilla original que aporta la
   aplicación, sin rellenar ni modificar), elige la carpeta de escaneos (donde están los archivos
   PDF, PNG, JPG, JPEG, TIFF o BMP de los exámenes; solo esos archivos) y la de resultados (donde
   se guardarán los resultados del análisis). En la carpeta de escaneos puedes mezclar PDFs de una
   o varias páginas (cada página se procesa como una hoja independiente) y fotos sueltas JPG,
   JPEG, PNG, TIFF o BMP. El programa lee las respuestas y el DNI de cada hoja y genera un Excel
   maestro y la carpeta de informes individuales. Si una respuesta o un DNI son dudosos, quedan pendientes en
   `revision.html` y en la hoja «Incidencias»; el botón «Revisar incidencias…» abre esa página y
   permite resolverlas guardando las correcciones directamente en la carpeta interna de resultados.
   Debajo de las plantillas aparece un campo de **respuestas correctas opcional** por cada examen:
   puedes escribir manualmente una letra por pregunta (`-` anula una pregunta) y ajustar la
   puntuación (acierto, fallo, blanco y nota sobre). Si indicas las respuestas correctas antes de pulsar «Corregir exámenes», la lectura y
   las notas se hacen en la misma pasada. Si dejas el campo vacío, solo se leen las respuestas
   (estado «Sin respuestas correctas»); puedes escribirlas o cargarlas más tarde y pulsar
   «Recalcular notas», que actualiza todos los Excel con aciertos, fallos, blancos, notas y la
   nota final por DNI sin volver a leer los escaneos. La casilla **«Sin respuestas correctas»** de
   cada examen permite descartar explícitamente una respuesta correcta guardada: al marcar esa
   casilla el campo se ignora y el examen queda pendiente de respuestas correctas. Las respuestas
   guardadas se conservan al repetir la corrección en la misma carpeta de resultados.
   En la fila «Nota final» se elige cómo se combinan las notas de varios bloques/exámenes: media
   simple (por defecto), ponderada por el número total de preguntas de cada plantilla o con pesos
   personalizados por examen.

   El botón **«Cargar respuestas correctas desde Excel/CSV…»** rellena los campos a partir de un
   archivo `.xlsx`, `.xlsm`, `.csv` o `.txt`. Se admiten, entre otros, estos formatos:

   - Una columna por examen con su código en la cabecera (`Pregunta | A1 | B1`) y una fila por
     pregunta.
   - Tabla con una columna de código y otra de respuesta (`Examen | Pregunta | Respuesta
     correcta`); si una celda de código está vacía se entiende que sigue el examen anterior.
   - Una fila por examen con el código y la secuencia completa (`A1;ABCD…`).
   - Si solo hay una plantilla cargada, una única columna (o fila) con las respuestas en orden,
     con o sin cabecera (`Respuesta` / `Correcta`).
   - En Excel, una hoja por examen con el código como nombre de la hoja.

   El botón **«Leer respuestas correctas de una hoja…»** permite obtenerlas escaneando una hoja
   de respuestas rellenada. Admite un archivo `.pdf` (de una sola página), `.png`, `.jpg`,
   `.jpeg`, `.tif`, `.tiff` o `.bmp`; la hoja debe llevar el DNI `00000000` sin letra y todas las
   preguntas con una única opción marcada. Si alguna pregunta queda en blanco, marcada con X,
   tiene varias opciones o una marca dudosa, se muestra una incidencia con las preguntas afectadas
   y no se carga ninguna respuesta ni se modifican los campos.

   Los códigos admitidos son los de las plantillas cargadas (`A1`…`F4`). Las respuestas pueden ir
   en minúsculas y separadas por espacios, comas o `;`; `-` indica pregunta anulada. La secuencia
   resultante debe tener tantas respuestas como ítems y usar las opciones de la plantilla; si no,
   se muestra el error y no se modifica ningún campo. El enlace **«¿Qué formato debe tener el
   archivo?»**, junto a los botones, abre en la propia aplicación una ventana de ayuda con estos
   formatos y ejemplos.
3. **Ayuda y comentarios**: muestra primero las novedades incluidas en la versión y, a
   continuación, reúne los cauces para informar de un problema o sugerir una mejora sin salir
   de la aplicación. Los botones
   «Informar de un problema» y «Sugerir una mejora» abren en el navegador predeterminado los
   formularios públicos de Google Forms del proyecto solo cuando se pulsan; la aplicación no
   envía respuestas ni el diagnóstico por su cuenta. Cada formulario tiene su enlace visible y
   un botón «Copiar enlace»; si el navegador no se puede abrir, se muestra un aviso con el enlace
   para copiarlo. La pestaña incluye el aviso de protección de datos, el compromiso de respuesta
   y un diagnóstico local de seis líneas (versión de CorrecTest, sistema operativo, versión de
   Python, idioma, orden ejecutada y mensaje de error) que oculta DNI/NIE, rutas con usuario y
   nombres de archivo. El diagnóstico se muestra antes de copiarlo con «Copiar diagnóstico» y
   nunca se guarda ni se envía automáticamente. La sección de novedades está incluida en el
   programa y solo cambia al publicar una nueva versión; la aplicación no comprueba
   actualizaciones por su cuenta ni descarga contenido. Al final de esa sección, el botón
   «Ver versiones publicadas en GitHub» abre la página de versiones en el navegador cuando se
   pulsa; si el navegador no se puede abrir, muestra un aviso con el enlace para copiarlo.

## Instalar desde el código

Necesitas Python 3.11 o superior (en Windows, marca "Add Python to PATH" al instalarlo).
Abre una terminal en esta carpeta y ejecuta:

    python -m pip install .

En Mac o Linux puede ser `python3`; si el sistema no deja instalar, usa `pipx install .`.
La línea de órdenes se abre con `correctest` y la aplicación de escritorio con `correctest-gui` o `python -m correctest.gui`.

## Uso desde la línea de órdenes

    python -m correctest generar hoja_B2.pdf --modelo B --bloque 2 --items 12 --opciones 4 \
        --asignatura "Psicosociología del Consumo y el Marketing" --convocatoria "Examen Enero"
    # logo propio opcional (PNG, JPG o JPEG); si se omite, se usa el de la EHU:
    python -m correctest generar hoja_B2.pdf --modelo B --bloque 2 --logo mi_logo.png
    python -m correctest preparar ejemplo/hoja.pdf A1.pdf
    # repite con cada modelo y bloque; imprime las hojas preparadas
    python -m correctest init A1.pdf B1.pdf -o mi_examen
    cd mi_examen
    # 1. abre examen.toml y escribe las respuestas correctas en el campo clave
    #    (tantas letras como ítems; o déjalo vacío)
    # 2. copia las fotos o PDF en la carpeta escaneos; pueden ir mezclados
    python -m correctest grade escaneos
    # si corregiste sin respuestas correctas, puedes calcular las notas después:
    python -m correctest recalcular resultados --clave "A1=ABCD..." --fallo -0.333333

`init` trabaja con hojas ya preparadas (generadas con `generar` o preparadas con `preparar`); no
admite hojas sin preparar. `grade` y `recalcular` terminan con código `0` si no hay incidencias,
`2` si hay respuestas o DNI pendientes, hojas con error o incidencias bloqueantes (el resto del
lote se procesa y se generan los informes posibles) y `1` si hay un error de configuración,
entrada o formato que impide iniciar o recalcular.

El modelo y el bloque se leen del encabezado ("MODELO A – BLOQUE 1") y quedan codificados en las
marcas de las esquinas. Admite modelos A-F, bloques 1-4, hasta 50 ítems (30 por defecto) y de 2 a
5 opciones de respuesta por hoja (la columna X para anular se añade siempre). Si una plantilla se genera
«Sin bloque», el encabezado no muestra bloque y se identifica internamente con el bloque 1.
Las plantillas generadas llevan sus opciones en los metadatos, así que la corrección se adapta
automáticamente aunque en `examen.toml` figure otra opción global.

(La orden instalada de la línea de órdenes es `correctest`; puedes usar `correctest grade escaneos`.)

En `resultados/` solo quedan a la vista los entregables y, si procede, la página de revisión:

| Archivo | Contenido |
|---|---|
| `Resultados_CorrecTest.xlsx` | Excel maestro con pestañas: Resumen (con estado, incidencias e informe individual por hoja), Alumnos, Respuestas, Análisis de ítems (dificultad, discriminación, recuento por opción y blancos, avisos de discriminación baja y distractores sin elecciones, y fiabilidad KR-20 por examen) e Incidencias (dudas, DNI repetidos, correcciones manuales inválidas, documentos cambiados y errores); sustituye a los antiguos CSV sueltos |
| `examenes/bloque_<n>/<DNI>.xlsx` | informe individual de cada examen (nombre saneado a partir del DNI o de la hoja de origen); incluye las hojas «Resumen», «Respuestas» e «Imagen corregida» |
| `revision.html` | dudas, DNI repetidos y correcciones manuales guardadas, para completar o retirar a mano (solo tiene sentido si hay incidencias) |

Los archivos técnicos se guardan en la subcarpeta interna `.correctest/` y no hace falta abrirla:

| Archivo interno | Contenido |
|---|---|
| `.correctest/datos.json` | datos completos de la corrección para recalcular notas y regenerar los Excel sin volver a leer las imágenes |
| `.correctest/correccion.toml` | configuración usada en la última corrección (plantillas, respuestas correctas y puntuación) |
| `.correctest/resumen.json` | contadores de la corrección en formato JSON para scripts externos |
| `.correctest/control/` | copia anotada de cada hoja con lo que ha leído el programa; es la imagen que se incrusta en el Excel individual |
| `.correctest/correcciones.csv` | correcciones manuales guardadas desde `revision.html`, si las hay |

Al abrir o recalcular una carpeta de resultados de una versión anterior, esos archivos se mueven
automáticamente a `.correctest/` y la raíz queda limpia.

La carpeta `examenes/` se organiza por bloque (`bloque_1`, `bloque_2`, …; `sin_bloque` si la
plantilla no lleva bloque). Los distintos modelos de un mismo bloque comparten carpeta, porque son
versiones del mismo bloque. Cada informe individual es un único Excel con tres hojas: «Resumen»,
«Respuestas» e «Imagen corregida» (la imagen anotada va dentro del propio Excel, no como archivo
aparte). Si un DNI no se ha leído, su informe se llama `sin_dni_<archivo>` hasta que se complete.
Los nombres de archivo se sanean para eliminar separadores de ruta y caracteres reservados; los
textos introducidos manualmente (como el DNI) se escriben como texto literal, nunca como fórmulas.
Si un mismo DNI aparece dos veces dentro de un mismo bloque, se desempata con el código
(`12345678Z_A1`, `12345678Z_B1`) y, si aun así coinciden, con un sufijo numérico. Un mismo DNI en
bloques distintos tiene su archivo en la carpeta de cada bloque.

Para resolver las dudas (respuestas o DNI dudosos), pulsa **«Revisar incidencias…»** en la
aplicación: se abre `revision.html` en el navegador servida desde un servidor local de la propia
app (solo accesible en 127.0.0.1), y el botón «Guardar en la carpeta de resultados» escribe
`.correctest/correcciones.csv`, sin descargarlo ni moverlo. La página permite elegir una opción o
«blanco» para cada pregunta pendiente, escribir un DNI libre para cada DNI pendiente o repetido y
retirar cualquier corrección manual guardada. Cada corrección se asocia al documento, página,
examen y huella de la hoja; si el contenido cambia, se marca como incidencia en lugar de aplicarse.
Después vuelve a pulsar «Corregir
exámenes» y las correcciones se aplican. Si abres `revision.html` como archivo local (doble clic),
el navegador no permite escribir en disco: en ese caso el botón descarga `correcciones.csv` y hay
que moverlo a mano a la subcarpeta `.correctest/` de la carpeta de resultados.

Usa una salida distinta (`-o otra_carpeta`) para cada lote: las correcciones se asocian al nombre del
archivo y el número de página.

## Cómo fotografiar

- Recomendado: el modo de escaneo del móvil (Google Drive en Android; Notas o Archivos en iPhone) y un
  PDF por lote. Usa color o escala de grises, no el filtro en blanco y negro.
- También valen fotos sueltas JPG o PNG (no HEIC).
- Las cuatro marcas de las esquinas deben verse. Hoja plana, buena luz, sin flash.
- No envíes las imágenes por mensajería que las comprima.

## Reglas de corrección

- Si la segunda fila de una pregunta tiene una marca, manda la segunda fila.
- X en la fila que manda: en blanco. X arriba y una opción abajo: vale la de abajo.
- Varias opciones en la misma fila, o marcas débiles: a revisión manual.
- Por defecto: acierto 1, fallo -1/3, blanco 0, nota sobre 10 (mínimo 0). Se cambia en `examen.toml`
  o en los campos de puntuación de la pestaña «Corregir exámenes».
- La nota final de un alumno con varios exámenes/bloques es la media ponderada de sus notas
  disponibles. En la pestaña «Corregir exámenes», en «Nota final», se elige la ponderación:
  - **Media simple (por defecto):** igual peso para cada examen.
  - **Según nº total de preguntas:** cada nota pesa según los ítems de su plantilla.
  - **Pesos personalizados:** un peso por examen (`A1`, `A2`…); los pesos pueden ser 0 para
    excluir un examen. Deben ser números no negativos y sumar más de cero.
  Solo intervienen las notas numéricas: los exámenes «Pendiente», «Sin respuestas correctas» o
  «REPETIDO» no cuentan hasta que se resuelvan. En `examen.toml` (o `.correctest/correccion.toml`
  en la interfaz) se guarda como
  `ponderacion = "igual" | "preguntas" | "manual"` y, en modo manual, una tabla `[pesos]`.
  Desde la línea de órdenes: `recalcular resultados --ponderacion preguntas` o
  `--peso A1=2 --peso A2=1`.

## Límites

- El DNI/NIE se lee de las casillas y se comprueba con la letra. Si falta o no cuadra, se completa en
  `revision.html` (se guarda en `.correctest/correcciones.csv`).
- Probado con hojas simuladas y con la foto de ejemplo. Antes de usarlo en un examen real, haz un
  piloto y revisa `.correctest/control/`.
- Los resultados contienen datos personales: no los subas a repositorios.

## Compromisos y versiones

- **Software libre y local:** licencia MIT; funciona en tu propio equipo, sin cuentas ni servicios externos. No incluye telemetría, analítica ni rastreo, y no envía imágenes ni resultados por su cuenta.
- **Avisos voluntarios:** el programa no comprueba actualizaciones por su cuenta ni se conecta a internet por iniciativa propia; solo abre enlaces externos cuando lo pides. Recibir avisos es siempre decisión tuya.
- **Compatibilidad:** las versiones nuevas deben poder abrir las carpetas de resultados de la versión pública anterior. Si alguna actualización deja de leer un formato antiguo o un recálculo puede cambiar notas, se indica en la nota de versión.
- **Calendario:** una o dos versiones planificadas al año, fuera de las convocatorias de exámenes habituales; las correcciones urgentes pueden publicarse en cualquier momento.
- **Notas breves:** cada versión indica qué cambia, si afecta a las notas y qué hay que hacer.

La política completa —versionado, compatibilidad, plantilla de nota de versión, canales y protocolo de error grave— está en [docs/politica-versiones.md](docs/politica-versiones.md). El historial de versiones está en [CHANGELOG.md](CHANGELOG.md).

### Cómo recibir avisos de nuevas versiones

La referencia única es la página de versiones publicadas en GitHub: <https://github.com/rubolver/CorrecTest/releases>. Allí se publican las notas y los ejecutables de cada versión. Elige el canal que prefieras:

- **Aviso por correo desde GitHub:** con una cuenta de GitHub, abre el repositorio y elige *Watch → Custom → Releases*. Las notificaciones llegan al correo de tu cuenta según tus ajustes de GitHub.
- **Lector RSS/Atom:** suscríbete a <https://github.com/rubolver/CorrecTest/releases.atom> desde tu lector. No necesita cuenta de GitHub.
- **Correo a partir del feed:** si prefieres recibirlo por correo sin cuenta de GitHub, puedes usar un servicio externo de puente RSS → correo (por ejemplo, Blogtrottr o Feedrabbit) que reenvíe ese feed a tu dirección. Ese servicio verá tu correo y el feed; el proyecto no guarda tu dirección.

Por ahora el proyecto no mantiene ninguna lista de correo propia ni un formulario de suscripción. Si un error grave alterara calificaciones, se publicaría un parche urgente y un aviso destacado en la nota de versión y en este README, además de los canales disponibles.

## Desarrollo

El desarrollo sigue un enfoque guiado por especificaciones (SDD): la [constitución](docs/constitution.md) fija los principios no negociables y las [especificaciones](docs/specs/README.md) recogen, por funcionalidad, qué se construyó, cómo se planificó y qué tareas se verificaron.

    python -m pip install -e ".[dev]"
    python -m pytest

Para reconstruir los ejecutables (Windows), con Python 3.11 o superior e Inno Setup 6 instalados, ejecuta desde esta carpeta:

    .\construir_ejecutables.ps1

El script crea el entorno `.venv` de esta carpeta e instala las dependencias y PyInstaller si aún no existen. Genera `dist\CorrecTest.exe` (portable) y `dist\CorrecTest_Instalador.exe` (instalador). Usa `instalador\CorrecTest.iss` y los recursos empaquetados en `correctest\recursos\`.

O a mano:

    python -m pip install pyinstaller
    pyinstaller --onefile --windowed --name CorrecTest --icon correctest/recursos/CorrecTest.ico ^
        --add-data "correctest/recursos/CorrecTest.ico;correctest/recursos" ^
        --add-data "correctest/recursos/logo_EHU.png;correctest/recursos" ^
        --add-data "LICENSE;." correctest_app.py
    pyinstaller --onedir --windowed --name CorrecTest --icon correctest/recursos/CorrecTest.ico ^
        --add-data "correctest/recursos/CorrecTest.ico;correctest/recursos" ^
        --add-data "correctest/recursos/logo_EHU.png;correctest/recursos" ^
        --add-data "LICENSE;." correctest_app.py
    iscc instalador\CorrecTest.iss

## Contribuciones

Las sugerencias, mejoras y errores se pueden comunicar desde la pestaña «Ayuda y comentarios» de la aplicación. No incluyas datos personales reales de alumnado en incidencias, ejemplos ni pruebas: usa siempre datos ficticios.

## Licencias

- **Código:** MIT © 2026 Rubén Olveira-Araujo. Consulta [LICENSE](LICENSE).
- **Manual, guías y documentación:** Creative Commons Atribución 4.0 Internacional (CC BY 4.0). Consulta [LICENSE-DOCS](LICENSE-DOCS).
- **Hojas y datos de ejemplo:** CC0 1.0 Universal, siempre con datos ficticios. Consulta [ejemplo/LICENSE](ejemplo/LICENSE).

## Cómo citar

La autoría y los metadatos de citación están en [CITATION.cff](CITATION.cff). La versión actual es la **1.0.0**, publicada el 17 de diciembre de 2026.

- **DOI de esta versión:** [10.5281/zenodo.25333474](https://doi.org/10.5281/zenodo.25333474)
- **DOI de concepto (todas las versiones):** [10.5281/zenodo.25333473](https://doi.org/10.5281/zenodo.25333473)
- **Registro en Zenodo:** <https://zenodo.org/records/25333474>

**Software (APA 7.ª):** Olveira-Araujo, R. (2026). *CorrecTest* (Versión 1.0.0) [Software]. Zenodo. https://doi.org/10.5281/zenodo.25333474

**Manual (APA 7.ª):** Olveira-Araujo, R. (2026). *Manual de uso y resolución de incidencias de CorrecTest* (Versión 1.0.0) [Guía práctica]. Zenodo. https://doi.org/10.5281/zenodo.25333474
