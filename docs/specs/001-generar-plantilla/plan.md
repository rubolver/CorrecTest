# Plan técnico — 001-generar-plantilla

- **Especificación:** [spec.md](./spec.md) (`001-generar-plantilla`)
- **Gobierna:** [Constitución de CorrecTest](../../constitution.md)
- **Alcance:** implementar la generación de una plantilla de hoja de respuestas en PDF, desde la aplicación de escritorio y desde la línea de órdenes, reproduciendo el comportamiento funcional actual de CorrecTest y cumpliendo la especificación 001 y la constitución.
- **Restricción de este documento:** no incluye código de producción; solo arquitectura, modelo de datos, pseudocódigo, decisiones y estrategia de pruebas.

> **Nota sobre «algoritmo de cálculo de racha»:** CorrecTest no gestiona hábitos ni calcula rachas. Ese apartado de la plantilla de ejemplo no aplica al dominio de esta especificación. En su lugar se documentan en pseudocódigo los cálculos propios de 001: la validación y normalización de parámetros, el reparto de preguntas en columnas y el ajuste de textos a las líneas disponibles.

## 1. Estructura de módulos

La constitución exige que el paquete y los nombres técnicos públicos sean `correctest` y sus derivados, con identificadores, docstrings y comentarios en inglés. La implementación actual está en `correctest/`. La columna «Referencia histórica» recuerda los módulos del proyecto antiguo `examen_omr`; ese proyecto no forma parte de la implementación actual ni se incluye en este repositorio.

| Módulo (`correctest/`) | Referencia histórica (`examen_omr/`, archivado) | Responsabilidad | RF que cubre |
|---|---|---|---|
| `design.py` | `diseno.py` | Constantes de dominio compartidas: modelos A-F, bloques 1-4, opciones A-E, geometría de la rejilla y de las casillas de DNI/NIE, posiciones y codificación de las marcas de esquina. Sin dependencia de interfaz. | RF-1, RF-4, RF-5, RF-6 |
| `drawing.py` | `dibujo.py` | Primitivas de dibujo sobre PDF: marcas de esquina, casillas de DNI/NIE y rótulos traducidos, texto y rectángulos. Compartido con la preparación de hojas existente. | RF-2, RF-4, RF-5, RF-6, RNF-6 |
| `generator.py` | `generador.py` | Núcleo de generación: validación y normalización de parámetros, distribución de ítems, cálculo de cajas, ajuste de líneas, construcción del layout, metadatos y escritura del PDF. No importa tkinter ni imprime en consola. | RF-1 a RF-9 en su parte de cálculo y salida |
| `template.py` | `plantilla.py` | Consumidor del contrato generado: lectura de la definición embebida en el PDF, carga de la plantilla y detección de marcas para la corrección 002. No se modifica en esta funcionalidad salvo adaptar la lectura al contrato y a los nombres. | RF-6, RNF-9 |
| `i18n.py` + `i18n_eu.py` + `i18n_en.py` | `i18n.py`, `i18n_eu.py`, `i18n_en.py` | Catálogo de castellano, euskara e inglés, idioma activo, instrucciones por defecto y selección de idioma. Incluye los textos fijos de la hoja y los mensajes de CLI. | RF-2, RF-3, RF-5, RF-7, RF-8, RNF-6 |
| `cli.py` | `cli.py` | Adaptador de línea de órdenes: subcomando de generación, parámetros, opción de idioma, códigos de salida y mensajes. No contiene reglas de generación. | RF-1, RF-8, RF-9 |
| `gui.py` | `gui.py` | Adaptador de escritorio: pestaña «Generar plantilla», valores iniciales, selector de ruta, acciones, confirmación/errores, cambio de idioma y apertura del PDF. No duplica reglas del núcleo. | RF-1, RF-3, RF-7, RF-9, RNF-6 |
| `resources.py` y `correctest/recursos/logo_EHU.png` | `recursos.py` y `correctest/recursos/logo_EHU.png` | Localización del logo institucional y del catálogo de recursos en ejecución normal y empaquetada. | RF-2, RF-9 |
| `tests/test_generator.py`, `tests/test_drawing.py`, `tests/test_i18n.py`, `tests/test_cli_generate.py`, `tests/test_gui_generate.py` | `tests/test_generador.py`, `tests/test_idiomas.py`, `tests/test_interfaz.py`, `tests/simular.py` | Pruebas automatizadas por nivel según la sección 6. | RF-1 a RF-9 |

### Relación entre capas

```
gui.py / cli.py  ──llaman──▶  generator.py  ──usa──▶  design.py
      │                           │                  drawing.py
      │                           ▼                  i18n.py
      └── traducen con i18n.py    PDF + layout JSON   resources.py
                                  │
                                  ▼
                              template.py (corrección 002)
```

- `generator.py` es el único lugar donde viven las reglas de generación (constitución, principio 3).
- `gui.py` y `cli.py` solo construyen la petición, llaman al núcleo y presentan el resultado.
- `template.py` consume el contrato sin duplicar reglas de generación.
- La definición embebida y la geometría de `design.py` son el contrato compartido con la corrección 002.

## 2. Modelo de datos JSON

### 2.1. Petición de generación (entrada al núcleo)

