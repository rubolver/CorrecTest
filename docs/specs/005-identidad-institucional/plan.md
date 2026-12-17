# Plan técnico — 005-identidad-institucional

## 1. Estructura de módulos

- `correctest/gui.py`:
  - Constantes de identidad: `AUTHOR`, `COPYRIGHT`, `ORCID`, `ORCID_URL`,
    `INSTITUTION_KEY`, `FACULTY_KEY`, `DEPARTMENT_KEY`, `INSTITUTION_HEADING_KEY`.
  - Helper `_ehu_logo(master, size, radius=None, logo_size=None)` que abre
    `correctest/recursos/logo_EHU.png` con Pillow, lo redimensiona conservando proporciones y lo centra
    en una tarjeta blanca redondeada cuando se pide. Devuelve un `ImageTk.PhotoImage` o `None`
    si el recurso no se puede leer.
  - `Aplicacion._cabecera`: mantiene la barra azul actual con el lema fijo en Segoe UI 10 pt
    cursiva y elimina la firma del autor.
  - `Aplicacion._pie_institucional`: nueva franja inferior de 36 px con logo, nombre
    institucional, copyright del autor, versión y licencia.
  - `Aplicacion._montar_interfaz`: empaqueta la franja con `side="bottom"` antes del
    `Notebook`, para que este ocupe el espacio restante.
  - `Aplicacion._mostrar_acerca_de`: conserva el comportamiento modal y delega el contenido en
    `Aplicacion._construir_acerca_de(dlg)`, método comprobable en pruebas.
  - `Aplicacion._abrir_orcid`: abre `ORCID_URL` en el navegador solo bajo demanda.
- `correctest/i18n_eu.py` y `correctest/i18n_en.py`: nuevas traducciones de título, nombre
  institucional, facultad, departamento y texto del ORCID.
- `tests/test_gui_updates.py` y `tests/test_idiomas.py`: pruebas de interfaz, enlace y textos.
- `README.md`: documentación de la franja y de «Acerca de».

## 2. Imagen institucional

- Recurso: `correctest/recursos/logo_EHU.png` (363 × 364 px, fondo blanco), ya empaquetado por
  `construir_ejecutables.ps1`.
- En la franja se muestra el logo sin tarjeta adicional (el fondo de la franja es blanco).
- En «Acerca de» se compone una tarjeta blanca redondeada de 86 × 86 px con el logo de 76 px.
- Se conserva el ratio original mediante `thumbnail`; el logo no se recolorea ni recorta.
- Referencias: cada `PhotoImage` se guarda en un atributo de la aplicación
  (`_footer_logo`, `_about_logo`) para evitar que el recolector de basura lo elimine.
- Si Pillow o la imagen no están disponibles, el helper devuelve `None` y los contenedores se
  construyen sin etiqueta de imagen.

## 3. Contrato de interfaz

### Cabecera principal

```
CorrecTest  Automated Multiple-Choice Exam Correction for Higher Education        Idioma: …  Acerca de
```

- Fondo azul `#1F3864`, alto 66 px.
- Título «CorrecTest» en Segoe UI 20 negrita blanca, a la izquierda.
- Lema fijo en inglés junto al título, en Segoe UI 10 cursiva y color `#D9E2F3`.
- Botones «Idioma: …» y «Acerca de» a la derecha, en Segoe UI 10 subrayada y color `#D9E2F3`.
- El ancho solicitado por el conjunto (título, lema, botones y rellenos) no supera 760 px en
  ninguno de los tres idiomas, por lo que cabe en la ventana mínima de 900 px sin solaparse.

### Franja inferior

```
[logo EHU 26 px]  Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU)   © 2026 Rubén Olveira-Araujo   CorrecTest {versión} · Licencia MIT
```

- Fondo blanco `#FFFFFF`, borde superior `#D5DDEA`, alto 36 px.
- Texto en Segoe UI 9, color `#44546A`.
- Usa `t(INSTITUTION_KEY)`, la constante `COPYRIGHT` (idéntica en los tres idiomas) y
  `t("Licencia MIT")`.

### «Acerca de»

- Cabecera azul `#1F3864`: título, lema, firma a la izquierda; logo en tarjeta a la derecha.
- Cuerpo: versión, descripción actual, tarjeta «Autoría e institución» (autor, universidad,
  facultad, departamento y ORCID), licencia MIT (cuadro de 8 líneas visibles) y botón
  «Cerrar».
