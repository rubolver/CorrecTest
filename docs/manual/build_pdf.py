"""Build the CorrecTest manuals (Spanish, Basque, English and quick guide) as stamped PDFs.

Requirements (documentation only, outside the application runtime):
  Python 3.10+, pymupdf, playwright, qrcode and Playwright's Chromium.

Usage:
  python docs/manual/build_pdf.py                 # build all four PDFs
  python docs/manual/build_pdf.py --only es       # es | eu | en | guia
"""
import argparse
import re
import sys
from pathlib import Path

import pymupdf as fitz
from playwright.sync_api import sync_playwright

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
COMUN = HERE / "doc_assets" / "comun"
LOGO_PATH = COMUN / "logo_EHU.png"


def _read_version():
    text = (REPO / "correctest" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', text)
    return match.group(1) if match else "1.0.0"


VERSION = _read_version()

# ---- Central release and dissemination settings ----
REPO_URL = "https://github.com/rubolver/CorrecTest"
RELEASES_URL = f"{REPO_URL}/releases"
# Zenodo DOIs for the archived release v1.0.0: the version DOI identifies this release and the
# concept DOI identifies the project across all versions.
DOI_VERSION = "10.5281/zenodo.25333474"
CONCEPT_DOI = "10.5281/zenodo.25333473"
DOI_URL = f"https://doi.org/{DOI_VERSION}" if DOI_VERSION else ""
CONCEPT_DOI_URL = f"https://doi.org/{CONCEPT_DOI}" if CONCEPT_DOI else ""

AUTHOR = "Rubén Olveira-Araujo"
ORCID = "0000-0003-4797-8746"
ORCID_URL = f"https://orcid.org/{ORCID}"
REPO_LABEL = "github.com/rubolver/CorrecTest"
RELEASES_LABEL = "github.com/rubolver/CorrecTest/releases"

AFFILIATIONS = {
    "es": {
        "univ": "Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU)",
        "faculty": "Facultad de Ciencias Sociales y de la Comunicación",
        "department": "Departamento de Comunicación Audiovisual y Publicidad",
        "full": "Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU), Facultad de Ciencias Sociales y de la Comunicación, Departamento de Comunicación Audiovisual y Publicidad",
        "fac_dept": "Facultad de Ciencias Sociales y de la Comunicación · Departamento de Comunicación Audiovisual y Publicidad",
    },
    "eu": {
        "univ": "Euskal Herriko Unibertsitatea / Universidad del País Vasco (EHU)",
        "faculty": "Gizarte eta Komunikazio Zientzien Fakultatea",
        "department": "Ikus-entzunezko Komunikazio eta Publizitate Saila",
        "full": "Euskal Herriko Unibertsitatea / Universidad del País Vasco (EHU), Gizarte eta Komunikazio Zientzien Fakultatea, Ikus-entzunezko Komunikazio eta Publizitate Saila",
        "fac_dept": "Gizarte eta Komunikazio Zientzien Fakultatea · Ikus-entzunezko Komunikazio eta Publizitate Saila",
    },
    "en": {
        "univ": "University of the Basque Country / Euskal Herriko Unibertsitatea (EHU)",
        "faculty": "Faculty of Social Sciences and Communication",
        "department": "Department of Audiovisual Communication and Advertising",
        "full": "University of the Basque Country / Euskal Herriko Unibertsitatea (EHU), Faculty of Social Sciences and Communication, Department of Audiovisual Communication and Advertising",
        "fac_dept": "Faculty of Social Sciences and Communication · Department of Audiovisual Communication and Advertising",
    },
}

HEADERS = {
    "es": ("CorrecTest · Manual de uso y resolución de incidencias", f"Versión {VERSION}"),
    "eu": ("CorrecTest · Erabilera-eskuliburua eta gorabeheren ebazpena", f"{VERSION} bertsioa"),
    "en": ("CorrecTest · User manual and troubleshooting", f"Version {VERSION}"),
}
FOOTERS = {
    "es": "© 2026 Rubén Olveira-Araujo · Manual con licencia CC BY 4.0 · Guía práctica · Diciembre de 2026",
    "eu": "© 2026 Rubén Olveira-Araujo · Eskuliburu hau CC BY 4.0 lizentziarekin dago · Gida praktikoa · 2026ko abendua",
    "en": "© 2026 Rubén Olveira-Araujo · Manual licensed under CC BY 4.0 · Practical guide · December 2026",
}
PAGE_LABELS = {
    "es": "Página {n} de {total}",
    "eu": "{n}. orria, guztira {total}",
    "en": "Page {n} of {total}",
}
DOI_PENDING = {
    "es": "pendiente de publicación en Zenodo",
    "eu": "Zenodon argitaratzeko zain",
    "en": "pending publication on Zenodo",
}
DOI_PENDING_SHORT = {
    "es": "Pendiente de publicación en Zenodo",
    "eu": "Zenodon argitaratzeko zain",
    "en": "Pending publication on Zenodo",
}

CHAPTERS = {
    "es": {
        "intro": "Cómo usar este manual", "toc": "Contenido",
        "ch1": "1. Instalación y primer inicio", "s11": "1.1 Dos formas de trabajar", "s12": "1.2 La pantalla inicial",
        "s13": "1.3 Idioma de la interfaz", "s14": "1.4 Ayuda, comentarios y avisos de versión",
        "ch2": "2. Generar hojas de respuestas", "s21": "2.1 Configurar la plantilla", "s22": "2.2 Guardar y revisar el PDF", "s23": "2.3 Anatomía de la hoja generada",
        "ch3": "3. Preparar los escaneos", "s31": "3.1 Cómo escanear o fotografiar", "s32": "3.2 Formatos y organización",
        "ch4": "4. Corregir exámenes paso a paso", "s41": "4.1 Añadir las plantillas", "s42": "4.2 Respuestas correctas y puntuación",
        "s43": "4.3 Cómo se calcula la nota final", "s44": "4.4 Cargar respuestas correctas desde Excel, CSV o una hoja", "s45": "4.5 Carpetas y ejecución de la corrección",
        "ch5": "5. Interpretar los resultados", "s51": "5.1 Registro y notas por alumno", "s52": "5.2 Archivos y libros Excel", "s53": "5.3 Ejemplo completo de notas",
        "ch6": "6. Resolver incidencias en revisión manual", "s61": "6.1 El flujo de revisión paso a paso", "s62": "6.2 Respuestas dudosas y DNI", "s63": "6.3 DNI repetidos y hojas con error", "s64": "6.4 Si no se pueden guardar las correcciones",
        "ch7": "7. Recalcular y ajustar notas sin volver a escanear", "s71": "7.1 Corregir sin respuestas correctas y añadirlas después", "s72": "7.2 Cambiar respuestas correctas, puntuación o ponderación", "s73": "7.3 Ejemplos de ponderación y recuperación",
        "ch8": "8. Solución de problemas y comprobaciones finales", "s81": "8.1 Mensajes frecuentes y cómo actuar", "s82": "8.2 Lista de comprobación final",
        "ch9": "9. Cómo citar, licencias y difusión", "s91": "9.1 Autoría y afiliación", "s92": "9.2 Cómo citar CorrecTest y este manual", "s93": "9.3 Licencias y códigos QR",
    },
    "eu": {
        "intro": "Nola erabili eskuliburu hau", "toc": "Aurkibidea",
        "ch1": "1. Instalazioa eta lehen hasiera", "s11": "1.1 Bi lan egiteko modu", "s12": "1.2 Hasierako pantaila",
        "s13": "1.3 Interfazaren hizkuntza", "s14": "1.4 Laguntza, iritziak eta bertsio-abisuak",
        "ch2": "2. Erantzun-orriak sortzea", "s21": "2.1 Txantiloia konfiguratzea", "s22": "2.2 PDFa gorde eta gainbegiratzea", "s23": "2.3 Sortutako orriaren anatomia",
        "ch3": "3. Eskaneatuak prestatzea", "s31": "3.1 Nola eskaneatu edo argazkia atera", "s32": "3.2 Formatuek eta antolamendua",
        "ch4": "4. Azterketak urratsez urrats zuzentzea", "s41": "4.1 Txantiloiak gehitzea", "s42": "4.2 Erantzun zuzenak eta puntuazioa",
        "s43": "4.3 Azken nota nola kalkulatzen den", "s44": "4.4 Erantzun zuzenak kargatzea Excel, CSV edo orri batetik", "s45": "4.5 Karpetak eta zuzenketaren exekuzioa",
        "ch5": "5. Emaitzak interpretatzea", "s51": "5.1 Erregistroa eta notak ikasleka", "s52": "5.2 Fitxategiak eta Excel koadernoak", "s53": "5.3 Noten adibide osoa",
        "ch6": "6. Gorabeherak ebaztea eskuzko berrikuspenean", "s61": "6.1 Berrikuspen-fluxua urratsez urrats", "s62": "6.2 Erantzun zalantzagarriak eta DNIA", "s63": "6.3 DNI bikoiztuak eta errorea duten orriak", "s64": "6.4 Zuzenketak ezin badira gorde",
        "ch7": "7. Notak berriz kalkulatzea eta doitzea eskaneatu gabe", "s71": "7.1 Erantzun zuzenik gabe zuzendu eta gero gehitu", "s72": "7.2 Erantzun zuzenak, puntuazioa edo haztatzea aldatzea", "s73": "7.3 Haztatzearen eta berreskurapenaren adibideak",
        "ch8": "8. Arazoak konpontzea eta azken egiaztapenak", "s81": "8.1 Mezu ohikoak eta zer egin", "s82": "8.2 Azken egiaztapen-zerrenda",
        "ch9": "9. Nola aipatu, lizentziak eta hedapena", "s91": "9.1 Egiletza eta afiliazioa", "s92": "9.2 Nola aipatu CorrecTest eta eskuliburu hau", "s93": "9.3 Lizentziak eta QR kodeak",
    },
    "en": {
        "intro": "How to use this manual", "toc": "Contents",
        "ch1": "1. Installation and first start", "s11": "1.1 Two ways to work", "s12": "1.2 The start screen",
        "s13": "1.3 Interface language", "s14": "1.4 Help, feedback and release notices",
        "ch2": "2. Generate answer sheets", "s21": "2.1 Configure the template", "s22": "2.2 Save and check the PDF", "s23": "2.3 Anatomy of the generated sheet",
        "ch3": "3. Prepare the scans", "s31": "3.1 How to scan or photograph", "s32": "3.2 Formats and organisation",
        "ch4": "4. Grade exams step by step", "s41": "4.1 Add the templates", "s42": "4.2 Correct answers and scoring",
        "s43": "4.3 How the final grade is calculated", "s44": "4.4 Load correct answers from Excel, CSV or a sheet", "s45": "4.5 Folders and running the grading",
        "ch5": "5. Interpret the results", "s51": "5.1 Log and grades by student", "s52": "5.2 Files and Excel workbooks", "s53": "5.3 Full grades example",
        "ch6": "6. Resolve issues in manual review", "s61": "6.1 The review flow step by step", "s62": "6.2 Doubtful answers and DNI", "s63": "6.3 Duplicate DNIs and sheets with errors", "s64": "6.4 If the corrections cannot be saved",
        "ch7": "7. Recalculate and adjust grades without scanning again", "s71": "7.1 Grade without correct answers and add them later", "s72": "7.2 Change correct answers, scoring or weighting", "s73": "7.3 Weighting and recovery examples",
        "ch8": "8. Troubleshooting and final checks", "s81": "8.1 Frequent messages and what to do", "s82": "8.2 Final checklist",
        "ch9": "9. Citing, licences and dissemination", "s91": "9.1 Authorship and affiliation", "s92": "9.2 How to cite CorrecTest and this manual", "s93": "9.3 Licences and QR codes",
    },
}

META = {
    "es": {
        "title": f"CorrecTest {VERSION} — Manual de uso y resolución de incidencias",
        "subject": "Guía práctica con capturas reales para generar plantillas, corregir exámenes tipo test y resolver incidencias. Manual con licencia CC BY 4.0. Autoría: Rubén Olveira-Araujo (ORCID 0000-0003-4797-8746), Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU), Facultad de Ciencias Sociales y de la Comunicación, Departamento de Comunicación Audiovisual y Publicidad.",
        "keywords": f"CorrecTest, corrector de exámenes, hoja de respuestas, OMR, revisión manual, DNI, Excel, análisis de ítems, KR-20, CC BY 4.0, Rubén Olveira-Araujo, ORCID {ORCID}, EHU, UPV/EHU",
        "creator": "CorrecTest · Guía práctica",
    },
    "eu": {
        "title": f"CorrecTest {VERSION} — Erabilera-eskuliburua eta gorabeheren ebazpena",
        "subject": "Erantzun-orriak sortzeko, test motako azterketak zuzentzeko eta gorabeherak ebazteko gida praktikoa, benetako pantaila-argazkiekin. Eskuliburua CC BY 4.0 lizentziarekin. Egiletza: Rubén Olveira-Araujo (ORCID 0000-0003-4797-8746), Euskal Herriko Unibertsitatea / Universidad del País Vasco (EHU), Gizarte eta Komunikazio Zientzien Fakultatea, Ikus-entzunezko Komunikazio eta Publizitate Saila.",
        "keywords": f"CorrecTest, azterketa-zuzentzailea, erantzun-orria, OMR, eskuzko berrikuspena, DNI, Excel, itemen analisia, KR-20, CC BY 4.0, Rubén Olveira-Araujo, ORCID {ORCID}, EHU, UPV/EHU",
        "creator": "CorrecTest · Gida praktikoa",
    },
    "en": {
        "title": f"CorrecTest {VERSION} — User manual and troubleshooting",
        "subject": "Practical guide with real screenshots to generate answer sheets, grade multiple-choice exams and resolve doubtful marks. Manual licensed under CC BY 4.0. Author: Rubén Olveira-Araujo (ORCID 0000-0003-4797-8746), University of the Basque Country / Euskal Herriko Unibertsitatea (EHU), Faculty of Social Sciences and Communication, Department of Audiovisual Communication and Advertising.",
        "keywords": f"CorrecTest, exam grading, answer sheet, OMR, manual review, DNI, Excel, item analysis, KR-20, CC BY 4.0, Rubén Olveira-Araujo, ORCID {ORCID}, EHU, UPV/EHU",
        "creator": "CorrecTest · Practical guide",
    },
}


def _full_manual(lang):
    return {
        "id": lang,
        "lang": lang,
        "template": f"manual_{lang}.html",
        "output": "Manual_CorrecTest.pdf" if lang == "es" else f"Manual_CorrecTest_{lang}.pdf",
        "chapters": CHAPTERS[lang],
        "entries": list(CHAPTERS[lang].keys()),
        "meta": META[lang],
        "header": HEADERS[lang],
        "footer": FOOTERS[lang],
        "page_label": PAGE_LABELS[lang],
        "affiliation": AFFILIATIONS[lang],
        "has_cover": True,
        "toc_key": "toc",
    }


MANUALS = [_full_manual("es"), _full_manual("eu"), _full_manual("en")]
MANUALS.append({
    "id": "guia", "lang": "es", "template": "guia_rapida_es.html", "output": "Guia_Rapida_CorrecTest.pdf",
    "chapters": {}, "entries": [], "has_cover": False, "toc_key": None,
    "meta": {
        "title": f"CorrecTest {VERSION} — Guía rápida",
        "subject": "Guía rápida imprimible de CorrecTest: ruta en cinco pasos, configuración, incidencias frecuentes y cita. Licencia CC BY 4.0. Autoría: Rubén Olveira-Araujo (ORCID 0000-0003-4797-8746), Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU).",
        "keywords": f"CorrecTest, guía rápida, corrector de exámenes, hoja de respuestas, CC BY 4.0, Rubén Olveira-Araujo, ORCID {ORCID}, EHU",
        "creator": "CorrecTest · Guía rápida",
    },
    "header": ("CorrecTest · Guía rápida de uso", f"Versión {VERSION}"),
    "footer": FOOTERS["es"],
    "page_label": PAGE_LABELS["es"],
    "affiliation": AFFILIATIONS["es"],
})


def browser_executable():
    base = Path.home() / "AppData/Local/ms-playwright"
    for folder in sorted(base.glob("chromium-*"), reverse=True):
        candidate = folder / "chrome-win64" / "chrome.exe"
        if candidate.exists():
            return str(candidate)
    raise RuntimeError("No Chromium executable found in ms-playwright")


def render(html_name, pdf_name):
    html_path = HERE / html_name
    pdf_path = HERE / pdf_name
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=browser_executable(), headless=True)
        page = browser.new_page()
        page.goto(html_path.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.pdf(path=str(pdf_path), prefer_css_page_size=True, print_background=True)
        browser.close()
    return pdf_path


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def make_qr(name, data):
    import qrcode

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=1)
    qr.add_data(data)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#1F3864", back_color="#FFFFFF").convert("RGB")
    target = COMUN / f"{name}.png"
    image.save(target, optimize=True)
    return target


