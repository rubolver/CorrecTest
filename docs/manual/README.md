# Manuales de CorrecTest — fuentes editables

Este directorio contiene las fuentes de los manuales de usuario y de la guía rápida de CorrecTest, así como el generador de los PDF.

## Contenido

- `manual_es.html`: manual completo en español (`Manual_CorrecTest.pdf`).
- `manual_eu.html`: manual completo en euskera (`Manual_CorrecTest_eu.pdf`).
- `manual_en.html`: manual completo en inglés (`Manual_CorrecTest_en.pdf`).
- `guia_rapida_es.html`: guía rápida imprimible de dos páginas en español (`Guia_Rapida_CorrecTest.pdf`).
- `manual.css`: estilos compartidos por los cuatro documentos.
- `build_pdf.py`: sustituye los datos centralizados de versión, autoría, afiliación, URL y DOI; renderiza cada HTML con Chromium (Playwright); calcula e inserta los números de página del índice y de las referencias cruzadas; añade cabeceras, pies con logotipo EHU, marcadores, metadatos y códigos QR; y guarda los PDF finales en la raíz del proyecto.
- `doc_assets/es/`, `doc_assets/eu/`, `doc_assets/en/`: capturas e imágenes de cada edición, tomadas de la interfaz real con un caso de demostración ficticio.
- `doc_assets/comun/`: logotipo de la EHU e imágenes QR. Los QR de repositorio, releases y DOI se regeneran al construir.

## Regenerar los PDF

Requisitos externos al entorno de ejecución del programa (solo para documentación):

- Python 3.10 o superior con `pymupdf`, `playwright` y `qrcode`.
- Navegador Chromium de Playwright instalado.

Desde la raíz del proyecto:

```powershell
python docs\manual\build_pdf.py                  # los cuatro PDF
python docs\manual\build_pdf.py --only es        # solo un documento: es | eu | en | guia
python docs\manual\build_pdf.py --only en --output otra\ruta.pdf
python docs\manual\build_pdf.py --skip-qr        # reutiliza los QR existentes
```

La versión se lee de `correctest/__init__.py`. Los archivos intermedios (`manual_guess.*`, `manual_final.html`, `manual_raw.pdf`) se generan en este directorio y están excluidos de git.

## Datos de publicación y DOI

Los datos de autoría, ORCID, afiliación, URL del repositorio y DOI están centralizados al principio de `build_pdf.py`:

- `DOI_VERSION = "10.5281/zenodo.25333474"`: DOI de la versión 1.0.0, usado en las citas, en la ficha de metadatos y en el código QR.
- `CONCEPT_DOI = "10.5281/zenodo.25333473"`: DOI de concepto que identifica el proyecto en todas sus versiones.

Las citas del software y del manual y el QR apuntan al DOI de versión; la nota de metadatos y el capítulo 9 muestran ambos. Si en el futuro se cambia de versión, hay que actualizar `DOI_VERSION` (y `CONCEPT_DOI` si Zenodo lo cambiara) y reconstruir los cuatro documentos. Los códigos QR se regeneran automáticamente al construir. No publiques los PDF ni el DOI sin la confirmación expresa correspondiente.

## Licencia

El manual y esta documentación se distribuyen bajo Creative Commons Atribución 4.0 Internacional (CC BY 4.0). Consulta `LICENSE-DOCS` en la raíz del proyecto.