- ORCID como botón plano con aspecto de enlace (`underline`, cursor `hand2`), accesible por
  teclado, que llama a `_abrir_orcid`.

## 4. Decisiones técnicas

- **Por qué opción B:** aprobada por la persona responsable tras revisar las capturas; la
  cabecera no gana altura y la institución queda identificada de forma permanente.
- **Por qué Pillow:** ya es dependencia declarada y permite escalar con suavizado y redondear
  la tarjeta sin añadir archivos al empaquetado. Alternativa descartada: crear un PNG nuevo en
  `correctest/recursos/`, que obligaría a tocar empaquetado y duplicaría el logo.
- **Por qué `t()` con el nombre institucional como clave:** permite que el orden y la
  denominación oficial cambien por idioma manteniendo una única clave base.
- **Por qué un método `_construir_acerca_de`:** separa presentación y ciclo modal sin cambiar
  el comportamiento visible, y permite comprobar el contenido en pruebas sin bloquearse en
  `wait_window`.

## 5. Estrategia de pruebas

- `test_idiomas.py`:
  - claves nuevas en castellano, euskera e inglés;
  - textos de la franja inferior al cambiar de idioma y presencia de `gui.TAGLINE`.
- `test_gui_updates.py`:
  - la ventana principal contiene el nombre institucional con acrónimo EHU, el copyright del
    autor en la franja y no contiene la firma en la cabecera;
  - la franja sobrevive al cambio de idioma;
  - `_construir_acerca_de` crea el logo, la tarjeta «Autoría e institución» y el botón ORCID;
  - `_abrir_orcid` llama a `webbrowser.open` con la URL exacta;
  - `test_header_tagline_has_larger_font_and_fits_minimum_width` comprueba que el lema de la
    cabecera usa Segoe UI 10 pt cursiva y que el ancho solicitado de la cabecera cabe en
    900 px en castellano, euskera e inglés;
  - `test_footer_copyright_fits_minimum_width_in_all_languages` comprueba que la franja
    muestra `COPYRIGHT` y caben todos sus textos en 900 px en los tres idiomas;
  - `test_idiomas.py` comprueba las traducciones de facultad y departamento.
- Verificación manual con captura a 1140 y 900 px; suite completa con `pytest -q`.

## 6. Cumplimiento de la constitución

- **Stack simple, local y libre:** sin dependencias nuevas ni red propia; ORCID solo con clic.
- **La spec manda:** este cambio se documenta en la especificación 005 antes del código.
- **Lógica independiente de la interfaz:** solo se modifica `gui.py` y los catálogos.
- **Pruebas verdes:** se añaden pruebas enfocadas y se ejecuta la suite completa.
- **Datos personales:** no se tocan datos de alumnado ni formatos.
- **Idioma:** todos los textos visibles nuevos pasan por `t()`; el lema sigue en inglés.

## 7. Autoría ampliada, afiliación y metadatos

- **Interfaz:** `COPYRIGHT = "© 2026 Rubén Olveira-Araujo"` se muestra en la franja inferior;
  `FACULTY_KEY` y `DEPARTMENT_KEY` añaden facultad y departamento a la tarjeta «Autoría e
  institución» de «Acerca de».
- **Traducciones:** facultad y departamento se traducen al euskera y al inglés; el copyright
  es igual en los tres idiomas y no pasa por el catálogo.
- **Metadatos de citación:** la afiliación (universidad, facultad y departamento) se añade a
  `CITATION.cff`, `codemeta.json` y `.zenodo.json`. El DOI de Zenodo se añadió al publicarse
  la release 1.0.0 (`10.5281/zenodo.25333474`); no se escribió ningún valor provisional.
- **Recurso de versión:** `generar_version_info.py` construye el `VSVersionInfo` de Windows a
  partir de `correctest.__version__` (autor, copyright, compañía, descripción, nombre de
  producto y versión). `construir_ejecutables.ps1` lo genera y lo pasa con `--version-file` a
  las dos compilaciones de PyInstaller.
- **Instalador:** `instalador/CorrecTest.iss` usa el nombre del autor como editor y compañía,
  incluye el copyright y las URL del repositorio.

## 8. Fuera de este plan

- No se modifica el manual PDF (portada, pie y tarjeta de citación se abordarán en un bloque
  posterior).
- No se añade mención institucional en «Ayuda y comentarios».
- No se añade logo a las plantillas (ya lo llevan) ni a informes Excel.
- No se afirma titularidad, aval ni financiación de la UPV/EHU.
