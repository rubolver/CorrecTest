# Plan técnico — 002-corregir-lote

- **Especificación:** [spec.md](./spec.md) (`002-corregir-lote`)
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Prerrequisito:** la especificación 001-generar-plantilla y sus plantillas preparadas; el contrato de definición embebida del PDF es el descrito en [plan de 001](../001-generar-plantilla/plan.md).
- **Alcance:** implementar la corrección completa de un lote de exámenes en papel, incluyendo lectura, identificación, revisión de incidencias, puntuación, ponderación, informes, recálculo y migración, reproduciendo el comportamiento funcional actual de CorrecTest y cumpliendo la especificación 002 y la constitución.
- **Restricción de este documento:** no incluye código de producción; solo arquitectura, modelo de datos, pseudocódigo, decisiones y estrategia de pruebas.

> **Sobre el «cálculo de racha»:** CorrecTest no calcula rachas. En su lugar se documentan los cálculos propios de 002: decisión de respuesta, puntuación, nota final ponderada, detección de DNI repetidos, recálculo y migración.

## 1. Estructura de módulos

La constitución exige el paquete `correctest` y nombres técnicos en inglés. La implementación actual está en `correctest/`. La columna «Referencia histórica» recuerda los módulos del proyecto antiguo `examen_omr`; ese proyecto no forma parte de la implementación actual ni se incluye en este repositorio.

| Módulo (`correctest/`) | Referencia histórica (`examen_omr/`, archivado) | Responsabilidad | RF que cubre |
|---|---|---|---|
| `design.py` | `diseno.py` | Constantes compartidas de modelos, bloques, opciones, geometría de rejilla y DNI/NIE y codificación de marcas. Ya introducido por 001. | RF-1, RF-3, RF-5 |
| `template.py` | `plantilla.py` | Lectura de plantillas preparadas: definición embebida, detección de marcas de esquina y carga de cajas, DNI y opciones. | RF-1, RF-3, RF-6 |
| `reading.py` | `lectura.py` | Alineación de la hoja, ajuste local, medición de relleno, reglas de decisión de respuestas, lectura/validación de DNI/NIE y lectura del DNI centinela `00000000` sin letra para hojas de respuestas correctas. Sin dependencia de interfaz. | RF-3, RF-4, RF-5, RF-20 |
| `keys.py` | `claves.py` | Carga de respuestas correctas desde XLSX/XLSM/CSV/TXT en los formatos admitidos, normalización y conflictos; lectura estricta de una hoja rellenada en PDF o imagen con DNI centinela. | RF-6, RF-11, RF-20 |
| `correction.py` | `correccion.py` | Núcleo del lote: configuración y validación, recorrido de la entrada, identificación de hojas, correcciones manuales, estados e incidencias, DNI repetidos, puntuación, datos, recálculo y resumen. | RF-1, RF-2, RF-6, RF-7, RF-8, RF-9, RF-10, RF-13, RF-16, RF-18 |
| `internals.py` | `internos.py` | Estructura de `.correctest/`, archivos técnicos, bloqueo de la carpeta, escritura atómica y migración de carpetas de resultados anteriores. | RF-10, RF-16, RF-18, RF-19, RNF-3 |
| `reports.py` | `informe.py` | Ponderación y nota final, informe maestro (Resumen, Alumnos, Respuestas, Análisis de ítems, Incidencias), informes individuales por hoja e imágenes corregidas. | RF-12, RF-13, RF-14, RF-15 |
| `review.py` | `revision.py` | Servidor local de revisión (solo 127.0.0.1), token aleatorio, guardado validado de correcciones manuales. | RF-9, RNF-2, RNF-3 |
| `drawing.py` | `dibujo.py` | Primitivas de dibujo compartidas, incluidas las marcas y casillas usadas al preparar/leer hojas y la imagen de control. | RF-3, RF-5 |
| `i18n.py` + `i18n_eu.py` + `i18n_en.py` | `i18n.py`, `i18n_eu.py`, `i18n_en.py` | Idioma activo y catálogo de castellano, euskara e inglés para interfaz, revisión, informes, CLI y mensajes; terminología visible «respuestas correctas» y textos nuevos; el lema de marca no se traduce. | RF-7, RF-8, RF-9, RF-14, RF-15, RF-17, RF-20, RNF-6 |
| `cli.py` | `cli.py` | Adaptador de línea de órdenes: `grade`/`recalcular`, argumentos, códigos de salida, resumen y errores. | RF-1, RF-10, RF-16, RF-17, RF-18 |
| `gui.py` | `gui.py` | Aplicación de escritorio: pestaña «Corregir exámenes», plantillas, respuestas correctas, carga desde archivo o hoja rellenada, puntuación, ponderación, progreso, tabla de notas, revisión, recálculo, apertura de resultados, pestañas con barra vertical, ventana adaptativa, texto inicial y lema fijo en inglés. | RF-11, RF-17, RF-18, RF-20, RNF-6, RNF-9 |
| `resources.py` y `correctest/recursos/` | `recursos.py` y `correctest/recursos/` | Recursos y localización de archivos en ejecución normal y empaquetada. | RF-1, RF-17 |
| `tests/test_reading.py`, `tests/test_keys.py`, `tests/test_correction.py`, `tests/test_reports.py`, `tests/test_review.py`, `tests/test_cli.py`, `tests/test_gui.py`, `tests/test_migration.py` | `tests/test_*.py`, `tests/simular.py` | Pruebas automatizadas por nivel según la sección 6. | RF-1 a RF-20 |

### Relación entre capas

```
gui.py / cli.py ──▶ correction.py ──▶ template.py / reading.py / keys.py
                         │                   │
                         │                   └── design.py / drawing.py
                         ├──▶ reports.py ──▶ Excel maestro + informes individuales
                         ├──▶ review.py ───▶ revisión.html + correcciones.csv
                         └──▶ internals.py ─▶ .correctest/ (datos, resumen, control, migración)
```