| Campo | Tipo | Regla | RF |
|---|---|---|---|
| `model` | texto | Uno de `A`..`F`; se recorta y pasa a mayúsculas antes de validar. Por defecto `A`. | RF-1, RF-2 |
| `block` | entero o nulo | `1`..`4` o nulo («sin bloque»). Por defecto `1` en la aplicación y nulo en la línea de órdenes. | RF-1, RF-2, RF-6 |
| `items` | entero | `1`..`50`. Por defecto `30` (`DEFAULT_ITEMS = 30`, `MAX_ITEMS = 50`). | RF-1, RF-4 |
| `option_count` | entero | `2`..`5`; genera las letras `A`..hasta la opción indicada y añade siempre `X`. Por defecto `4`. | RF-1, RF-4 |
| `subject` | texto opcional | Se recorta, se pasa a mayúsculas y se omite si queda vacío. | RF-2 |
| `date_or_session` | texto opcional | Igual que `subject`; se imprime debajo de él. | RF-2 |
| `instructions` | lista de líneas o texto | Se recortan las líneas y se descartan las vacías; si no queda ninguna se usan las instrucciones por defecto del idioma activo. | RF-3 |
| `language` | texto | `es`, `eu` o `en`. En la aplicación, idioma activo; en la CLI, opción con valor por defecto `es`. | RF-2, RF-3, RF-5, RF-8, RNF-6 |
| `output_path` | ruta | Obligatoria y no vacía. La aplicación añade o sustituye la extensión por `.pdf` si falta; la CLI respeta la ruta exacta. | RF-1, RF-7, RF-8 |
| `logo_path` | ruta opcional | Si falta o está vacío, se usa `correctest/recursos/logo_EHU.png`. Si se indica, debe ser PNG, JPG o JPEG legible; la imagen se incorpora al PDF. | RF-2, RF-7, RF-8, RF-9 |

### 2.2. Definición de la hoja embebida en el PDF (`layout`)

El PDF generado guarda la definición de la hoja en sus metadatos, con el prefijo de versión del formato (`CORRECTEST_LAYOUT_V1:`) seguido de JSON compacto. `template.py` lee esa definición para que la corrección se adapte sin intervención manual.

| Campo | Tipo | Significado | RF |
|---|---|---|---|
| `version` | entero | Versión del formato de definición. | RF-6 |
| `tipo` | texto | Identificador del tipo de documento (`examen-omr-plantilla` en el contrato actual). | RF-6 |
| `modelo` | texto | Letra de modelo de `A` a `F`. | RF-1, RF-2, RF-6 |
| `bloque` | entero o `null` | Bloque `1`..`4` o `null` para «sin bloque». | RF-1, RF-2, RF-6 |
| `codigo` | texto | Código interno de identificación, por ejemplo `B2`. En «sin bloque» usa el código del bloque 1 del mismo modelo a efectos de marcas; la ausencia de bloque queda en `bloque: null`. | RF-2, RF-6 |
| `opciones` | texto | Letras de opciones, por ejemplo `AB` o `ABCDE`; la `X` no se guarda como opción elegible. | RF-1, RF-4, RF-6 |
| `items` | entero | Número de preguntas. | RF-1, RF-4, RF-6 |
| `asignatura` | texto | Asignatura normalizada a mayúsculas, o cadena vacía. | RF-2, RF-6 |
| `convocatoria` | texto | Fecha o convocatoria normalizada a mayúsculas, o cadena vacía. | RF-2, RF-6 |
| `instrucciones` | lista de textos | Instrucciones efectivas, ya normalizadas o por defecto. | RF-3, RF-6 |
| `preguntas` | lista | Una entrada por ítem; cada una contiene dos filas y cada fila una caja `[x0, y0, x1, y1]` por opción más la caja `X`. Coordenadas en puntos PDF con origen arriba a la izquierda. | RF-4, RF-5, RF-6 |
| `dni.nie` | lista de cajas | Tres cajas para el prefijo X, Y, Z. | RF-5, RF-6 |
| `dni.digitos` | lista de columnas | Ocho columnas de diez cajas, una por dígito 0-9. | RF-5, RF-6 |
| `dni.letra` | lista de cajas | 23 cajas para la letra de control. | RF-5, RF-6 |
| `zona_dni` | caja | Rectángulo `[x0, y0, x1, y1]` de la zona de DNI/NIE. | RF-5, RF-6 |

### 2.3. Ejemplo válido

Configuración mínima: modelo B, bloque 2, 1 ítem, 2 opciones (A-B), asignatura «Física», convocatoria «Examen enero», instrucción personalizada. El ejemplo es JSON válido; las matrices de DNI se muestran completas porque su forma forma parte del contrato. En configuraciones reales `preguntas` crece hasta 50 entradas y `items`/`opciones` reflejan los valores solicitados. La ruta del logo no se guarda en el JSON de layout: el logo queda incorporado en el PDF y la definición conserva la misma estructura.