def prepare_qr():
    COMUN.mkdir(parents=True, exist_ok=True)
    make_qr("qr_repo", REPO_URL)
    make_qr("qr_releases", RELEASES_URL)
    if DOI_VERSION:
        make_qr("qr_doi", DOI_URL)
    else:
        stale = COMUN / "qr_doi.png"
        if stale.exists():
            stale.unlink()


def config_values(manual):
    lang = manual["lang"]
    aff = manual["affiliation"]
    if DOI_VERSION:
        doi_text = DOI_VERSION
        doi_qr = '<img src="doc_assets/comun/qr_doi.png" alt="QR DOI">'
        apa_software_url = DOI_URL
        apa_manual_url = DOI_URL
    else:
        doi_text = DOI_PENDING[lang]
        doi_qr = f'<div class="qr-pending">{DOI_PENDING_SHORT[lang]}</div>'
        apa_software_url = REPO_URL
        apa_manual_url = RELEASES_URL
    concept_doi = CONCEPT_DOI or DOI_VERSION or DOI_PENDING[lang]
    concept_doi_url = CONCEPT_DOI_URL if CONCEPT_DOI else (DOI_URL if DOI_VERSION else REPO_URL)
    values = {
        "version": VERSION,
        "author": AUTHOR,
        "orcid": ORCID,
        "orcid_url": ORCID_URL,
        "univ": aff["univ"],
        "faculty": aff["faculty"],
        "department": aff["department"],
        "affiliation_full": aff["full"],
        "faculty_dept": aff["fac_dept"],
        "repo_url": REPO_URL,
        "releases_url": RELEASES_URL,
        "repo_label": REPO_LABEL,
        "releases_label": RELEASES_LABEL,
        "doi_text": doi_text,
        "doi_qr": doi_qr,
        "doi_version": DOI_VERSION or DOI_PENDING[lang],
        "doi_version_url": DOI_URL if DOI_VERSION else REPO_URL,
        "doi_concept": concept_doi,
        "doi_concept_url": concept_doi_url,
        "apa_software_url": apa_software_url,
        "apa_manual_url": apa_manual_url,
        "apa_publisher": "Zenodo" if DOI_VERSION else "GitHub",
    }
    if lang == "es":
        values["date_label"] = "Diciembre de 2026"
    elif lang == "eu":
        values["date_label"] = "2026ko abendua"
    else:
        values["date_label"] = "December 2026"
    return values