- `correction.py` contiene las reglas del lote; `reading.py` contiene las reglas de lectura y decisión; `reports.py` contiene ponderación e informes; `review.py` solo sirve y guarda la página local.
- `gui.py` y `cli.py` son adaptadores finos que llaman al núcleo y muestran resultados; no duplican reglas (constitución, principio 3).
- `template.py` consume la definición embebida generada por 001 y las marcas de esquina; no vuelve a interpretar opciones de forma distinta.
- Los archivos técnicos quedan en `.correctest/` y los entregables visibles en la raíz de la carpeta de resultados.

## 2. Modelo de datos JSON

### 2.1. Archivo técnico `datos.json`

Es la fuente de verdad para recalcular y regenerar sin releer escaneos. Se escribe en `.correctest/datos.json` como JSON UTF-8. La versión 2 amplía la versión 1 actual con huella de documento/página, incidencias estructuradas y resultado de migración; la migración convierte o completa los campos de la versión 1.

| Campo | Tipo | Significado | RF |
|---|---|---|---|
| `version` | entero | Versión del esquema de datos; versión 2 en este plan. | RF-10, RF-19 |
| `entrada` | texto | Ruta o identificador de la entrada corregida. | RF-2, RF-14 |
| `config` | objeto | Opciones globales, acierto, fallo, blanco, nota máxima, ponderación y pesos. | RF-1, RF-6, RF-7, RF-12 |
| `examenes` | objeto por código | Definición de cada examen: código, modelo, bloque, grupo, ítems, opciones, asignatura, convocatoria, clave y clave en texto. | RF-1, RF-6, RF-12, RF-13 |
| `hojas` | lista | Una entrada por hoja leída, con documento, página, huella, código, DNI guardado, respuestas, clave, aciertos, fallos, blancos, nota, estado, incidencias y control. | RF-2, RF-4, RF-5, RF-7, RF-8, RF-13, RF-14, RF-15 |
| `errores` | lista | Hojas o documentos no leídos con su motivo. | RF-2, RF-3, RF-14, RF-16 |
| `pendientes` | lista | Respuestas o DNI pendientes de revisión con hoja, campo, motivo, opciones y recorte. | RF-3, RF-4, RF-5, RF-9 |
| `dni_repetidos` | lista | DNI repetidos dentro de un grupo con sus documentos y exámenes afectados. | RF-13, RF-16 |
| `migracion` | objeto | Resultado de una migración automática cuando procede. | RF-19, RF-16 |

#### Ejemplo completo y válido de `datos.json`

```json
{
  "version": 2,
  "entrada": "escaneos",
  "config": {
    "opciones": "ABCD",
    "acierto": 1.0,
    "fallo": -0.3333333333,
    "blanco": 0.0,
    "nota_sobre": 10.0,
    "ponderacion": "igual",
    "pesos": {}
  },
  "examenes": {
    "A1": {
      "codigo": "A1",
      "modelo": "A",
      "bloque": 1,
      "grupo": "bloque_1",
      "items": 4,
      "opciones": "ABCD",
      "asignatura": "FÍSICA",
      "convocatoria": "EXAMEN ENERO",
      "clave": ["A", "B", "C", "D"],
      "clave_texto": "ABCD"
    }
  },
  "hojas": [
    {
      "hoja": "hoja1.png",
      "documento": "hoja1.png",
      "pagina": 1,
      "huella": "sha256:ejemplo-ficticio",
      "codigo": "A1",
      "dni": "12345678Z",
      "respuestas": ["A", "B", "C", "D"],
      "clave": ["A", "B", "C", "D"],
      "aciertos": 4,
      "fallos": 0,
      "blancos": 0,
      "nota": 10.0,
      "estado": "ok",
      "incidencias": [],
      "control": ".correctest/control/hoja1.png"
    }
  ],
  "errores": [],
  "pendientes": [],
  "dni_repetidos": [],
  "migracion": {
    "realizada": false,
    "origen": null
  }
}
```

Notas del ejemplo:

- `estado` usa claves estables internas (`ok`, `pendiente`, `sin_clave`); su texto visible se traduce desde i18n.
- Una hoja `pendiente` lleva `aciertos`, `fallos`, `blancos` y `nota` a `null` y sus dudas en `incidencias`/`pendientes`.
- Una hoja con corrección manual inválida conserva el resultado automático como provisional, registra la incidencia con su campo y valor guardado y no es computable para la nota final.
- Los DNI se muestran como texto escapado; nunca se interpretan como fórmulas.

### 2.2. Archivo de correcciones manuales `correcciones.csv`

Sigue siendo un CSV abierto y legible, con cabecera `hoja;campo;valor` para compatibilidad con revisiones existentes; se amplía con metadatos de asociación en columnas adicionales o en un archivo complementario versionado (documento, página, examen, huella, fecha de guardado). Cada corrección se asocia a documento, página, examen detectado y huella del contenido (CA-18.5).

- Entrada válida de respuesta: una letra de las opciones del examen o `blanco`; entrada de DNI: texto libre recortado en extremos, sin validación de formato ni letra.
- Valor inválido en fila bien formada: no se aplica, se registra incidencia y el campo se resalta en revisión (CA-9.6).
- Fila estructuralmente corrupta, cabecera incorrecta, delimitador o codificación inválidos, columnas ausentes: error de lectura, código 1 y resultados anteriores intactos (CA-9.9).
- Una corrección de hoja ausente se conserva sin bloquear; si el documento/página tiene otra huella o cambió el examen detectado, no se aplica y se registra incidencia de documento cambiado (CA-18.6).

### 2.3. Archivo de configuración y resumen

`correccion.toml` (o `examen.toml` en CLI) mantiene los campos actuales: `plantillas`, `opciones`, `acierto`, `fallo`, `blanco`, `nota_sobre`, `ponderacion`, `pesos`, `clave`/`claves`. `resumen.json` mantiene los contadores y añade la lista estructurada de incidencias por hoja conforme a CA-16.1:

```json
{
  "dni_repetidos": [],
  "hojas_leidas": 1,
  "corregidas": 1,
  "respuestas_por_revisar": 0,
  "dni_por_completar": 0,
  "hojas_con_error": [],
  "sin_clave": 0,
  "incidencias": [],
  "migracion": {"realizada": false, "origen": null}
}
```

## 3. Algoritmos en pseudocódigo

### 3.1. Recorrido de la entrada y generación de hojas

Cubre RF-2, RF-3 y RF-16.

```
FUNCIÓN iter_pages(entry_path):
    SI entry_path no existe:
        error_entrada(código=1)
    SI es carpeta:
        files ← archivos regulares directamente en entry_path, orden estable
        files ← excluir subdirectorios, enlaces simbólicos, ocultos (punto o atributo)
                y auxiliares del sistema
        SI no hay archivos visibles:
            error_entrada(código=1)
        admitted ← []
        PARA file EN files:
            SI extensión(file) es admitida (sin distinguir mayúsculas):
                admitted.append(file)
            SINO:
                registrar_error_documento(file, "formato no admitido")
        SI admitted está vacía:
            error_entrada(código=1)
        PARA file EN admitted:
            SI extensión = ".pdf":
                try:
                    pdf ← abrir PDF
                catch cifrado/sin páginas/dañado:
                    registrar_error_documento(file, motivo); CONTINUAR
                PARA page EN 0..pdf.page_count-1:
                    try:
                        imagen ← renderizar_gris(page)
                        YIELD (ident = file.name + "#" + (page+1), imagen)
                    catch página corrupta:
                        registrar_error_hoja(ident, motivo); CONTINUAR
            SINO imagen admitida JPG/JPEG/PNG/TIF/TIFF/BMP:
                try:
                    imagen ← leer_imagen(file)
                    YIELD (file.name, imagen)
                catch dañada:
                    registrar_error_documento(file, motivo)
    SINO SI es archivo:
        tratar como un único documento con las mismas reglas por página/formato
    SINO:
        error_entrada(código=1)

    // Si admitted existe pero todas las hojas fallan, el lote continúa:
    // se generan informe maestro, resumen e incidencias con los errores y código 2
```

### 3.2. Identificación, alineación y decisión de respuestas

Cubre RF-3, RF-4, RF-5 y RF-8.

```
FUNCIÓN read_sheet(imagen, plantillas):
    código ← detectar_marcas_esquina(imagen)       // modelo y bloque
    SI código es None:
        lanzar ErrorHoja("no se ven las marcas de las esquinas")
    SI código no está en plantillas configuradas:
        lanzar ErrorHoja("examen {código} no configurado")
    p ← plantillas[código]
    alineada ← alinear(imagen, p)                  // marcas + homografía de texto + ajuste local
    SI calidad de alineación < umbral o desplazamiento >= umbral:
        lanzar ErrorHoja("alineación deficiente; vuelve a escanear")
    respuestas ← []
    PARA cada pregunta q EN p.preguntas:
        rellenos ← medir_relleno(alineada, cajas[q])
        respuesta, motivo ← decidir(rellenos, p.opciones)
        respuestas.append((respuesta, motivo, rellenos, desplazamiento))
    dni, motivo_dni ← leer_dni(alineada, p)
    control ← imagen_anotada(alineada, respuestas, clave, p.opciones)
    DEVOLVER código, respuestas, dni, motivo_dni, control

FUNCIÓN decidir(rellenos, opciones):
    letras ← opciones + "X"
    PARA fila EN [rellenos[1], rellenos[0]]:       // prioridad fila inferior
        débiles ← existen v EN fila con VACIA < v < RELLENA
        SI débiles:
            DEVOLVER (None, "marca débil o parcial")
        marcadas ← [letras[i] si fila[i] >= RELLENA]
        SI marcadas está vacía:
            CONTINUAR
        opciones_marcadas ← marcadas sin "X"
        tiene_x ← "X" EN marcadas
        SI tiene_x Y opciones_marcadas no está vacía:
            DEVOLVER (None, "marcas incompatibles")
        SI tiene_x Y opciones_marcadas está vacía:
            DEVOLVER ("", None)                  // blanco por X
        SI longitud(opciones_marcadas) > 1:
            DEVOLVER (None, "varias opciones en la misma fila")
        DEVOLVER (opciones_marcadas[0], None)
    DEVOLVER ("", None)                          // ninguna fila marcada
```

### 3.3. DNI/NIE y DNI repetidos

Cubre RF-5, RF-8 y RF-13.

```
FUNCIÓN leer_dni(imagen_alineada, plantilla):
    ajustar cajas de NIE, dígitos y letra
    SI calidad de ajuste < umbral:
        DEVOLVER (None, "no se distinguen las casillas")
    marcas_nie ← leer_columna(plantilla.dni.nie)
    marcas_digitos ← [leer_columna(col) PARA col EN plantilla.dni.digitos]
    marcas_letra ← leer_columna(plantilla.dni.letra)
    SI alguna columna tiene marca débil o más de una marca:
        DEVOLVER (None, motivo)
    SI falta letra:
        DEVOLVER (None, "falta la letra")
    SI NIE marcado y también primer dígito, o número incompleto:
        DEVOLVER (None, "número incompleto")
    número ← concatenar dígitos
    prefijo ← "XYZ"[marca_nie] si existe NIE SINO ""
    letra_control ← letra marcada
    SI letra_control ≠ LETRAS_DNI[int(prefijo + número) % 23]:
        DEVOLVER (None, "la letra no cuadra con el número")
    DEVOLVER (prefijo + número + letra_control, None)

FUNCIÓN detectar_dni_repetidos(hojas, examenes):
    cuentas ← mapa vacío
    PARA hoja EN hojas:
        dni ← normalizar_dni(hoja.dni)             // strip + upper; conserva interiores
        SI dni = "" CONTINUAR
        grupo ← grupo_de_examen(examenes[hoja.codigo])  // "sin_bloque" o "bloque_N"
        cuentas[(dni, grupo)].append(hoja)
    PARA (dni, grupo), lista EN cuentas:
        SI longitud(lista) > 1:
            PARA hoja EN lista:
                añadir_incidencia(hoja, "dni_repetido",
                                  documentos=[...], bloque=grupo)
    DEVOLVER lista de DNI repetidos con sus documentos
```