```json
{"version":1,"tipo":"examen-omr-plantilla","modelo":"B","bloque":2,"codigo":"B2","opciones":"AB","items":1,"asignatura":"FÍSICA","convocatoria":"EXAMEN ENERO","instrucciones":["Marca una sola opción."],"preguntas":[[[[112.1,253.4,120.6,261.9],[131.4,253.4,139.9,261.9],[150.7,253.4,159.2,261.9]],[[112.1,268.1,120.6,276.6],[131.4,268.1,139.9,276.6],[150.7,268.1,159.2,276.6]]]],"dni":{"nie":[[100,717.0,108.5,725.5],[100,727.5,108.5,736.0],[100,738.0,108.5,746.5]],"digitos":[[[124,717.0,132.5,725.5],[124,727.5,132.5,736.0],[124,738.0,132.5,746.5],[124,748.5,132.5,757.0],[124,759.0,132.5,767.5],[124,769.5,132.5,778.0],[124,780.0,132.5,788.5],[124,790.5,132.5,799.0],[124,801.0,132.5,809.5],[124,811.5,132.5,820.0]],[[141,717.0,149.5,725.5],[141,727.5,149.5,736.0],[141,738.0,149.5,746.5],[141,748.5,149.5,757.0],[141,759.0,149.5,767.5],[141,769.5,149.5,778.0],[141,780.0,149.5,788.5],[141,790.5,149.5,799.0],[141,801.0,149.5,809.5],[141,811.5,149.5,820.0]],[[158,717.0,166.5,725.5],[158,727.5,166.5,736.0],[158,738.0,166.5,746.5],[158,748.5,166.5,757.0],[158,759.0,166.5,767.5],[158,769.5,166.5,778.0],[158,780.0,166.5,788.5],[158,790.5,166.5,799.0],[158,801.0,166.5,809.5],[158,811.5,166.5,820.0]],[[175,717.0,183.5,725.5],[175,727.5,183.5,736.0],[175,738.0,183.5,746.5],[175,748.5,183.5,757.0],[175,759.0,183.5,767.5],[175,769.5,183.5,778.0],[175,780.0,183.5,788.5],[175,790.5,183.5,799.0],[175,801.0,183.5,809.5],[175,811.5,183.5,820.0]],[[192,717.0,200.5,725.5],[192,727.5,200.5,736.0],[192,738.0,200.5,746.5],[192,748.5,200.5,757.0],[192,759.0,200.5,767.5],[192,769.5,200.5,778.0],[192,780.0,200.5,788.5],[192,790.5,200.5,799.0],[192,801.0,200.5,809.5],[192,811.5,200.5,820.0]],[[209,717.0,217.5,725.5],[209,727.5,217.5,736.0],[209,738.0,217.5,746.5],[209,748.5,217.5,757.0],[209,759.0,217.5,767.5],[209,769.5,217.5,778.0],[209,780.0,217.5,788.5],[209,790.5,217.5,799.0],[209,801.0,217.5,809.5],[209,811.5,217.5,820.0]],[[226,717.0,234.5,725.5],[226,727.5,234.5,736.0],[226,738.0,234.5,746.5],[226,748.5,234.5,757.0],[226,759.0,234.5,767.5],[226,769.5,234.5,778.0],[226,780.0,234.5,788.5],[226,790.5,234.5,799.0],[226,801.0,234.5,809.5],[226,811.5,234.5,820.0]],[[243,717.0,251.5,725.5],[243,727.5,251.5,736.0],[243,738.0,251.5,746.5],[243,748.5,251.5,757.0],[243,759.0,251.5,767.5],[243,769.5,251.5,778.0],[243,780.0,251.5,788.5],[243,790.5,251.5,799.0],[243,801.0,251.5,809.5],[243,811.5,251.5,820.0]]],"letra":[[300,717,308.5,725.5],[330,717,338.5,725.5],[360,717,368.5,725.5],[390,717,398.5,725.5],[420,717,428.5,725.5],[450,717,458.5,725.5],[300,733,308.5,741.5],[330,733,338.5,741.5],[360,733,368.5,741.5],[390,733,398.5,741.5],[420,733,428.5,741.5],[450,733,458.5,741.5],[300,749,308.5,757.5],[330,749,338.5,757.5],[360,749,368.5,757.5],[390,749,398.5,757.5],[420,749,428.5,757.5],[450,749,458.5,757.5],[300,765,308.5,773.5],[330,765,338.5,773.5],[360,765,368.5,773.5],[390,765,398.5,773.5],[420,765,428.5,773.5]]},"zona_dni":[80,683,500,828]}
```

**Lectura del ejemplo:** `preguntas` contiene una pregunta; sus dos filas tienen tres cajas cada una (A, B y X). `dni.digitos` contiene 8 columnas de 10 cajas; `dni.nie` contiene 3 cajas y `dni.letra` 23. Las coordenadas son las mismas que usa el dibujo para que la corrección pueda localizar cada casilla.

> Nota de compatibilidad: en el ejemplo, `digitos` tiene 8 columnas × 10 cajas. Esta estructura se mantiene desde el proyecto antiguo y debe conservarse exactamente en `correctest/` para que `template.py` y la especificación 002 sigan leyendo los PDF generados.

## 3. Algoritmos en pseudocódigo

### 3.1. Validación y normalización de la petición

Cubre RF-1, RF-2, RF-3, RF-4, RF-8 y RF-9.

```
FUNCIÓN normalize_request(request, channel, active_language):
    model ← trim(upper(request.model))
    SI model no está en ["A","B","C","D","E","F"]:
        error("El modelo debe ser una letra de A a F")

    SI request.block es nulo O trim(request.block) = "":
        block ← nulo
    SINO:
        SI request.block no es entero O entero fuera de 1..4:
            error("El bloque debe ser un número de 1 a 4")
        block ← entero(request.block)

    SI request.items no es entero O entero fuera de 1..50:
        error("La cantidad de ítems debe estar entre 1 y 50")
    items ← entero(request.items)

    SI request.option_count es entero:
        n ← entero(request.option_count)
    SINO SI request.option_count es texto con forma de número:
        n ← entero(request.option_count)
    SINO SI request.option_count son letras válidas "AB".."ABCDE":
        n ← longitud(request.option_count)       // compatibilidad del núcleo
    SI n fuera de 2..5:
        error("Las opciones deben estar entre 2 y 5")
    options ← "ABCDE"[0..n-1]

    subject ← trim(upper(request.subject o ""))
    date_or_session ← trim(upper(request.date_or_session o ""))

    SI request.instructions es nulo o lista vacía:
        instructions ← default_instructions(active_language)
    SINO:
        lines ← dividir por saltos de línea, recortar cada línea, descartar vacías
        SI lines está vacía:
            instructions ← default_instructions(active_language)
        SINO:
            instructions ← lines

    SI output_path está vacío o solo espacios:
        error("Elige dónde guardar la plantilla PDF")
    SI channel = "desktop" Y extensión(output_path) ≠ ".pdf" (sin distinguir mayúsculas):
        output_path ← ruta_sin_extensión(output_path) + ".pdf"
    // En CLI se respeta la ruta exacta
    DEVOLVER petición normalizada + options
```