def apply_config(html_text, manual):
    for key, value in config_values(manual).items():
        html_text = html_text.replace("{{" + key + "}}", value)
    return html_text


def heading_pages(pdf_path, manual):
    doc = fitz.open(pdf_path)
    pages = {}
    large = []
    for page in doc:
        fragments = []
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                if spans and max(s["size"] for s in spans) >= 13:
                    fragments.append("".join(s["text"] for s in spans))
        large.append(norm(" ".join(fragments)))
    for key in manual["entries"]:
        target = norm(manual["chapters"][key])
        hits = [i + 1 for i, text in enumerate(large) if target in text]
        if not hits:
            raise RuntimeError(f"Heading not found for {key!r} ({target!r}) in {pdf_path.name}")
        pages[key] = hits[0]
    toc_title = norm(manual["chapters"][manual["toc_key"]])
    toc_hits = [i + 1 for i, text in enumerate(large) if toc_title in text]
    if not toc_hits:
        raise RuntimeError(f"TOC page not found ({toc_title!r}) in {pdf_path.name}")
    pages[manual["toc_key"]] = toc_hits[0]
    doc.close()
    return pages


def render_with_numbers(manual):
    template = (HERE / manual["template"]).read_text(encoding="utf-8")
    html_text = apply_config(template, manual)
    guess_html = HERE / "manual_guess.html"
    final_html = HERE / "manual_final.html"
    if not manual["entries"]:
        final_html.write_text(html_text, encoding="utf-8")
        return render("manual_final.html", "manual_raw.pdf"), {}
    needed = set(re.findall(r"\{\{([a-z0-9_]+)\}\}", html_text))
    known = set(manual["entries"]) | {manual["toc_key"]}
    if needed - known:
        raise RuntimeError(f"Unknown markers in {manual['template']}: {sorted(needed - known)}")
    guess_html.write_text(re.sub(r"\{\{[a-z0-9_]+\}\}", "00", html_text), encoding="utf-8")
    guess_pdf = render("manual_guess.html", "manual_guess.pdf")
    pages = heading_pages(guess_pdf, manual)
    print("Heading pages:", {k: v for k, v in pages.items() if k != manual["toc_key"]}, flush=True)
    final_html.write_text(re.sub(r"\{\{([a-z0-9_]+)\}\}", lambda m: str(pages[m.group(1)]), html_text), encoding="utf-8")
    raw = render("manual_final.html", "manual_raw.pdf")
    pages2 = heading_pages(raw, manual)
    if pages2 != pages:
        print("Pagination changed; renumbering.", flush=True)
        pages = pages2
        final_html.write_text(re.sub(r"\{\{([a-z0-9_]+)\}\}", lambda m: str(pages[m.group(1)]), html_text), encoding="utf-8")
        raw = render("manual_final.html", "manual_raw.pdf")
        pages2 = heading_pages(raw, manual)
        if pages2 != pages:
            raise RuntimeError(f"Paginator did not stabilise: {pages} vs {pages2}")
    return raw, pages