### 3.4. Puntuación y nota final ponderada

Cubre RF-6, RF-7 y RF-12.

```
FUNCIÓN puntuar(respuestas, clave, cfg):
    SI alguna respuesta es None:
        DEVOLVER estado="pendiente", sin nota
    SI clave es None:
        DEVOLVER estado="sin_clave", sin nota, incidencia="falta_clave"
    aciertos ← fallos ← blancos ← 0
    puntos ← 0.0
    válidas ← 0
    PARA r, k EN zip(respuestas, clave):
        SI k = "-": CONTINUAR                 // pregunta anulada
        válidas += 1
        SI r = "":
            blancos += 1; puntos += cfg.blanco
        SINO SI r = k:
            aciertos += 1; puntos += cfg.acierto
        SINO:
            fallos += 1; puntos += cfg.fallo
    SI válidas = 0: error de configuración
    nota ← min(cfg.nota_sobre,
               max(0, puntos) / (válidas * cfg.acierto) * cfg.nota_sobre)
    DEVOLVER aciertos, fallos, blancos, round(nota, 2)

FUNCIÓN nota_final(alumno, códigos, examenes, cfg):
    modo, pesos ← validar_ponderacion(cfg, examenes)
    total ← peso ← 0.0
    PARA código EN códigos:
        valor ← alumno[código]
        SI valor no es numérico o no es nota definitiva:
            CONTINUAR
        SI modo = "igual": w ← 1.0
        SINO SI modo = "preguntas": w ← items_del_examen(código)
        SINO: w ← pesos.get(código, 1.0)
        SI w <= 0: CONTINUAR
        total += valor * w
        peso += w
    SI peso = 0: DEVOLVER ""
    DEVOLVER round(total / peso, 2)
```

Una nota es **definitiva** solo si la hoja está en estado `ok` y no tiene incidencias bloqueantes (`correccion_manual_invalida`, `dni_repetido` u otras definidas en el núcleo). Las celdas de alumnos aplican la precedencia `REPETIDO` > `Pendiente` > `Sin clave` > nota.

### 3.5. Corrección de un lote y recálculo

Cubre RF-1, RF-6, RF-8, RF-9, RF-10, RF-14, RF-15, RF-16, RF-18.

```
FUNCIÓN corregir(config_path, entrada, salida):
    cfg ← cargar_y_validar_config(config_path)       // error -> código 1, sin tocar resultados
    examenes ← cargar_examenes_y_claves(cfg)
    SI entrada y salida se solapan: error_configuración(código=1)
    bloquear(salida)
    try:
        preparar .correctest/ y migrar_legado(salida)   // si procede, RF-19
        correcciones ← leer_correcciones(...)            // malformado -> error código 1
        por_hoja ← []
        errores ← []
        pendientes ← []
        PARA ident, imagen EN iter_pages(entrada):
            try:
                hoja ← read_sheet(imagen, examenes)
            catch ErrorHoja e:
                errores.append({hoja: ident, motivo: e.motivo})
                CONTINUAR
            aplicar_correcciones_manuales(hoja, correcciones)   // válidas, inválidas, obsoletas
            calcular_estado_e_incidencias(hoja, cfg)
            control ← guardar_imagen_control(salida, ident, hoja)
            añadir a por_hoja / pendientes
        detectar_dni_repetidos(por_hoja, examenes)
        recalcular_computabilidad(por_hoja)
        resumen ← construir_resumen(por_hoja, errores, pendientes, cfg)
        datos ← construir_datos(cfg, examenes, por_hoja, errores, pendientes, resumen)
        escribir_atómicamente(.correctest/datos.json, resumen.json)
        exportar_resultados(salida, datos)             // maestro + individuales
        generar_pagina_revision(salida, pendientes, ...)
        DEVOLVER resumen
    finally:
        desbloquear(salida)

FUNCIÓN recalcular(salida, claves_nuevas, puntuación, ponderación):
    datos ← cargar_datos(salida)                     // error si no existe
    validar claves, puntuación y ponderación SOBRE COPIA, sin mutar archivos si falla
    actualizar config/examenes
    PARA hoja EN datos.hojas:
        conservar pendientes, errores e incidencias existentes
        recalcular estado y nota con respuestas y clave actualizadas
    detectar_dni_repetidos(datos.hojas, datos.examenes)
    regenerar maestro, individuales y resumen; escribir atómicamente
    DEVOLVER resumen
```

### 3.6. Migración de resultados antiguos

Cubre RF-19 y RNF-3.

```
FUNCIÓN migrar_legado(salida):
    detectar archivos técnicos reconocidos en la raíz:
        datos.json, resumen.json, correccion.toml, correcciones.csv, control/
    SI no hay ninguno:
        DEVOLVER sin_cambios
    preparar carpeta temporal de migración dentro de .correctest/
    PARA cada archivo técnico reconocido:
        SI es correcciones.csv y existe en destino:
            fusionar entradas:
                claves solo antiguas → conservar
                misma (documento, página, campo) en ambos → conservar la del archivo con fecha más reciente
        SINO SI existe en destino:
            conservar el archivo con fecha de modificación más reciente
        SINO:
            copiar al temporal
    mover imágenes de control y actualizar referencias en datos.json
    conservar en la raíz cualquier archivo ajeno desconocido
    validar que el temporal está completo; sustituir atómicamente
    SI falla cualquier paso:
        dejar estado antiguo o nuevo completo, nunca mezcla; informar error código 1
```

### 3.7. Lectura de respuestas correctas desde una hoja rellenada

Cubre RF-20 y reutiliza las reglas de RF-4 y RF-5.