Notas de comportamiento actual:

- El modelo se normaliza con recorte y mayúsculas; la aplicación solo ofrece valores seleccionables, pero la CLI acepta minúsculas.
- La opción de idioma de la CLI debe quedar establecida antes de resolver los mensajes visibles: si no se indica, `es`; si no es `es`, `eu` o `en`, se rechaza.
- `subject` y `date_or_session` vacíos se omiten; no son error.
- La ruta vacía o de solo espacios es error en ambas vías.

### 3.2. Distribución de preguntas en columnas

Cubre RF-4.

```
FUNCIÓN distribute_items(item_count):
    SI item_count < 1 O item_count > 50:
        error("La cantidad de ítems debe estar entre 1 y 50")
    column_count ← techo(item_count / 10)        // máximo 10 por columna
    base, extra ← divmod(item_count, column_count)
    result ← []
    start ← 0
    PARA b DESDE 0 HASTA column_count - 1:
        size ← base + (1 SI b < extra SINO 0)   // el sobrante va a las primeras columnas
        result.append(rango(start, start + size))
        start ← start + size
    DEVOLVER result
```

Ejemplos: `1 → [1]`, `10 → [10]`, `11 → [6,5]`, `20 → [10,10]`, `21 → [7,7,7]`, `22 → [8,7,7]`, `30 → [10,10,10]`, `31 → [8,8,8,7]`, `40 → [10,10,10,10]`, `41 → [9,8,8,8,8]`, `50 → [10,10,10,10,10]`.

### 3.3. Cálculo de cajas de preguntas

Cubre RF-4, RF-5 y RF-6.

```
FUNCIÓN grid_geometry(block_count, columns_per_row):
    SI block_count <= 3:
        DEVOLVER (x_inicial=112.1, paso_columna=19.3, separacion_bloques=153.5)
    // 4 o 5 bloques: mantener las cajas dentro de A4 y centrar la rejilla
    ancho_bloque ← (columns_per_row - 1) * paso_columna + LADO_CASILLA
    ancho_disponible ← borde_derecho - borde_izquierdo
    paso_columna ← mínimo(paso_columna_actual, valor_que_permite_5_bloques_con_separacion_mínima)
    separacion_bloques ← (ancho_disponible - block_count * ancho_bloque) / (block_count - 1)
    DEVOLVER (borde_izquierdo, paso_columna, separacion_bloques)

FUNCIÓN build_question_boxes(item_count, option_letters):
    columns_per_row ← longitud(option_letters) + 1   // opciones + X
    grupos ← distribute_items(item_count)
    x_inicial, paso_columna, separacion_bloques ← grid_geometry(longitud(grupos), columns_per_row)
    question_boxes ← []
    PARA b, group EN enumerate(grupos):
        x_base ← x_inicial + b * separacion_bloques
        PARA i EN 0..longitud(group)-1:
            rows ← []
            PARA row EN 0..1:                         // dos filas: respuesta y cambio
                y ← 253.4 + i * 45.0 + row * 14.7
                boxes ← []
                PARA col EN 0..columns_per_row-1:
                    x0 ← x_base + col * paso_columna
                    boxes.append([x0, y, x0 + 8.5, y + 8.5])
                rows.append(boxes)
            question_boxes.append(rows)
    DEVOLVER question_boxes
```

Para 1-30 ítems se conservan exactamente las constantes actuales. Para 31-50, con cuatro o cinco bloques, se compacta proporcionalmente el paso de columna y la separación entre bloques dentro del ancho útil de A4 (sin invadir la zona de DNI/NIE). Las cabeceras de letras y las casillas se dibujan con la misma geometría calculada. Las casillas de DNI/NIE se obtienen de `design.py` (`NIE`, `DIGITOS`, `LETRA`, `ZONA`) y cubren RF-5 y RF-6.

### 3.4. Ajuste de textos y líneas

Cubre RF-2, RF-3 y RF-9.

```
FUNCIÓN wrap_text(text, font, size, max_width):
    lines ← []
    current ← ""
    PARA word EN palabras(text): 
        SI ancho(word) > max_width:
            // palabra más larga que el ancho: se parte por caracteres
            SI current ≠ "":
                lines.append(current); current ← ""
            lines.append_all(partir_por_caracteres_hasta_ancho(word, max_width))
            CONTINUAR
        candidate ← (current + " " + word) recortado
        SI current ≠ "" Y ancho(candidate) > max_width:
            lines.append(current)
            current ← word
        SINO:
            current ← candidate
    SI current ≠ "":
        lines.append(current)
    DEVOLVER lines O [""]

FUNCIÓN instruction_lines(instructions, language):
    lines ← []
    PARA instruction EN instructions:
        wrapped ← wrap_text(instruction, "Times-Roman", 9.5, 430)
        PARA i, part EN wrapped:
            lines.append((i = 0, part))       // viñeta solo en la primera línea de cada instrucción
    SI longitud(lines) > 4:
        error("Las instrucciones son demasiado largas: deben ocupar como máximo 4 líneas.")
    DEVOLVER lines

FUNCIÓN header_lines(model, block, subject, date_or_session, language):
    lines ← [label("MODELO", language) + " " + model +
             ("" SI block es nulo SINO " – " + label("BLOQUE", language) + " " + block)]
    SI subject ≠ "":
        lines.append_all(wrap_text(subject, "Times-Roman", 10.5, 345))
    SI date_or_session ≠ "":
        lines.append_all(wrap_text(date_or_session, "Times-Roman", 10.5, 345))
    SI longitud(lines) > 5:
        error("La asignatura o la convocatoria son demasiado largas para el encabezado (máximo 5 líneas).")
    DEVOLVER lines
```

