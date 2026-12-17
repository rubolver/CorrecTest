# Historial de versiones de CorrecTest

Las notas siguen la [política de versiones](docs/politica-versiones.md). La referencia de cada versión publicada es su Release en GitHub: <https://github.com/rubolver/CorrecTest/releases>.

## 1.0.0 — versión inicial

Estado: publicada el 17 de diciembre de 2026. DOI de versión: [10.5281/zenodo.25333474](https://doi.org/10.5281/zenodo.25333474). DOI de concepto: [10.5281/zenodo.25333473](https://doi.org/10.5281/zenodo.25333473). Las descargas, el paquete completo y las sumas SHA-256 están en la Release de GitHub y en [Zenodo](https://zenodo.org/records/25333474).

### Qué cambia

- Genera hojas de respuestas PDF A4 listas para imprimir, con modelos A–F, bloques 1–4 o sin bloque, de 1 a 50 ítems, de 2 a 5 opciones y logo opcional.
- Corrige lotes de exámenes tipo test a partir de PDF escaneados o fotos, con lectura de respuestas y de DNI/NIE; admite nombres de archivo con `#` y páginas de PDF de distinto tamaño u orientación.
- Separa las respuestas y los DNI dudosos para revisión manual en lugar de adivinarlos, y permite resolverlos y recalcular las notas sin volver a leer los escaneos.
- La página de revisión permite elegir opción o «blanco», escribir DNI libres, retirar correcciones manuales guardadas y corregir DNI repetidos; las correcciones se asocian al documento, página, examen y huella para detectar cambios de contenido, y admiten valores inválidos como incidencia bloqueante.
- Calcula las notas con aciertos, fallos, anulaciones, blancos y ponderación simple, por número de preguntas o con pesos personalizados; los DNI y textos manuales se escriben como texto literal, nunca como fórmulas.
- Ofrece interfaz de escritorio en castellano, euskera e inglés (incluido el indicador explícito «Sin respuestas correctas» por examen) y línea de órdenes con códigos de salida 0, 1 y 2 coherentes con las incidencias.
- Genera un informe maestro con pestañas Resumen, Alumnos, Respuestas, Análisis de ítems e Incidencias, donde se listan por separado dudas, DNI repetidos, correcciones manuales inválidas, documentos cambiados, hojas sin respuestas correctas y errores; incluye análisis de ítems por pregunta con avisos de discriminación baja y distractores sin elecciones, y fiabilidad KR-20 por examen.
- Incluye la pestaña «Ayuda y comentarios» con novedades locales, acceso a la página de versiones publicadas cuando se pulsa (con enlace copiable si el navegador no se abre), diagnóstico sin datos personales y acceso a los formularios de incidencia y sugerencias.
- Todo funciona en local, sin IA, sin cuentas y sin servicios externos.
- La autoría aparece en la franja inferior de la aplicación y en «Acerca de» (con facultad, departamento, ORCID y DOI de versión como enlaces), y los ejecutables de Windows incluyen autor, copyright y versión en sus propiedades; los metadatos de citación recogen la afiliación institucional y el DOI.

### ¿Afecta a las notas?

No. Es la primera versión pública; no hay versiones anteriores cuyas notas puedan cambiar.

### ¿Qué tengo que hacer?

Descargar `CorrecTest.exe` (portable), `CorrecTest_Instalador.exe` o el paquete `CorrecTest_1.0.0.zip` con los ejecutables y los cuatro manuales desde la página de versiones.

### Compatibilidad

Primera versión pública. Al abrir o recalcular una carpeta de resultados de una versión anterior de desarrollo, los archivos técnicos se mueven automáticamente a `.correctest/` y la raíz queda limpia.

### Incidencias conocidas

Ninguna conocida.

### Descarga y verificación

Los enlaces de descarga, las sumas SHA-256 y el DOI de la versión están en la Release y en el registro de [Zenodo](https://zenodo.org/records/25333474).