```
FUNCIÓN read_key_sheet(ruta, plantillas_cargadas):
    SI extensión(ruta) no está en {pdf, png, jpg, jpeg, tif, tiff, bmp}:
        error("Formato no admitido")
    páginas ← páginas legibles de ruta (imagen = una; PDF = una página)
    SI número de páginas ≠ 1:
        error("La hoja debe contener una sola página")
    escaneo ← única página
    detectar marcas de esquina
    SI no hay marcas o el código no está en plantillas_cargadas:
        error("Plantilla no cargada o marcas no reconocidas")
    plantilla ← plantilla preparada del código detectado
    try:
        imagen, rellenos, desplazamientos, calidad ← reading.leer(escaneo, plantilla)
    except NoAlineada como error:
        error(error)
    comprobar DNI centinela:
        NIE vacío, letra vacía, 8 columnas de dígitos con un único 0 nítido,
        sin marcas débiles/dobles y con calidad de ajuste suficiente
        si no: error("El DNI debe ser 00000000 sin letra")
    respuestas ← []
    incidencias ← []
    PARA cada pregunta i y sus rellenos:
        letra, motivo ← reading.decidir(rellenos, opciones)
        SI letra es letra de opción válida:
            respuestas.append(letra)
        SINO:
            motivo ← "en blanco" si corresponde, "marcada con X" si corresponde,
                     o el motivo de duda de reading.decidir
            incidencias.append((i + 1, motivo))
    SI incidencias no está vacía:
        error("Preguntas a corregir antes de calcular notas: ...")
    DEVOLVER {código: secuencia de respuestas}
```

- La función no escribe archivos ni modifica el estado de resultados; solo devuelve la secuencia o lanza un error con los números de pregunta afectados.
- Si la lectura falla, la interfaz no cambia ningún campo; si tiene éxito, solo cambia el campo del examen detectado y espera a que la persona pulse corregir o recalcular.

### 3.8. Interfaz de escritorio: desplazamiento, texto y lema

Cubre RF-17 y RNF-6.

```
Al construir la aplicación:
    cabecera fija con:
        CorrecTest + "Automated Multiple-Choice Exam Correction for Higher Education"
        + autor + botones de idioma y Acerca de
    notebook fijo
    PARA cada pestaña:
        contenedor con Canvas + barra vertical + marco interior desplazable
        el marco interior se redimensiona al ancho visible del Canvas
    ventana.geometry = ancho y alto acotados por el tamaño de la pantalla
    ventana.minsize = tamaño mínimo que quepa en portátiles
    la pestaña «Corregir exámenes» usa el texto inicial exacto y los controles
    de respuestas correctas (archivo y hoja rellenada)
```

- Las etiquetas visibles usan «respuestas correctas»; los identificadores internos y de archivos conservan `clave`/`claves` y los estados `sin_clave`/`falta_clave`.
- El cambio de idioma reconstruye las pestañas con el mismo contenedor desplazable y conserva los campos, la selección de logo y los resultados cargados.

## 4. Decisiones técnicas justificadas y alternativa descartada