Los rótulos visibles (`MODELO`, `BLOQUE`, leyenda de DNI/NIE, `Letra`, título y encabezado de instrucciones) se obtienen del catálogo de i18n en el idioma activo, nunca de literales fijos. Esto cubre RF-2, RF-5 y RNF-6.

### 3.5. Generación y escritura del PDF

Cubre RF-1, RF-2, RF-3, RF-4, RF-5, RF-6 y RF-9.

```
FUNCIÓN generate_template(request, output_path, channel, active_language):
    1. normalized ← normalize_request(request, channel, active_language)
    2. SI versión PDF y tamaño A4: constantes de design.py; una sola página vertical
    3. layout ← {
         version: 1,
         tipo: "examen-omr-plantilla",
         modelo: normalized.model,
         bloque: normalized.block,
         codigo: name(code(model, block o 1)),
         opciones: normalized.options,
         items: normalized.items,
         asignatura: normalized.subject,
         convocatoria: normalized.date_or_session,
         instrucciones: normalized.instructions,
         preguntas: build_question_boxes(items, options),
         dni: { nie: boxes_from_design, digitos: ..., letra: ... },
         zona_dni: zone_from_design
       }
    4. Validar ANTES de tocar el destino:
         - layout y textos normalizados
         - instruction_lines(...) sin superar 4 líneas
         - header_lines(...) sin superar 5 líneas
         - logo: si se indicó logo_path, extensión PNG/JPG/JPEG, archivo legible y no vacío;
           si no, logo de la EHU localizable y legible
         - ruta de salida no vacía; si existe, es un archivo sobrescribible
    5. Crear carpeta de destino si falta (error si no se puede crear)
    6. Escribir en archivo temporal dentro de la carpeta de destino:
         crear documento PDF A4 de una página
         metadatos: título traducido, creador "CorrecTest", asunto = PREFIJO_LAYOUT + JSON(layout)
         dibujar marcas de esquina con code(model, block o 1)
         dibujar el logo elegido (propio o EHU por defecto) escalado proporcionalmente
         en la esquina superior izquierda e incorporado al PDF
         dibujar encabezado y textos opcionales en idioma activo
         dibujar instrucciones con viñetas
         dibujar rejilla de preguntas (dos filas por ítem, opciones + X)
         dibujar zona de DNI/NIE con rótulos traducidos
    7. Cerrar y validar el temporal; sustituir atómicamente output_path
    8. SI cualquier paso falla:
         eliminar temporal, no sustituir el destino, propagar error
    9. DEVOLVER layout + ruta final
```

La validación previa y la sustitución atómica son necesarias para CA-9.4 y RNF-3: un error de parámetros, de longitud o de logo no debe truncar ni modificar un PDF existente. La escritura temporal no cambia el resultado visible cuando todo va bien.

### 3.6. Adaptadores de interfaz

**Aplicación de escritorio (RF-7 y RF-9):**

```
Al abrir la pestaña:
    values ← defaults: model=A, block=1, items=DEFAULT_ITEMS (30), options=4,
             subject="", date="", instructions=default_instructions(active_language),
             logo="" (logo EHU por defecto), output=Desktop + nombre de archivo por defecto
    permitir seleccionar bloque "Sin bloque" o 1..4 y logo propio PNG/JPG/JPEG
    la pestaña vive en un contenedor con barra vertical; la cabecera y las pestañas quedan fijas
    la ventana se abre ajustada al ancho y alto disponibles de la pantalla

Al pulsar Generar:
    try:
        result ← generate_template(form_values con logo_path, output, channel="desktop", active_language)
        mostrar diálogo de confirmación con la ruta
        mostrar en etiqueta resumen: modelo, bloque si existe, ítems y opciones
        habilitar acción "Abrir PDF generado" para result.path
    catch error:
        mostrar diálogo de error con el motivo
        mantener el último resultado válido y la acción de apertura si existía
```

- Los campos de modelo, bloque y opciones son seleccionables con valores válidos; ítems es numérico de 1 a 50 (valor inicial 30).
- Al cambiar el idioma se guarda el estado, se reconstruye la interfaz en el nuevo idioma, se traducen las instrucciones solo si no estaban editadas y se conservan el resto de campos, incluida la selección de logo.
- «Elegir logo…» restringe el selector a PNG/JPG/JPEG; «Usar logo de la EHU» vuelve al valor por defecto.
- «Abrir PDF generado» abre el archivo con el visor del sistema; si ya no existe, se avisa.
- La cabecera y «Acerca de» usan el lema fijo en inglés indicado en la constitución.

**Línea de órdenes (RF-8 y RF-9):**

```
Al ejecutar generar:
    parsear opciones: salida obligatoria, modelo, bloque, ítems, opciones,
                      asignatura, convocatoria, instrucciones, logo, idioma
    SI hay error de sintaxis/argumento:
        mostrar error y salir con código 1     // la spec exige 1 para parámetros no válidos
    idioma ← opción indicada o "es"
    SI idioma no está en {es, eu, en}:
        mostrar error y salir con código 1
    activar idioma antes de los mensajes de validación
    try:
        result ← generate_template(..., logo=logo opcional, channel="cli", active_language=idioma)
        mostrar resumen con ruta, modelo, bloque (o "sin bloque"), ítems y opciones
        salir con código 0
    catch error:
        mostrar error y salir con código 1
```

La CLI no abre ventanas ni pide interacción. `--items` usa 30 por defecto y admite 1-50; `--logo` es opcional y, si no se indica, se usa el logo EHU. La opción de idioma se añade como cambio necesario respecto a la implementación actual, que no la ofrece.

## 4. Decisiones técnicas justificadas y alternativa descartada