def stamp(raw, pages, manual, output):
    doc = fitz.open(raw)
    total = len(doc)
    navy = (31 / 255, 56 / 255, 100 / 255)
    muted = (91 / 255, 107 / 255, 128 / 255)
    rule = (217 / 255, 226 / 255, 239 / 255)
    header_left, header_right = manual["header"]
    aff = manual["affiliation"]
    first_page = 1 if manual["has_cover"] else 0
    for idx in range(first_page, total):
        page = doc[idx]
        page.insert_text((46, 32), header_left, fontname="helv", fontsize=7.3, color=navy)
        page.insert_textbox(fitz.Rect(360, 23, 550, 36), header_right, fontname="helv",
                            fontsize=7.3, color=muted, align=fitz.TEXT_ALIGN_RIGHT)
        page.draw_line(fitz.Point(46, 40.5), fitz.Point(549.3, 40.5), color=rule, width=0.55)
        page.draw_line(fitz.Point(46, 772), fitz.Point(549.3, 772), color=rule, width=0.55)
        if LOGO_PATH.exists():
            page.insert_image(fitz.Rect(46, 780, 66, 800), filename=str(LOGO_PATH), keep_proportion=True)
        page.insert_text((70, 787.5), aff["univ"], fontname="helv", fontsize=6.5, color=navy)
        page.insert_text((70, 796.5), aff["fac_dept"], fontname="helv", fontsize=6.0, color=muted)
        page.insert_text((70, 806.5), manual["footer"], fontname="helv", fontsize=6.2, color=muted)
        page.insert_textbox(fitz.Rect(380, 797, 550, 811), manual["page_label"].format(n=idx + 1, total=total),
                            fontname="hebo", fontsize=7.2, color=navy, align=fitz.TEXT_ALIGN_RIGHT)
    meta = manual["meta"]
    doc.set_metadata({
        "title": meta["title"],
        "author": AUTHOR,
        "subject": meta["subject"],
        "keywords": meta["keywords"],
        "creator": meta["creator"],
        "producer": "Chromium / PyMuPDF",
        "creationDate": "D:20261217120000+01'00'",
        "modDate": "D:20261217120000+01'00'",
    })
    if manual["entries"]:
        toc = [[1, "Portada", 1], [1, manual["chapters"]["intro"], pages["intro"]],
               [1, manual["chapters"][manual["toc_key"]], pages[manual["toc_key"]]]]
        for key in manual["entries"]:
            if key in ("intro", manual["toc_key"]):
                continue
            if key.startswith("ch"):
                toc.append([1, manual["chapters"][key], pages[key]])
            elif key.startswith("s") and len(key) == 3:
                toc.append([2, manual["chapters"][key], pages[key]])
        doc.set_toc(toc)
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output), garbage=3, deflate=True)
    doc.close()


def build(manual, output=None):
    raw, pages = render_with_numbers(manual)
    target = Path(output) if output else REPO / manual["output"]
    stamp(raw, pages, manual, target)
    doc = fitz.open(target)
    text = " ".join(page.get_text() for page in doc)
    print(f"PDF: {target}  ({target.stat().st_size / 1024 / 1024:.2f} MB), {len(doc)} pages, {len(doc.get_toc())} bookmarks")
    if "{{" in text or "}}" in text:
        print("WARNING: unresolved double braces found in extracted text", flush=True)
    doc.close()
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build CorrecTest manuals")
    parser.add_argument("--only", choices=["es", "eu", "en", "guia"], help="build only one manual")
    parser.add_argument("--output", help="optional output PDF path (only with --only)")
    parser.add_argument("--skip-qr", action="store_true", help="do not regenerate QR codes")
    args = parser.parse_args(argv)
    if not args.skip_qr:
        prepare_qr()
    selected = [m for m in MANUALS if not args.only or m["id"] == args.only]
    if args.output and len(selected) != 1:
        raise SystemExit("--output requires --only")
    for manual in selected:
        build(manual, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