| ID | Decisión | Justificación | Alternativa descartada | RF |
|---|---|---|---|---|
| D1 | Paquete `correctest/` e identificadores en inglés; el proyecto antiguo `examen_omr/` queda fuera de la implementación actual y no se incluye en este repositorio | Cumple la constitución y deja una única implementación actual en `correctest/` | Mantener `examen_omr` y nombres en español: incumple la constitución | Todos |
| D2 | Separar `reading`, `correction`, `reports`, `review`, `keys`, `internals`, `template`; GUI/CLI como adaptadores | Principio 3: lógica sin tkinter ni consola; cada regla existe en un único módulo | Concentrar lectura, corrección, Excel y GUI en un módulo: acoplamiento y reglas duplicadas | RF-1 a RF-19 |
| D3 | Mantener OpenCV/numpy/pypdfium2/pypdf y alineación por marcas + homografía de texto + ajuste local; umbrales actuales | Reproduce la lectura actual probada con fotos giradas, degradadas y marcas débiles; todo local y libre | OCR/IA/visión externa o modelo estadístico: prohibido por la constitución y menos determinista | RF-2, RF-3, RF-4, RF-5 |
| D4 | Leer la definición de la plantilla desde los metadatos embebidos por 001 y usar sus opciones/geometría con prioridad sobre la configuración global | Evita desajustes entre plantilla y corrección; es el contrato de 001 | Deducir opciones del número de columnas o aplicar siempre la opción global: falla con plantillas A-B/A-C/A-E | RF-1, RF-3, RF-6 |
| D5 | Usar `datos.json` versionado como fuente técnica única y regenerar todos los entregables desde él | Permite recalcular sin releer escaneos y mantener formatos abiertos; versionar permite migrar | Excel como fuente de verdad o bases de datos ocultas: frágil y contrario a la constitución | RF-10, RF-14, RF-15, RF-19 |
| D6 | Modelo propio de estados e incidencias: estado de corrección independiente de la lista de incidencias; bloqueantes = corrección inválida y DNI repetido | Cumple CA-8.x, CA-13.x y permite combinar estados e incidencias sin perder información | Un único enum de estado: no distingue estado de corrección de incidencia ni permite varias incidencias por hoja | RF-8, RF-12, RF-13, RF-14 |
| D7 | Reglas de decisión con prioridad estricta: fila inferior si tiene cualquier marca; marca débil → pendiente; X+opción o varias opciones → pendiente; X sola → blanco; opción única → respuesta | Cumple RF-4 y evita adivinar en marcas incompatibles | Priorizar X sobre opciones o elegir la primera opción marcada: contradice la regla de no adivinar | RF-4, RF-8 |
| D8 | Puntuación con nota limitada superiormente a `nota_sobre` y redondeo a 2 decimales; preguntas `-` fuera del cálculo; acierto/nota máxima > 0 | Cumple RF-7 y evita notas superiores a la máxima con valores configurados extremos | Mantener fórmula actual sin tope superior: incumple CA-7.4 | RF-7 |
| D9 | Ponderación validada antes de mutar: modos `igual`, `preguntas`, `manual`; pesos desconocidos, negativos, no finitos o suma total cero → error; solo notas definitivas | Cumple RF-12 y evita modificar resultados ante configuración inválida | Calcular con pesos inválidos o incluir notas provisionales: resultados engañosos | RF-12, RF-8 |
| D10 | Correcciones manuales en CSV abierto con asociación a documento, página, examen y huella; fusión por entradas y preservación de correcciones obsoletas | Cumple RF-9, RF-18 y RNF-4; permite sobrevivir a reejecuciones y detectar documentos cambiados | Clave por nombre de archivo y campo únicamente: una hoja sustituida recibe corrección ajena sin aviso | RF-9, RF-18, RF-19 |
| D11 | Página de revisión servida solo por servidor local en 127.0.0.1 con token aleatorio, validación de cabecera, tamaño y UTF-8; descarga en modo archivo local | Permite guardar en `.correctest/` desde navegador sin red externa; cumple RNF-2 y RNF-3 | Servidor accesible en red o abrir solo `file://`: no puede guardar o expone datos personales | RF-9, RF-17, RNF-2 |
| D12 | Escritura atómica en carpeta temporal + sustitución y bloqueo de la carpeta de resultados durante corregir/recalcular/migrar | Cumple RNF-3: un fallo o dos procesos no dejan resultados mezclados | Escritura directa sobre `datos.json`/informes: un corte deja estado corrupto o mezcla versiones | RF-10, RF-14, RF-15, RF-18, RF-19, RNF-3 |
| D13 | Informes en Excel con OpenPyXL: DNI y textos manuales escritos como cadenas literales escapadas, nunca como fórmulas; nombres de hojas saneados y únicos sin distinguir mayúsculas | Cumple RF-14, RF-15 y RNF-4; evita inyección de fórmulas y rutas peligrosas | Escribir texto tal cual en celdas o usar el DNI literal como nombre: riesgo de fórmulas y colisiones | RF-14, RF-15 |
| D14 | Códigos de salida fijos: 0 lote completo; 2 pendiente de revisión/incidencias; 1 error de configuración/entrada/formato; el adaptador CLI captura errores de parseo y devuelve 1 | Cumple RF-16 y unifica el contrato de automatización | Dejar que `argparse` devuelva 2 o lanzar excepciones no controladas: confunde código de revisión con error de configuración | RF-16, RF-18 |
| D15 | Migración automática con fusión por entradas de correcciones, conservación del archivo técnico más reciente por fecha y sustitución atómica | Cumple RF-19 y conserva trabajo manual sin mezclar estados | Mover archivos sobrescribiendo o descartar la carpeta antigua: pérdida de correcciones o estado mixto | RF-19, RNF-3 |
| D16 | Aplicación con trabajo en hilo/cola y barra de progreso; los errores se muestran sin congelar la ventana y no se bloquea la corrección por falta de Tk en tests | Cumple RF-17 y RNF-9; mantiene pruebas de núcleo independientes de la interfaz | Ejecutar la corrección en el hilo principal o acoplar reglas a la GUI: ventana congelada y tests frágiles | RF-17, RNF-6 |
| D17 | i18n obligatorio en todos los textos visibles —interfaz, CLI, revisión, informes, estados e incidencias— en castellano, euskara e inglés, con la excepción del lema de marca fijo en inglés | Cumple RNF-6 y la constitución; estados/incidencias se guardan con claves estables y se traducen al mostrar | Literales en castellano en el núcleo o en los informes: incumple la constitución y rompe el cambio de idioma; traducir el lema: incumple la identidad de marca | RF-7, RF-8, RF-9, RF-14, RF-15, RF-17, RF-20, RNF-6 |
| D18 | Lectura de la hoja de respuestas correctas en el núcleo (`reading.py` + `keys.py`) y adaptador fino en `gui.py`; formatos raster/PDF admitidos por el lector existente y PDF de una página | Reutiliza alineación, DNI y reglas de lectura ya probadas, mantiene la lógica fuera de la interfaz y no añade dependencias | Leer la hoja solo en la GUI o aceptar claves parciales: duplica reglas y puede dar notas con respuestas incompletas | RF-20 |
| D19 | Texto visible «respuestas correctas» con identificadores internos y formatos `clave`/`claves`/`sin_clave`/`falta_clave` estables | Mejora la comprensión sin romper `examen.toml`, `correccion.toml`, JSON, estados guardados ni la CLI | Renombrar también claves internas y formatos: rompe compatibilidad con versiones anteriores y migraciones | RF-11, RF-17, RF-20, RNF-6 |
| D20 | Barra vertical en ambas pestañas mediante `Canvas` + `Scrollbar` y geometría de ventana calculada desde la pantalla | Mantiene accesibles todos los controles en portátiles sin recortar el contenido ni depender de una resolución concreta | Confiar en el tamaño fijo 1140×980 o en el redimensionado manual: oculta el botón «Corregir exámenes» en pantallas bajas | RF-17 |
| D21 | Análisis de ítems ampliado con KR-20 de varianza poblacional y columna de avisos: discriminación baja < 0,20 y opción incorrecta con 0 elecciones; resumen de fiabilidad bajo la tabla por examen | Aprovecha los datos ya calculados y añade valor psicométrico sin dependencias ni cambios de formato externo | Omitir fiabilidad o usar umbrales no documentados: la memoria i3lab y los informes perderían la mejora diferencial | RF-14 |

## 5. Estrategia de tests

### 5.1. Niveles y organización