| ID | Decisión | Justificación | Alternativa descartada | RF |
|---|---|---|---|---|
| D1 | Paquete `correctest/` e identificadores en inglés; el proyecto antiguo `examen_omr/` queda fuera de la implementación actual y no se incluye en este repositorio | Cumple la constitución (principio 6) y deja una única implementación actual en `correctest/` | Mantener `examen_omr` y nombres en español: incumple la constitución y perpetúa el nombre antiguo | Todos |
| D2 | Un núcleo `generator.py` sin tkinter ni consola; GUI y CLI como adaptadores finos | Principio 3: la lógica no depende de la interfaz y las reglas viven en un único lugar | Implementar validación y dibujo en `gui.py` y repetirlos en `cli.py`: duplicación y divergencia entre vías | RF-1 a RF-9 |
| D3 | Generar PDF vectorial A4 directamente con ReportLab | Es la tecnología ya usada y libre del proyecto; permite control exacto de coordenadas, fuentes, logo y marcas; sin red | HTML + navegador headless o LaTeX: nuevas dependencias pesadas, menos control de geometría y más superficie de error | RF-1, RF-2, RF-4, RF-5, RF-6 |
| D4 | Embeber la definición completa de la hoja como JSON en los metadatos del PDF, con prefijo de versión | El PDF queda autocontenido y la corrección 002 se adapta a opciones, ítems y geometría sin archivos auxiliares | Archivo JSON auxiliar junto al PDF: se puede perder o desincronizar; derivar la geometría leyendo el PDF: frágil | RF-6, RNF-9 |
| D5 | Coordenadas y constantes de la hoja en un único módulo de diseño compartido con la corrección | Garantiza que el dibujo y la lectura usen las mismas cajas; evita desviaciones entre 001 y 002 | Constantes duplicadas en generador y lector: riesgo de que una cambie sin la otra | RF-4, RF-5, RF-6 |
| D6 | Cuatro marcas de esquina con codificación numérica modelo/bloque; para «sin bloque» se usa el código interno del bloque 1 del mismo modelo y `bloque: null` en la definición | Mantiene compatibilidad con la corrección actual y permite que la definición embebida distinga «sin bloque» | Inventar un código de marcas distinto para «sin bloque» o codificar el bloque solo en texto: rompe compatibilidad o depende de OCR | RF-2, RF-6 |
| D7 | Dos filas de casillas por pregunta y columna X siempre presente | Es la estructura que necesita la corrección para cambios de respuesta y anulaciones; reproduce la hoja actual | Una sola fila o cambiar respuesta tachando: incompatible con las reglas de lectura de 002 | RF-4 |
| D8 | Validar todo antes de abrir el destino y escribir en archivo temporal con sustitución atómica | Cumple CA-9.4 y RNF-3: un error o corte no deja un PDF parcial ni destruye el archivo anterior | Escribir directamente sobre la ruta final: un fallo de logo, longitud o escritura puede truncar el archivo existente | RF-1, RF-9, RNF-3 |
| D9 | Todos los textos visibles —incluidos los rótulos fijos dibujados— pasan por el catálogo i18n; la aplicación usa el idioma activo y la CLI tiene opción de idioma con castellano por defecto | Cumple la constitución, RNF-6 y CA-2.5/5.3; permite plantillas en los tres idiomas sin literales fijos | Dejar rótulos fijos en castellano o traducir solo título e instrucciones: incumple la constitución y la spec | RF-2, RF-3, RF-5, RF-7, RF-8, RNF-6 |
| D10 | Centralizar normalización y validación en `generator.py`: modelo con recorte/mayúsculas, bloque nulo o 1-4, ítems entero 1-50 (30 por defecto), opciones por número 2-5 convertidas a letras | Una sola fuente de verdad para ambas vías y errores homogéneos; se acepta el comportamiento actual de normalización | Validar por separado en GUI y CLI con reglas distintas: resultados incompatibles y duplicación | RF-1, RF-4, RF-7, RF-8 |
| D11 | La CLI captura los errores del analizador de argumentos y los devuelve con código 1; los errores de generación también salen con 1 | Satisface CA-8.4 y unifica el contrato de error de la línea de órdenes | Dejar que el analizador termine con código 2: incumple CA-8.4 | RF-8, RF-9 |
| D12 | Mantener la sobrescritura sin confirmación y la ruta por defecto estática de la aplicación, tal como fija la especificación | Reproduce el comportamiento actual aceptado; la persona controla la ruta editable y el aviso de no cambiar el nombre | Renombrar automáticamente el archivo o pedir confirmación: cambia el comportamiento acordado | RF-1, RF-7 |
| D13 | Usar las fuentes estándar del PDF y validar los textos contra el repertorio representable, rechazando caracteres no representables | Mantiene el PDF ligero y las dependencias actuales; evita pies de página con glifos incorrectos | Incrustar una fuente Unicode completa: añade recurso y complejidad no necesarios para los tres idiomas soportados | RF-2, RF-3, RF-9, RNF-4, RNF-6 |
| D14 | Pruebas de GUI tolerantes a entornos sin Tk (omisión explícita) y pruebas de núcleo/CLI siempre ejecutables | La suite debe pasar en cualquier entorno; la lógica se prueba sin ventanas (principio 3) | Exigir Tk en todas las pruebas: bloquea CI sin pantalla y mezcla interfaz con lógica | RNF-5, CF-2 a CF-5 |
| D15 | Aceptar logos propios PNG, JPG o JPEG validados con la librería de imágenes existente y dibujarlos proporcionalmente en la caja actual; el logo por defecto sigue siendo el recurso EHU | Cubre la necesidad institucional sin añadir dependencias ni romper el PDF autocontenido; el formato raster es suficiente | Admitir SVG o cualquier formato: requiere rasterizador o dependencias nuevas y validaciones distintas; no se admite en esta versión | RF-2, RF-7, RF-8, RF-9 |
| D16 | Separar `DEFAULT_ITEMS = 30` y `MAX_ITEMS = 50`; conservar la geometría actual para 1-30 y calcular una geometría compacta para 4-5 columnas | Mantiene compatibilidad visual y de lectura con las plantillas existentes y permite hasta 50 ítems en una sola página A4 | Mantener 30 como máximo o dividir en dos páginas: no cumple el requisito o rompe el contrato de plantilla de una página | RF-1, RF-4, RNF-5 |
| D17 | Pestañas en contenedor `Canvas` + barra vertical, cabecera y pestañas fijas, y geometría inicial calculada desde la pantalla | Todos los controles siguen siendo accesibles en portátiles sin rediseñar el contenido ni duplicar reglas | Reducir solo la ventana o hacer los controles más pequeños: sigue ocultando botones en pantallas bajas | RF-7 |

## 5. Estrategia de tests

### 5.1. Niveles y organización

| Nivel | Archivo(s) | Qué se prueba | RF |
|---|---|---|---|
| Unitario de validación/normalización | `tests/test_generator.py` | Modelos A-F (válidos, minúsculas, inválidos), bloques nulo/1-4/0/5/no entero, ítems 1-50/0/51/no entero, opciones 2-5/inválidas, campos opcionales vacíos o con espacios, instrucciones por defecto/vacías/personalizadas, formato de salida de errores | RF-1, RF-2, RF-3, RF-4, RF-9 |
| Unitario de geometría | `tests/test_generator.py` | `distribute_items`: 1, 10, 11, 20, 21, 22, 30, 31, 40, 41, 50; `build_question_boxes`: dos filas, opciones + X, número de cajas, coordenadas dentro de A4 sin solapes y sin invadir DNI/NIE; cajas de DNI/NIE y zona | RF-4, RF-5, RF-6 |
| Unitario de layout/contrato | `tests/test_generator.py`, `tests/test_template_contract.py` | Claves y tipos del JSON de definición, prefijo de versión, lectura de vuelta por `template.py`, ida y vuelta layout → PDF → layout, compatibilidad con corrección 002 | RF-6, RNF-9 |
| Unitario de textos y ajuste | `tests/test_generator.py`, `tests/test_drawing.py` | Ajuste de palabras normales y palabras largas sin espacios; límite de 4 líneas de instrucciones; límite de 5 líneas de encabezado; mayúsculas y recorte de asignatura/convocatoria; omisión de vacíos | RF-2, RF-3, RF-9 |
| Unitario de i18n | `tests/test_i18n.py` | Claves completas en es/eu/en; todos los rótulos de la hoja, leyenda DNI/NIE y mensajes de CLI traducidos; cambio de idioma en GUI conserva datos y traduce instrucciones no editadas | RF-2, RF-3, RF-5, RF-7, RF-8, RNF-6 |
| Generación de PDF | `tests/test_generator.py`, `tests/test_drawing.py` | PDF de una página A4; título, instrucciones, encabezado, rejilla, casillas DNI, marcas de esquina y logo presentes; opciones 2-5; 30 y 50 ítems; logo EHU y logo propio PNG/JPEG; «sin bloque» no muestra bloque; autocontenido | RF-1, RF-2, RF-3, RF-4, RF-5, RF-6, RF-9 |
| Robustez/errores | `tests/test_generator.py`, `tests/test_cli_generate.py` | Error de logo ausente, corrupto o con extensión no admitida; error de escritura/permisos simulados; ruta vacía o solo espacios; validación antes de escribir y conservación del archivo existente; sobrescritura válida; carpetas creadas; ruta que es directorio | RF-1, RF-2, RF-9, RNF-3 |
| Línea de órdenes | `tests/test_cli_generate.py` | Valores por defecto (A, sin bloque, 30, 4, EHU, castellano); ruta exacta sin añadir `.pdf`; `--logo`; opción de idioma válida e inválida; códigos 0 y 1; resumen de salida; sin interacción | RF-1, RF-8, RF-9 |
| Aplicación de escritorio | `tests/test_gui_generate.py` | Valores iniciales; selección de opciones y logo; extensión `.pdf` añadida o sustituida; error de validación; confirmación y resumen; habilitar/abrir PDF; barra vertical y ventana adaptativa; cambio de idioma con conservación de estado y lema fijo en inglés; omisión controlada si no hay Tk | RF-1, RF-3, RF-7, RF-9, RNF-6 |
| Integración con corrección 002 | `tests/test_generator_integration.py` | Plantillas generadas con modelos/bloques/ítems/opciones variados se cargan en `template.py` y se leen con `lectura`/corrección; incluye «sin bloque» y condiciones desfavorables simuladas (rotación, ruido, marcas débiles) | RF-6, RNF-5, RNF-9 |
| Fin de extremo a extremo | `tests/test_generator_e2e.py` | Mismos parámetros explícitos por GUI y CLI producen plantillas equivalentes; generar → corregir un lote ficticio → resultados coherentes; tres idiomas | RF-1 a RF-8, RNF-6, RNF-7 |

### 5.2. Datos y enfoque