| Nivel | Archivo(s) | Qué se prueba | RF |
|---|---|---|---|
| Unitario de lectura | `tests/test_reading.py` | Reglas RF-4 con todas las combinaciones: fila inferior prioritaria, blanca, X sola, X+opción, múltiples opciones, marca débil, fila superior con X, rotaciones, degradación, sombras, ruido; DNI/NIE válidos e inválidos con sus motivos | RF-3, RF-4, RF-5 |
| Unitario de entrada y plantillas | `tests/test_reading.py`, `tests/test_correction.py` | Carpetas con subdirectorios, enlaces, ocultos y auxiliares; extensiones mayúsculas; mezcla PDF/imágenes; PDF multipágina, cifrado, vacío, página corrupta; archivo no admitido; entrada vacía; plantilla no preparada/repetida | RF-1, RF-2, RF-3 |
| Unitario de claves | `tests/test_keys.py` | Normalización, clave vacía/interrogantes, longitudes, caracteres inválidos, opciones de plantilla; los cinco formatos de archivo; códigos desconocidos; duplicados idénticos/contradictorios; error atómico | RF-6, RF-11 |
| Lectura de respuestas correctas desde hoja | `tests/test_keys.py`, `tests/test_reading.py` | DNI centinela `00000000` sin letra; PDF de una página e imágenes PNG/JPG/JPEG/TIFF/BMP; extracción de todas las preguntas; rechazo de DNI distinto, letra/NIE, pregunta en blanco, X, doble marca, X+opción, marca débil, PDF multipágina y plantilla no cargada; campos sin cambios | RF-20 |
| GUI y textos | `tests/test_idiomas.py`, `tests/test_interfaz.py`, `tests/test_cli_generate.py` | Texto inicial exacto, terminología «respuestas correctas», etiquetas traducidas en es/eu/en, barra vertical, ventana adaptativa, lema fijo en inglés y conservación de estado al cambiar idioma | RF-17, RF-20, RNF-6 |
| Unitario de corrección y estados | `tests/test_correction.py` | Puntuación, anuladas, topes, valores inválidos; estados e incidencias; correcciones manuales válidas/inválidas/obsoletas; DNI repetidos por bloque y sin bloque; recálculo sin releer | RF-1, RF-4, RF-5, RF-6, RF-7, RF-8, RF-9, RF-10, RF-12, RF-13, RF-18 |
| Unitario de ponderación | `tests/test_reports.py` | Modos igual/preguntas/manual, pesos 0, valores por defecto, suma cero, negativos/no finitos/desconocidos, redondeo, solo notas definitivas, explicación en el maestro | RF-12, RF-8, RF-13 |
| Informes | `tests/test_reports.py` | Libro maestro: pestañas, filas, precedencia, análisis de ítems con dificultad/discriminación, fiabilidad KR-20, avisos de discriminación baja y distractores sin elecciones, exclusión de no definitivas, incidencias, ausencia de filas obsoletas; informes individuales por bloque/sin bloque, nombres únicos saneados, imagen incrustada, textos escapados | RF-14, RF-15, RF-8, RF-13 |
| Revisión | `tests/test_review.py` | HTML con pendientes, recortes, DNI libre, resaltado de correcciones inválidas y DNI repetidos; servidor en 127.0.0.1 con token, 403/400, límite de tamaño, guardado atómico; página local descarga | RF-9, RF-13, RNF-2, RNF-3 |
| CLI | `tests/test_cli.py` | `grade`/`recalcular`; defaults; opciones; códigos 0/1/2; errores de argumentos; resumen; redacción de mensajes traducidos | RF-1, RF-10, RF-16, RF-18 |
| GUI | `tests/test_gui.py` | Campos, plantillas, respuestas correctas, carga desde hoja, puntuación y ponderación; validaciones; hilo/progreso; tabla de notas; botón revisar; recálculo; apertura de carpeta; barra vertical y ventana adaptativa; cambio de idioma conservando estado y lema fijo; omisión controlada si no hay Tk | RF-11, RF-17, RF-18, RF-20, RNF-6, RNF-9 |
| Migración e integridad | `tests/test_migration.py`, `tests/test_correction.py` | Migración de archivos antiguos a `.correctest`, fusión de correcciones por entrada y fecha, referencias de control, estado atómico, bloqueo concurrente, conservación de archivos ajenos y correcciones | RF-18, RF-19, RNF-3, RNF-4 |
| Integración y extremo a extremo | `tests/test_integration.py` | Lote ficticio completo con varios modelos/bloques, 2-5 opciones, sin bloque, con/sin clave, DNI repetidos, revisión manual y recálculo; plantillas generadas por 001 incluidas las de hasta 50 preguntas; lectura de respuestas correctas desde hoja; condiciones desfavorables; informe maestro e individuales; códigos de salida | RF-1 a RF-20, RNF-5, RNF-8 |

### 5.2. Datos y enfoque

- **Datos ficticios:** todos los DNI, nombres y hojas usados en pruebas son inventados; no se versionan imágenes reales ni resultados con datos personales (constitución, principios 4 y 5). `resultados/` y `.correctest/` están excluidos del repositorio.
- **Simulaciones de escaneo:** se reutilizan hojas generadas por 001 y los simuladores de degradación, rotación, relleno y DNI existentes; se cubren fotos torcidas, marcas débiles, dobles marcas, X+opción y páginas multipágina.
- **Pruebas de reejecución:** se corrige dos veces la misma carpeta y se comprueba que las correcciones manuales sobreviven, que los informes obsoletos desaparecen y que los cambios de DNI o claves se aplican correctamente.
- **Pruebas de errores:** configuración inválida, clave inválida, carpeta de resultados inexistente, archivo de correcciones malformado, datos de versión anterior, fallo de escritura y bloqueo concurrente; en todos se comprueba que no se modifican resultados previos.
- **Pruebas de aislamiento:** el núcleo se importa y ejecuta sin tkinter; las pruebas de núcleo no abren ventanas; las de GUI se omiten de forma explícita si Tk no está disponible.
- **Comando de verificación:** `python -m pytest -q` debe pasar entero antes de cerrar cada tarea (constitución, principio 4). No hay linter ni formateador configurado.

### 5.3. Matriz de trazabilidad RF → módulos, decisiones y pruebas