- **Datos ficticios:** todos los DNI y nombres de prueba son inventados; no se incorporan imágenes reales ni datos personales (constitución, principios 4 y 5).
- **Pruebas de lectura desfavorables:** para RF-5/RNF-5 se reutilizan los simuladores existentes de hojas degradadas, giradas o torcidas, marcas débiles y dobles marcas; no se limitan a hojas limpias.
- **Pruebas de idioma:** se genera una plantilla en castellano, euskara e inglés y se comprueba que todos los textos visibles —título, instrucciones, rótulos de modelo y bloque, leyenda y rótulos de DNI/NIE y letra— están en el idioma esperado y no queda ningún literal fijo en castellano.
- **Pruebas de contrato con 002:** el mismo PDF debe poder leerse por `template.py`; se comprueba que `opciones`, `items`, `bloque` y geometría coinciden y que la corrección usa las opciones de la plantilla con preferencia sobre la configuración global.
- **Pruebas de fallo sin corrupción:** se inyectan fallos de logo, permisos o escritura y se verifica que el archivo anterior queda intacto y que no se informa de éxito.
- **Pruebas de CLI:** se comprueban códigos de salida 0 y 1, ausencia de extensión añadida, salida estándar y salida de errores, opción de idioma y comportamiento no interactivo.
- **Pruebas de GUI:** se ejecutan cuando Tk está disponible; si no, se omiten de forma explícita sin dejar la suite en rojo y se cubre la lógica subyacente con los tests de núcleo.
- **Comando de verificación:** `python -m pytest -q` debe pasar entero antes de cerrar la implementación (constitución, principio 4). No hay linter ni formateador configurado.

### 5.3. Matriz de trazabilidad RF → módulos, decisiones y pruebas

| RF | Módulos | Decisiones | Pruebas |
|---|---|---|---|
| RF-1. Alcance, parámetros y salida | `generator.py`, `cli.py`, `gui.py` | D1, D2, D3, D8, D10, D12 | unitarias de validación; CLI defaults; GUI defaults; extensiones; escritura |
| RF-2. Encabezado, logo y textos opcionales | `generator.py`, `drawing.py`, `design.py`, `i18n.py`, `resources.py` | D3, D5, D6, D9, D13 | PDF: cabecera, logo, mayúsculas, omisión de vacíos, límites de 5 líneas, tres idiomas |
| RF-3. Instrucciones de respuesta | `generator.py`, `i18n.py`, `gui.py` | D9, D13 | unitarias: por defecto/vacías/personalizadas/líneas vacías/límite 4 líneas; GUI restaurar y cambio de idioma |
| RF-4. Rejilla de respuestas | `generator.py`, `design.py`, `drawing.py` | D5, D7, D10, D16 | distribución 1/10/11/20/21/22/30/31/40/41/50; opciones 2-5; cajas y cabeceras; geometría compacta sin solapes; legibilidad en PDF y lectura simulada |
| RF-5. Casillas de DNI/NIE | `design.py`, `drawing.py`, `generator.py`, `i18n.py` | D5, D6, D9 | estructura 3/8×10/23, zona propia, rótulos traducidos, lectura por corrección |
| RF-6. Identificación y compatibilidad | `design.py`, `generator.py`, `template.py` | D4, D5, D6 | marcadores, código y bloque, «sin bloque», metadatos completos, ida y vuelta, corrección |
| RF-7. Generación desde escritorio | `gui.py`, `generator.py`, `i18n.py` | D2, D9, D12, D14, D15, D17 | valores iniciales, selección y restauración de logo, validación, error, confirmación, resumen, abrir PDF, cambio de idioma, barra vertical, ventana adaptativa y lema fijo |
| RF-8. Generación desde línea de órdenes | `cli.py`, `generator.py`, `i18n.py` | D2, D9, D10, D11 | defaults, ruta exacta, opción de idioma, códigos 0/1, mensajes |
| RF-9. Validación, errores y robustez | `generator.py`, `cli.py`, `gui.py` | D8, D10, D11, D13 | parámetros inválidos, logo ausente, escritura fallida, validación previa, archivo previo intacto, autocontenido |
| RNF-6. Idioma | `i18n.py`, `generator.py`, `drawing.py`, `gui.py`, `cli.py` | D9, D13 | claves completas en es/eu/en; PDF y mensajes en los tres idiomas; opción CLI |
| RNF-9. Compatibilidad con corrección | `generator.py`, `template.py`, `design.py` | D4, D5, D6 | integración con 002; opciones de plantilla con preferencia a globales |

## 6. Cumplimiento de la constitución

| Principio | Cómo lo respeta este plan |
|---|---|
| 1. Stack simple, local y libre | Se reutilizan Python 3.11+ y las dependencias libres ya declaradas; sin red, cuentas, servicios externos ni IA. Las decisiones D3, D9 y D13 evitan añadir dependencias de pago o pesadas. |
| 2. La spec manda | Cada requisito RF-1 a RF-9 tiene módulo, decisión y prueba asociados en la matriz de trazabilidad; no se implementa comportamiento fuera de 001. |
| 3. La lógica no depende de la interfaz | `generator.py` no importa tkinter ni imprime; GUI y CLI son adaptadores finos (D2, D10). Las pruebas de núcleo no abren ventanas. |
| 4. Sin pruebas verdes, no hay terminado | La estrategia de la sección 5 cubre todos los RF y casos límite; `python -m pytest -q` debe pasar; cada error corregido añade prueba; datos ficticios. |
| 5. Datos personales y persistencia | La plantilla no contiene datos de alumnado; el PDF es autocontenido y local; no se modifican otros archivos; validación previa y escritura temporal evitan pérdidas. |
| 6. Idioma: código en inglés, mensajes y documentos en tres idiomas | Paquete `correctest/` e identificadores en inglés; todo texto visible pasa por i18n, incluidos rótulos fijos de la hoja; la aplicación usa el idioma activo y la CLI admite opción de idioma con castellano por defecto (D1, D9). El lema de marca se muestra siempre en inglés conforme a la excepción expresa de la constitución. |

## 7. Fuera de este plan

- Implementar código de producción: este documento solo planifica.
- Preparar PDF existentes o inicializar carpetas de examen (fuera de alcance de 001).
- Modificar las reglas de corrección o generar informes (002-corregir-lote).
- Añadir dependencias o cambiar `pyproject.toml` sin actualizar antes la especificación y la constitución.