| RF | Módulos | Decisiones | Pruebas |
|---|---|---|---|
| RF-1. Alcance y configuración | `correction.py`, `template.py`, `cli.py`, `gui.py` | D1, D2, D4, D5, D14 | configuración válida/inválida; plantillas preparadas/repetidas; salida dentro de entrada; CLI/GUI |
| RF-2. Entrada y tratamiento por hoja | `correction.py`, `template.py` | D2, D3, D14 | recorrido de carpetas, ignored files, PDF multipágina/cifrado/corrupto, formatos no admitidos, todas las hojas fallidas |
| RF-3. Identificación y lectura | `reading.py`, `template.py`, `correction.py` | D3, D4 | alineación, marcas, código no configurado, rotación/degradación, imagen de control |
| RF-4. Reglas de lectura | `reading.py` | D3, D7 | combinaciones de filas, X, opciones, marcas débiles y compatibilidad con hoja generada |
| RF-5. DNI/NIE | `reading.py`, `correction.py` | D3, D6, D10 | DNI/NIE válidos, incompletos, letra incorrecta, dudas, corrección manual y ausencia de DNI |
| RF-6. Claves | `correction.py`, `keys.py`, `template.py` | D4, D9 | normalización, longitudes, opciones de plantilla, vacía/interrogantes, error atómico |
| RF-7. Puntuación | `correction.py` | D8 | acierto/fallo/blanco, anuladas, nota máxima, valores inválidos |
| RF-8. Estados e incidencias | `correction.py`, `reports.py`, `i18n.py` | D6, D8, D9, D17 | estados, incidencias múltiples, precedencia, bloqueantes, provisional |
| RF-9. Revisión y correcciones | `correction.py`, `review.py`, `gui.py` | D10, D11, D17 | HTML, servidor local, token, guardado, valores inválidos, retirar corrección, DNI repetido |
| RF-10. Recálculo | `correction.py`, `reports.py`, `internals.py` | D5, D9, D12, D14 | sin releer escaneos, sin reaplicar correcciones nuevas, errores sin mutar, regenerar todo |
| RF-11. Carga de respuestas correctas desde archivo | `keys.py`, `gui.py` | D2, D17, D19 | cinco formatos, códigos desconocidos, duplicados, error atómico, campos sin cambios |
| RF-12. Nota final y ponderación | `reports.py`, `correction.py` | D6, D9, D17 | modos, pesos, notas definitivas, redondeo, explicación, configuración inválida |
| RF-13. DNI repetidos | `correction.py`, `reports.py` | D6, D9, D10 | mismo/otro bloque, modelos distintos, sin bloque, marca REPETIDO, resolución, resumen |
| RF-14. Informe maestro | `reports.py` | D5, D10, D13, D17, D21 | cinco pestañas, precedencia, análisis de ítems con fiabilidad y avisos, incidencias, sin datos obsoletos, escape |
| RF-15. Informes individuales | `reports.py` | D10, D13, D17 | agrupación por bloque/sin bloque, nombres, contenido, imagen, estados e incidencias |
| RF-16. Resumen y códigos | `correction.py`, `cli.py` | D14 | resumen estructurado, códigos 0/1/2, recálculo y errores |
| RF-17. Flujo de escritorio | `gui.py`, `i18n.py` | D2, D11, D16, D17, D19, D20 | campos, validaciones, progreso, resumen, revisión, recálculo, idioma, barra vertical, ventana adaptativa, texto inicial, terminología y lema |
| RF-18. Repetición y conservación | `correction.py`, `internals.py` | D5, D10, D12 | reejecución, preservación, archivos obsoletos, claves guardadas |
| RF-19. Migración | `internals.py`, `correction.py` | D5, D12, D15 | archivos antiguos, fusión, fechas, referencias, fallo atómico, estado mixto |
| RF-20. Respuestas correctas desde hoja | `reading.py`, `keys.py`, `gui.py`, `i18n.py` | D2, D7, D17, D18, D19 | centinela DNI, formatos, extracción estricta, incidencias por pregunta, campos sin cambios, éxito selectivo |
| RNF-2, RNF-3, RNF-6, RNF-8, RNF-9 | `review.py`, `internals.py`, `i18n.py`, `cli.py`, `gui.py` | D11, D12, D16, D17 | privacidad, bloqueo/atomicidad, traducción, equivalencia CLI/GUI, errores claros |

## 6. Cumplimiento de la constitución

| Principio | Cómo lo respeta este plan |
|---|---|
| 1. Stack simple, local y libre | OpenCV/numpy/pypdfium2/pypdf/reportlab/pillow/openpyxl y biblioteca estándar; sin red, IA ni servicios externos; revisión solo en 127.0.0.1. |
| 2. La spec manda | Cada RF-1 a RF-20 tiene módulo, decisión y prueba en la matriz; los cambios que superan el comportamiento actual (tope de nota, reglas de X+opción, estados, correcciones por huella, códigos de salida, migración atómica, lectura de hoja de respuestas correctas y hasta 50 preguntas) están exigidos por la spec. |
| 3. La lógica no depende de la interfaz | `reading`, `correction`, `reports`, `keys`, `template`, `review` e `internals` son núcleo sin tkinter ni impresión; GUI/CLI solo adaptan y presentan. |
| 4. Sin pruebas verdes, no hay terminado | La sección 5 cubre todos los RF, casos límite y condiciones desfavorables; cada corrección aporta prueba; datos ficticios; `python -m pytest -q` como puerta. |
| 5. Datos personales y persistencia | Archivos abiertos JSON/CSV/Excel/HTML; nunca se modifican escaneos ni plantillas; correcciones separadas y persistentes; no salen del equipo; directorios de resultados excluidos del repositorio. |
| 6. Idioma: código en inglés, mensajes y documentos en tres idiomas | Paquete `correctest/` e identificadores en inglés; claves estables traducidas en i18n para interfaz, CLI, revisión, informes y estados (D17). La terminología visible usa «respuestas correctas» (D19) y el lema de marca fijo en inglés se ampara en la excepción expresa de la constitución. |
