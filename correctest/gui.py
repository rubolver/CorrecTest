"""CorrecTest desktop interface: template generation and grading with grades."""
import json
import math
import queue
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from . import __version__, keys, correction, dialogs, generator, i18n, reports, internals, template, review, support
from . import design
from .i18n import t
from .resources import resource_path, license_text

APP = "CorrecTest"
TAGLINE = "Automated Multiple-Choice Exam Correction for Higher Education"
AUTHOR = "Rubén Olveira-Araujo"
COPYRIGHT = f"© 2026 {AUTHOR}"
ORCID = "0000-0003-4797-8746"
ORCID_URL = f"https://orcid.org/{ORCID}"
DOI = "10.5281/zenodo.25333474"
DOI_URL = f"https://doi.org/{DOI}"
INSTITUTION_HEADING_KEY = "Autoría e institución"
INSTITUTION_KEY = "Universidad del País Vasco / Euskal Herriko Unibertsitatea (EHU)"
FACULTY_KEY = "Facultad de Ciencias Sociales y de la Comunicación"
DEPARTMENT_KEY = "Departamento de Comunicación Audiovisual y Publicidad"
NAVY = "#1F3864"
FONT = "Segoe UI"


def _ehu_logo(master, size, *, logo_size=None, radius=None):
    """Return a Tk image of the EHU logo, optionally clipped to a rounded white tile."""
    try:
        from PIL import Image, ImageDraw, ImageTk
        with Image.open(resource_path("logo_EHU.png")) as source:
            logo = source.convert("RGBA")
        target = logo_size or size
        scale = min(target / logo.width, target / logo.height)
        resample = getattr(Image, "Resampling", Image).LANCZOS
        logo = logo.resize(
            (max(1, round(logo.width * scale)), max(1, round(logo.height * scale))),
            resample,
        )
        canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
        canvas.alpha_composite(logo, ((size - logo.width) // 2, (size - logo.height) // 2))
        if radius is not None:
            mask = Image.new("L", (size, size), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                (0, 0, size - 1, size - 1), radius=radius, fill=255)
            tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            tile.paste(canvas, (0, 0), mask)
            canvas = tile
        return ImageTk.PhotoImage(canvas, master=master)
    except (OSError, ValueError, ImportError, tk.TclError):
        return None


def _documents():
    for name in ("Documents", "Documentos"):
        path = Path.home() / name
        if path.exists():
            return path
    return Path.home()


def _desktop():
    return dialogs.desktop_folder()


def _toml_string(text):
    return json.dumps(str(text), ensure_ascii=False)


DEFAULT_SCORING = {"acierto": 1.0, "fallo": -1 / 3, "blanco": 0.0, "nota_sobre": 10.0}


def _config_toml(templates, template_info, keys, scoring):
    """Build correccion.toml with templates, optional answer keys, scoring and weighting."""
    mode = str(scoring.get("ponderacion") or "igual").strip().lower()
    weights = dict(scoring.get("pesos") or {})
    lines = [
        "plantillas = [" + ", ".join(_toml_string(p) for p in templates) + "]",
        'opciones = "ABCD"',
        f'acierto = {float(scoring["acierto"])!r}',
        f'fallo = {float(scoring["fallo"])!r}',
        f'blanco = {float(scoring["blanco"])!r}',
        f'nota_sobre = {float(scoring["nota_sobre"])!r}',
        f'ponderacion = {_toml_string(mode)}',
    ]
    if keys.get(""):
        lines.append(f'clave = {_toml_string(keys[""])}')
    lines += ["", "[claves]"]
    for _p, code, _n, _o in template_info:
        if code:
            lines.append(f'{code} = {_toml_string(keys.get(code, ""))}')
    if mode == "manual":
        lines += ["", "[pesos]"]
        for _p, code, _n, _o in template_info:
            if code:
                lines.append(f"{code} = {float(weights.get(code, 1.0))!r}")
    return "\n".join(lines) + "\n"


def _open_path(path):
    path = str(path)
    try:
        if sys.platform.startswith("win"):
            # Run Explorer in a separate process to avoid loading shell extensions here.
            subprocess.Popen(["explorer", path])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception as e:
        messagebox.showerror(t("No se puede abrir"), f"{path}\n{e}")


def _initial_folder(text, default):
    try:
        p = Path(str(text)).expanduser()
        if p.is_dir():
            return p
        if p.parent.is_dir():
            return p.parent
    except OSError:
        pass
    return default


class Application:
    def __init__(self, root):
        self.root = root
        self._busy = False
        root.title(f"{APP} — {t('Exámenes tipo test')}")
        self._fit_window()
        self._styles()
        self._build_interface()

    def _fit_window(self):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        width = min(1140, max(900, screen_width - 80))
        height = min(980, max(560, screen_height - 120))
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(min(900, width), min(520, height))

    def _build_interface(self):
        self.root.title(f"{APP} — {t('Exámenes tipo test')}")
        self._header()
        self._institutional_footer()
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(10, 8))
        self.frame_templates, self.canvas_templates, self.scroll_templates = self._create_tab(
            f"  1. {t('Generar plantilla')}  ")
        self.frame_grading, self.canvas_grading, self.scroll_grading = self._create_tab(
            f"  2. {t('Corregir exámenes')}  ")
        self.frame_help, self.canvas_help, self.scroll_help = self._create_tab(
            f"  3. {t('Ayuda y comentarios')}  ")
        self._build_templates()
        self._build_grading()
        self._build_help_tab()

    def _create_tab(self, title):
        container = ttk.Frame(self.notebook)
        self.notebook.add(container, text=title)
        canvas = tk.Canvas(container, bg="#F3F5F9", highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = ttk.Frame(canvas, padding=20)
        window = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _actualizar_region(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _ajustar_ancho(event):
            canvas.itemconfigure(window, width=event.width)

        inner.bind("<Configure>", _actualizar_region)
        canvas.bind("<Configure>", _ajustar_ancho)
        canvas.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))
        inner.bind("<MouseWheel>",
                      lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))
        return inner, canvas, scrollbar

    # ------------------------------------------------------------------ styles
    def _styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.root.configure(bg="#F3F5F9")
        style.configure(".", font=(FONT, 10))
        style.configure("TFrame", background="#F3F5F9")
        style.configure("TLabel", background="#F3F5F9")
        style.configure("TLabelframe", background="#F3F5F9")
        style.configure("TLabelframe.Label", background="#F3F5F9", foreground=NAVY,
                        font=(FONT, 10, "bold"))
        style.configure("TNotebook", background="#F3F5F9", borderwidth=0)
        style.configure("TNotebook.Tab", font=(FONT, 10, "bold"), padding=(14, 8))
        style.map("TNotebook.Tab", background=[("selected", "#FFFFFF")],
                  foreground=[("selected", NAVY)])
        style.configure("TButton", padding=(10, 6))
        style.configure("Accent.TButton", font=(FONT, 10, "bold"), padding=(12, 8))
        style.configure("Treeview", rowheight=26)
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"))

    def _header(self):
        header_bar = tk.Frame(self.root, bg=NAVY, height=66)
        header_bar.pack(fill="x")
        header_bar.pack_propagate(False)
        tk.Label(header_bar, text=APP, bg=NAVY, fg="white", font=(FONT, 20, "bold")).pack(
            side="left", padx=(20, 12), pady=12)
        tk.Label(header_bar, text=TAGLINE, bg=NAVY,
                 fg="#D9E2F3", font=(FONT, 10, "italic")).pack(side="left", pady=18)
        language_style = dict(bg=NAVY, fg="#D9E2F3", activebackground="#2E4A7D",
                              activeforeground="white", relief="flat", bd=0,
                              highlightthickness=0, cursor="hand2",
                              font=(FONT, 10, "underline"))
        tk.Button(header_bar, text=t("Acerca de"), command=self._show_about,
                  **language_style).pack(side="right", padx=(0, 20), pady=18)
        self.btn_language = tk.Button(
            header_bar, text=t("Idioma: {nombre}", nombre=i18n.NAMES[i18n.language()]),
            command=self._change_language, **language_style)
        self.btn_language.pack(side="right", padx=(0, 10), pady=18)

    def _institutional_footer(self):
        footer = tk.Frame(self.root, bg="#FFFFFF", height=36,
                          highlightthickness=1, highlightbackground="#D5DDEA")
        footer.pack(side="bottom", fill="x")
        footer.pack_propagate(False)
        self._footer_logo = _ehu_logo(self.root, 26)
        if self._footer_logo is not None:
            tk.Label(footer, image=self._footer_logo, bg="#FFFFFF", bd=0).pack(
                side="left", padx=(20, 8), pady=4)
            text_padx = 0
        else:
            text_padx = 20
        tk.Label(footer, text=t(INSTITUTION_KEY), bg="#FFFFFF", fg="#44546A",
                 font=(FONT, 9)).pack(side="left", padx=(text_padx, 8), pady=6)
        tk.Label(footer, text=f"{APP} {__version__} · {t('Licencia MIT')}", bg="#FFFFFF",
                 fg="#44546A", font=(FONT, 9)).pack(side="right", padx=(8, 20), pady=6)
        tk.Label(footer, text=COPYRIGHT, bg="#FFFFFF", fg="#44546A",
                 font=(FONT, 9)).pack(side="right", padx=(12, 0), pady=6)

    def _change_language(self):
        if self._busy:
            return
        status = self._save_interface_state()
        i18n.set_language(i18n.next_language())
        for child in self.root.winfo_children():
            child.destroy()
        self._styles()
        self._build_interface()
        self._restore_interface_state(status)

    def _save_interface_state(self):
        current_default = "\n".join(generator.default_instructions())
        current = self.txt_instructions.get("1.0", "end-1c")
        return {
            "modelo": self.var_model.get(),
            "bloque": self.var_block.get(),
            "items": self.var_items.get(),
            "opciones": self.var_options.get(),
            "asignatura": self.var_subject.get(),
            "convocatoria": self.var_session.get(),
            "instrucciones": current,
            "instrucciones_por_defecto": current.strip() == current_default.strip(),
            "salida_plantilla": self.var_template_output.get(),
            "logo": self.var_logo.get(),
            "selector_propio": bool(self.var_custom_dialog.get()),
            "ultima_plantilla": self.last_template,
            "ultimo_layout": self.last_template_layout,
            "rutas_plantillas": list(self.template_paths),
            "info_plantillas": list(self.template_info),
            "claves": {c: var.get() for c, (var, _n, _o) in self.key_entries.items()},
            "no_key": {c: bool(var.get()) for c, var in getattr(self, "no_key_vars", {}).items()},
            "puntuacion": {c: var.get() for c, var in self.scoring_vars.items()},
            "ponderacion": self.var_weighting.get(),
            "pesos": {c: var.get() for c, var in self.weight_vars.items()},
            "escaneos": self.var_scans.get(),
            "salida_corregir": self.var_results_output.get(),
            "abrir": bool(self.var_open.get()),
            "datos_resultados": self.results_data,
            "carpeta_resultados": self.results_folder,
            "ultima_carpeta_resultados": self.last_results_folder,
            "servidor_revision": self.review_server,
            "guardados_vistos": self._saved_seen,
            "log": self.txt_log.get("1.0", "end-1c"),
            "pestana": self.notebook.index("current"),
            "pestana_salida": self.output_tabs.index("current"),
        }

    def _restore_interface_state(self, status):
        self.var_model.set(status["modelo"])
        block = str(status["bloque"]).strip()
        self.var_block.set(block if block.isdigit() else t("Sin bloque"))
        self.var_items.set(status["items"])
        self.var_options.set(status["opciones"])
        self.var_subject.set(status["asignatura"])
        self.var_session.set(status["convocatoria"])
        self.txt_instructions.delete("1.0", "end")
        instructions = ("\n".join(generator.default_instructions())
                         if status["instrucciones_por_defecto"] else status["instrucciones"])
        self.txt_instructions.insert("1.0", instructions)
        self.var_template_output.set(status["salida_plantilla"])
        self.var_logo.set(status.get("logo", ""))
        self.var_custom_dialog.set(status["selector_propio"])
        self.last_template = status["ultima_plantilla"]
        self.last_template_layout = status["ultimo_layout"]
        if self.last_template is not None and self.last_template_layout is not None:
            details = self._template_details(self.last_template_layout)
            self.lbl_template.config(text=t("Plantilla creada: {salida}  ({detalles})",
                                             salida=self.last_template, detalles=details))
            self.btn_open_template.config(state="normal")
        self.template_paths = list(status["rutas_plantillas"])
        self.template_info = list(status["info_plantillas"])
        for p, code, n_items, options in self.template_info:
            self.lst_templates.insert(
                "end", self._template_info_label(p, code, n_items, options))
        self.results_data = status["datos_resultados"]
        self.results_folder = status["carpeta_resultados"]
        self.last_results_folder = status["ultima_carpeta_resultados"]
        self.var_scans.set(status["escaneos"])
        self.var_results_output.set(status["salida_corregir"])
        self.var_open.set(status["abrir"])
        if self.template_info:
            self._render_grading_keys()
        elif self.results_data:
            self._render_grading_keys(use_config=self.results_data.get("config"))
        for code, value in status["claves"].items():
            if code in self.key_entries:
                self.key_entries[code][0].set(value)
        for code, value in status.get("no_key", {}).items():
            if code in getattr(self, "no_key_vars", {}):
                self.no_key_vars[code].set(value)
        for code in getattr(self, "key_widgets", {}):
            self._sync_no_key(code)
        for field, value in status["puntuacion"].items():
            if field in self.scoring_vars:
                self.scoring_vars[field].set(value)
        self.var_weighting.set(status["ponderacion"])
        for code, value in status["pesos"].items():
            if code in self.weight_vars:
                self.weight_vars[code].set(value)
        self._update_weights()
        self.review_server = status["servidor_revision"]
        self._saved_seen = status["guardados_vistos"]
        if status["log"]:
            self._set_log(status["log"])
        if self.results_data:
            self._fill_grades_table(self.results_data)
            self.btn_recalculate.config(state="normal")
            self.btn_open_results.config(state="normal")
            hay_revision = self._review_available(self.results_data, self.results_folder)
            self.btn_review.config(state="normal" if hay_revision else "disabled")
            if self.results_folder:
                self.lbl_grading_status.config(
                    text=t("Resultados anteriores cargados de {carpeta}. Puedes cambiar las respuestas "
                           "correctas o la puntuación y pulsar «Recalcular notas» sin volver a leer "
                           "los escaneos.",
                           carpeta=self.results_folder))
        elif self.results_folder or self.last_results_folder:
            self.btn_open_results.config(state="normal")
        try:
            self.notebook.select(int(status["pestana"]))
        except (tk.TclError, ValueError, IndexError):
            pass
        try:
            self.output_tabs.select(int(status["pestana_salida"]))
        except (tk.TclError, ValueError, IndexError):
            pass

    def _show_about(self):
        dlg = tk.Toplevel(self.root)
        self._build_about(dlg)
        dlg.bind("<Escape>", lambda _e: dlg.destroy())
        dlg.update_idletasks()
        try:
            x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - dlg.winfo_width()) // 2)
            y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - dlg.winfo_height()) // 2)
            dlg.geometry(f"+{max(0, x)}+{max(0, y)}")
        except tk.TclError:
            pass
        dlg.grab_set()
        dlg.focus_set()
        self.root.wait_window(dlg)

    def _build_about(self, dlg):
        dlg.title(t("Acerca de CorrecTest"))
        dlg.transient(self.root)
        dlg.resizable(False, False)
        dlg.configure(bg="#F3F5F9")

        header_frame = tk.Frame(dlg, bg=NAVY)
        header_frame.pack(fill="x")
        self._about_logo = _ehu_logo(dlg, 86, logo_size=76, radius=14)
        if self._about_logo is not None:
            tk.Label(header_frame, image=self._about_logo, bg=NAVY, bd=0).pack(
                side="right", padx=(12, 24), pady=15)
        header_text = tk.Frame(header_frame, bg=NAVY)
        header_text.pack(side="left", padx=(24, 8), pady=16)
        tk.Label(header_text, text=APP, bg=NAVY, fg="white", font=(FONT, 24, "bold")).pack(
            anchor="w")
        tk.Label(header_text, text=TAGLINE, bg=NAVY, fg="#D9E2F3",
                 font=(FONT, 10, "italic")).pack(anchor="w", pady=(3, 0))
        tk.Label(header_text, text=f"by {AUTHOR}", bg=NAVY, fg="#BFD0EA",
                 font=(FONT, 10)).pack(anchor="w", pady=(4, 0))

        body = ttk.Frame(dlg, padding=(24, 16))
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=t("Versión {version}", version=__version__),
                  font=(FONT, 10, "bold"), foreground=NAVY).pack(anchor="w")
        ttk.Label(body, text=t("Generación de plantillas de respuesta, corrección automática "
                                 "de exámenes tipo test y cálculo de notas finales. Funciona en "
                                 "local, sin IA ni servicios externos."),
                  wraplength=612, justify="left").pack(anchor="w", pady=(4, 12))

        card = tk.Frame(body, bg="#FFFFFF", highlightthickness=1,
                           highlightbackground="#CFD8E6", padx=14, pady=10)
        card.pack(fill="x", pady=(0, 14))
        tk.Frame(card, bg=NAVY, width=4).pack(side="left", fill="y", padx=(0, 12))
        institution = tk.Frame(card, bg="#FFFFFF")
        institution.pack(side="left", fill="x", expand=True)
        tk.Label(institution, text=t(INSTITUTION_HEADING_KEY).upper(), bg="#FFFFFF",
                 fg="#5B6B86", font=(FONT, 8, "bold")).pack(anchor="w")
        tk.Label(institution, text=AUTHOR, bg="#FFFFFF", fg="#1F2937",
                 font=(FONT, 11, "bold")).pack(anchor="w", pady=(3, 0))
        tk.Label(institution, text=t(INSTITUTION_KEY), bg="#FFFFFF", fg="#374151",
                 font=(FONT, 10), wraplength=540, justify="left").pack(
            anchor="w", pady=(2, 0))
        for affiliation_key in (FACULTY_KEY, DEPARTMENT_KEY):
            tk.Label(institution, text=t(affiliation_key), bg="#FFFFFF", fg="#374151",
                     font=(FONT, 10), wraplength=540, justify="left").pack(
                anchor="w", pady=(1, 0))
        tk.Button(institution, text=t("ORCID: {orcid}", orcid=ORCID), bg="#FFFFFF", fg=NAVY,
                  activebackground="#FFFFFF", activeforeground="#1F3864", relief="flat",
                  bd=0, highlightthickness=0, cursor="hand2", font=(FONT, 9, "underline"),
                  command=self._open_orcid).pack(anchor="w", pady=(3, 0))
        if DOI:
            tk.Button(institution, text=t("DOI: {doi}", doi=DOI), bg="#FFFFFF", fg=NAVY,
                      activebackground="#FFFFFF", activeforeground="#1F3864", relief="flat",
                      bd=0, highlightthickness=0, cursor="hand2", font=(FONT, 9, "underline"),
                      command=self._open_doi).pack(anchor="w", pady=(1, 0))

        ttk.Label(body, text=t("Licencia MIT"), font=(FONT, 10, "bold"),
                  foreground=NAVY).pack(anchor="w")
        frame = ttk.Frame(body)
        frame.pack(fill="both", expand=True, pady=(4, 12))
        text = tk.Text(frame, height=8, width=78, wrap="word", font=(FONT, 9),
                        relief="solid", borderwidth=1)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.config(yscrollcommand=scrollbar.set)
        text.insert("1.0", license_text().strip())
        text.config(state="disabled")
        text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        ttk.Button(body, text=t("Cerrar"), style="Accent.TButton",
                   command=dlg.destroy).pack(anchor="e")

    def _open_orcid(self):
        try:
            return bool(webbrowser.open(ORCID_URL, new=2))
        except Exception:
            return False

    def _open_doi(self):
        try:
            return bool(webbrowser.open(DOI_URL, new=2))
        except Exception:
            return False

    # ------------------------------------------------------------- help tab

    def _build_help_form(self, parent, kind, title_key):
        """Create one form action, its read-only link and its fallback message."""
        block = ttk.LabelFrame(parent, text=t(title_key), padding=12)
        block.pack(fill="x", pady=(0, 10))
        block.columnconfigure(0, weight=1)
        ttk.Button(
            block,
            text=t(title_key),
            style="Accent.TButton",
            command=lambda key=kind: self._open_form(key),
        ).grid(row=0, column=0, sticky="w")
        link_var = tk.StringVar(value=support.form_url(kind))
        entry = ttk.Entry(block, textvariable=link_var, state="readonly")
        entry.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(
            block,
            text=t("Copiar enlace"),
            command=lambda key=kind: self._copy_form_link(key),
        ).grid(row=1, column=1, padx=(8, 0), pady=(8, 0))
        feedback = tk.StringVar(value="")
        ttk.Label(
            block,
            textvariable=feedback,
            foreground="#9C0006",
            wraplength=760,
            justify="left",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.help_form_link_vars[kind] = link_var
        self.help_form_entries[kind] = entry
        self.help_form_feedback[kind] = feedback

    def _build_help_tab(self):
        """Build the local Help and feedback tab, with news first."""
        body = self.frame_help
        self.help_form_link_vars = {}
        self.help_form_entries = {}
        self.help_form_feedback = {}

        news = support.news_model()
        news_frame = ttk.LabelFrame(body, text=news["heading"], padding=12)
        news_frame.pack(fill="x", pady=(0, 10))
        self.help_news_frame = news_frame
        ttk.Label(
            news_frame,
            text=news["version_line"],
            font=(FONT, 10, "bold"),
            foreground=NAVY,
        ).pack(anchor="w")
        if news["items"]:
            for item in news["items"]:
                ttk.Label(
                    news_frame,
                    text=f"•  {item}",
                    wraplength=780,
                    justify="left",
                ).pack(anchor="w", pady=(3, 0))
        else:
            ttk.Label(
                news_frame,
                text=t("No hay novedades anunciadas."),
                wraplength=780,
                justify="left",
            ).pack(anchor="w", pady=(3, 0))
        ttk.Label(
            news_frame,
            text=news["upcoming_title"],
            font=(FONT, 10, "bold"),
            foreground=NAVY,
        ).pack(anchor="w", pady=(10, 0))
        ttk.Label(
            news_frame,
            text=news["upcoming_text"],
            wraplength=780,
            justify="left",
        ).pack(anchor="w", pady=(3, 0))
        self.help_updates_feedback = tk.StringVar(value="")
        self.help_updates_link_var = tk.StringVar(value=support.RELEASES_URL)
        self.help_updates_button = ttk.Button(
            news_frame,
            text=t("Ver versiones publicadas en GitHub"),
            command=self._open_releases,
        )
        self.help_updates_button.pack(anchor="w", pady=(10, 0))
        self.help_updates_fallback = ttk.Frame(news_frame)
        self.help_updates_fallback.columnconfigure(0, weight=1)
        ttk.Label(
            self.help_updates_fallback,
            textvariable=self.help_updates_feedback,
            foreground="#9C0006",
            wraplength=760,
            justify="left",
        ).grid(row=0, column=0, columnspan=2, sticky="w")
        self.help_updates_entry = ttk.Entry(
            self.help_updates_fallback,
            textvariable=self.help_updates_link_var,
            state="readonly",
        )
        self.help_updates_entry.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(
            self.help_updates_fallback,
            text=t("Copiar enlace"),
            command=self._copy_releases_link,
        ).grid(row=1, column=1, padx=(8, 0), pady=(8, 0))

        self._build_help_form(body, "problem", "Informar de un problema")
        self._build_help_form(body, "suggestion", "Sugerir una mejora")
        ttk.Label(
            body,
            text=t(
                "No incluyas datos personales (nombres, DNI/NIE, notas, imágenes ni "
                "archivos de alumnado). El envío se realiza a través de Google Forms, "
                "un servicio externo del proyecto."
            ),
            wraplength=780,
            justify="left",
            foreground=NAVY,
        ).pack(anchor="w", pady=(2, 4))
        ttk.Label(
            body,
            text=t(
                "Las incidencias y sugerencias se revisan según disponibilidad; no se "
                "garantiza respuesta individual ni un plazo concreto."
            ),
            wraplength=780,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        diag_frame = ttk.LabelFrame(body, text=t("Información de diagnóstico"), padding=12)
        diag_frame.pack(fill="x", pady=(0, 10))
        self.help_diagnostic_frame = diag_frame
        self.help_diagnostic_text = support.build_diagnostic()
        self.help_diagnostic_widget = tk.Text(
            diag_frame,
            height=6,
            wrap="word",
            font=(FONT, 9),
            relief="solid",
            borderwidth=1,
        )
        self.help_diagnostic_widget.insert("1.0", self.help_diagnostic_text)
        self.help_diagnostic_widget.configure(state="disabled")
        self.help_diagnostic_widget.pack(fill="x")
        ttk.Button(
            diag_frame,
            text=t("Copiar diagnóstico"),
            command=self._copy_diagnostic,
        ).pack(anchor="w", pady=(8, 0))

    def _open_form(self, kind):
        """Open the selected public form only after an explicit user action."""
        url = support.form_url(kind)
        try:
            opened = bool(webbrowser.open(url, new=2))
        except Exception:
            opened = False
        feedback = self.help_form_feedback.get(kind)
        if feedback is not None:
            feedback.set(
                ""
                if opened
                else t(
                    "No se pudo abrir el navegador. Copia este enlace y ábrelo manualmente:"
                )
            )
        if not opened:
            entry = self.help_form_entries.get(kind)
            if entry is not None:
                try:
                    entry.selection_range(0, "end")
                    entry.icursor(0)
                except tk.TclError:
                    pass
        return opened

    def _open_releases(self):
        """Open the public releases page only after an explicit user action."""
        try:
            opened = bool(webbrowser.open(support.RELEASES_URL, new=2))
        except Exception:
            opened = False
        if opened:
            self.help_updates_feedback.set("")
            if self.help_updates_fallback.winfo_manager():
                self.help_updates_fallback.pack_forget()
        else:
            self.help_updates_feedback.set(
                t(
                    "No se pudo abrir el navegador. Copia este enlace y ábrelo manualmente:"
                )
            )
            if not self.help_updates_fallback.winfo_manager():
                self.help_updates_fallback.pack(fill="x", pady=(8, 0))
            try:
                self.help_updates_entry.selection_range(0, "end")
                self.help_updates_entry.icursor(0)
            except tk.TclError:
                pass
        return opened

    def _copy_to_clipboard(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update_idletasks()

    def _copy_form_link(self, kind):
        self._copy_to_clipboard(support.form_url(kind))

    def _copy_releases_link(self):
        self._copy_to_clipboard(support.RELEASES_URL)

    def _copy_diagnostic(self):
        self._copy_to_clipboard(self.help_diagnostic_text)

    # --------------------------------------------------------------- async task
    def _launch_task(self, function, on_finish, button=None, progress=None, widgets=None):
        if self._busy:
            return
        self._busy = True
        if getattr(self, "btn_language", None) is not None:
            self.btn_language.config(state="disabled")
        targets = []
        if button is not None:
            targets.append(button)
        targets.extend(widgets or ())
        previous_states = {}
        for widget in targets:
            try:
                previous_states[widget] = str(widget.cget("state"))
                widget.config(state="disabled")
            except tk.TclError:
                pass
        if progress is not None:
            progress.start(12)
        work_queue = queue.Queue()

        def worker():
            try:
                result = function()
            except Exception as exc:  # shown in the interface
                work_queue.put((False, str(exc)))
            else:
                work_queue.put((True, result))

        threading.Thread(target=worker, daemon=True).start()

        def check():
            try:
                if not self.root.winfo_exists():
                    return
            except tk.TclError:
                return
            try:
                success, value = work_queue.get_nowait()
            except queue.Empty:
                self.root.after(80, check)
                return
            if progress is not None:
                try:
                    progress.stop()
                except tk.TclError:
                    return
            for widget, previous in previous_states.items():
                try:
                    widget.config(state="normal" if success else previous)
                except tk.TclError:
                    pass
            self._busy = False
            language_button = getattr(self, "btn_language", None)
            if language_button is not None:
                try:
                    language_button.config(state="normal")
                except tk.TclError:
                    pass
            if not success:
                messagebox.showerror(t("Error"), value, parent=self.root)
                return
            on_finish(value)

        self.root.after(80, check)

    # ============================================================== 1. Templates
    def _build_templates(self):
        f = self.frame_templates
        ttk.Label(f, text=t("Genera una hoja de respuestas lista para imprimir y corregir."),
                  font=(FONT, 11, "bold"), foreground=NAVY).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        ttk.Label(f, text=t("La hoja incluye encabezado de modelo y bloque, instrucciones, "
                            "rejilla de respuestas (de 2 a 5 opciones y columna X para anular), "
                            "casillas de DNI/NIE y marcas de esquina para la corrección automática."),
                  wraplength=900, justify="left").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(0, 16))

        ttk.Label(f, text=t("Modelo de examen:")).grid(row=2, column=0, sticky="w", pady=6)
        self.var_model = tk.StringVar(value="A")
        self.cmb_model = ttk.Combobox(f, textvariable=self.var_model, state="readonly",
                                       values=list(design.MODELS), width=8)
        self.cmb_model.grid(row=2, column=1, sticky="w", pady=6)

        ttk.Label(f, text=t("Bloque:")).grid(row=3, column=0, sticky="w", pady=6)
        no_block = t("Sin bloque")
        self.var_block = tk.StringVar(value="1")
        self.cmb_block = ttk.Combobox(
            f, textvariable=self.var_block, state="readonly", width=14,
            values=[no_block, *[str(i) for i in range(1, design.BLOCKS + 1)]])
        self.cmb_block.grid(row=3, column=1, sticky="w", pady=6)
        ttk.Label(f, text=t("Opcional: deja «{sin_bloque}» si el examen no usa bloques.",
                            sin_bloque=no_block)).grid(
            row=3, column=2, sticky="w", padx=10)

        ttk.Label(f, text=t("Cantidad de ítems:")).grid(row=4, column=0, sticky="w", pady=6)
        self.var_items = tk.StringVar(value=str(generator.DEFAULT_ITEMS))
        self.spn_items = ttk.Spinbox(f, from_=1, to=generator.MAX_ITEMS, width=8,
                                     textvariable=self.var_items)
        self.spn_items.grid(row=4, column=1, sticky="w", pady=6)
        ttk.Label(f, text=t("Entre 1 y {max} preguntas.", max=generator.MAX_ITEMS)).grid(
            row=4, column=2, sticky="w", padx=10)

        ttk.Label(f, text=t("Opciones de respuesta:")).grid(row=5, column=0, sticky="w", pady=6)
        self.var_options = tk.StringVar(value="4")
        self.cmb_options = ttk.Combobox(
            f, textvariable=self.var_options, state="readonly", width=8,
            values=[str(i) for i in range(generator.MIN_OPTIONS, generator.MAX_OPTIONS + 1)])
        self.cmb_options.grid(row=5, column=1, sticky="w", pady=6)
        ttk.Label(f, text=t("A-B, A-C, A-D o A-E; se añade X para anular.")).grid(
            row=5, column=2, sticky="w", padx=10)

        ttk.Label(f, text=t("Asignatura (opcional):")).grid(row=6, column=0, sticky="w", pady=6)
        self.var_subject = tk.StringVar(value="")
        ttk.Entry(f, textvariable=self.var_subject, width=52).grid(
            row=6, column=1, sticky="w", pady=6)
        ttk.Label(f, text=t("Se imprime en mayúsculas debajo del modelo.")).grid(
            row=6, column=2, sticky="w", padx=10)

        ttk.Label(f, text=t("Fecha o convocatoria (opcional):")).grid(
            row=7, column=0, sticky="w", pady=6)
        self.var_session = tk.StringVar(value="")
        ttk.Entry(f, textvariable=self.var_session, width=52).grid(
            row=7, column=1, sticky="w", pady=6)
        ttk.Label(f, text=t("Aparece debajo de la asignatura.")).grid(
            row=7, column=2, sticky="w", padx=10)

        ttk.Label(f, text=t("Instrucciones de respuesta:")).grid(
            row=8, column=0, sticky="nw", pady=(14, 4))
        text_frame = ttk.Frame(f)
        text_frame.grid(row=8, column=1, columnspan=2, sticky="ew", pady=(10, 4))
        self.txt_instructions = tk.Text(text_frame, height=6, width=76, wrap="word",
                                         font=(FONT, 10), relief="solid", borderwidth=1)
        self.txt_instructions.pack(fill="x")
        self.txt_instructions.insert("1.0", "\n".join(generator.default_instructions()))
        ttk.Label(text_frame, text=t("Una instrucción por línea. En la impresión ocupan como "
                                    "máximo 4 líneas; si te pasas, el programa lo avisa.")).pack(
            anchor="w", pady=(4, 0))

        ttk.Button(f, text=t("Restaurar instrucciones por defecto"),
                   command=self._restore_instructions).grid(
            row=9, column=1, sticky="w", pady=(0, 12))

        ttk.Label(f, text=t("Logo de la universidad:")).grid(row=10, column=0, sticky="w", pady=6)
        self.var_logo = tk.StringVar(value="")
        logo_frame = ttk.Frame(f)
        logo_frame.grid(row=10, column=1, columnspan=2, sticky="ew", pady=6)
        self.ent_logo = ttk.Entry(logo_frame, textvariable=self.var_logo, width=46)
        self.ent_logo.pack(side="left", fill="x", expand=True)
        ttk.Button(logo_frame, text=t("Elegir logo…"), command=self._choose_logo).pack(
            side="left", padx=(8, 0))
        ttk.Button(logo_frame, text=t("Usar logo de la EHU"), command=self._use_ehu_logo).pack(
            side="left", padx=(8, 0))
        ttk.Label(f, text=t("Por defecto se usa el logo de la EHU. Admite PNG, JPG o JPEG.")).grid(
            row=11, column=1, columnspan=2, sticky="w", pady=(0, 10))

        ttk.Label(f, text=t("Guardar plantilla PDF en:")).grid(row=12, column=0, sticky="w", pady=6)
        self.var_template_output = tk.StringVar(
            value=str(_desktop() / "plantilla_A1.pdf"))
        ttk.Entry(f, textvariable=self.var_template_output, width=58).grid(
            row=12, column=1, columnspan=2, sticky="ew", pady=6)
        row_frame = ttk.Frame(f)
        row_frame.grid(row=13, column=1, columnspan=2, sticky="w", pady=(2, 14))
        ttk.Button(row_frame, text=t("Examinar…"), command=self._choose_template_output).pack(side="left")
        self.btn_generate = ttk.Button(row_frame, text=t("Generar plantilla PDF"), style="Accent.TButton",
                                      command=self._generate_template)
        self.btn_generate.pack(side="left", padx=8)
        self.btn_open_template = ttk.Button(row_frame, text=t("Abrir PDF generado"), state="disabled",
                                              command=self._open_template)
        self.btn_open_template.pack(side="left", padx=8)
        self.var_custom_dialog = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            f, text=t("Usar el selector propio de la aplicación en vez del diálogo de Windows "
                      "(alternativa si el de Windows da error)"),
            variable=self.var_custom_dialog).grid(
            row=14, column=0, columnspan=3, sticky="w", pady=(0, 6))
        self.last_template = None
        self.last_template_layout = None
        self.lbl_template = ttk.Label(f, text="", foreground="#1F4E79", wraplength=760)
        self.lbl_template.grid(row=15, column=0, columnspan=3, sticky="w", pady=8)
        f.columnconfigure(2, weight=1)

    def _restore_instructions(self):
        self.txt_instructions.delete("1.0", "end")
        self.txt_instructions.insert("1.0", "\n".join(generator.default_instructions()))

    def _choose_logo(self):
        actual_txt = self.var_logo.get().strip()
        current = Path(actual_txt) if actual_txt else (_desktop() / "logo.png")
        paths = dialogs.open_files(
            self.root, t("Elegir logo de la universidad"),
            initial=_initial_folder(current, _desktop()),
            extensions=(".png", ".jpg", ".jpeg"), multiple=False,
            native=not self.var_custom_dialog.get())
        if not paths:
            return
        if isinstance(paths, (list, tuple)):
            if not paths:
                return
            path = Path(paths[0])
        else:
            path = Path(paths)
        try:
            generator.validate_logo(path)
        except Exception as exc:
            messagebox.showerror(t("Logo no válido"), str(exc), parent=self.root)
            return
        self.var_logo.set(str(path))

    def _use_ehu_logo(self):
        self.var_logo.set("")

    def _choose_template_output(self):
        current = Path(self.var_template_output.get() or "plantilla.pdf")
        path = dialogs.save_file(
            self.root, t("Guardar plantilla como"),
            initial=_initial_folder(current, _desktop()),
            initial_name=current.name or "plantilla.pdf", extensions=(".pdf",),
            native=not self.var_custom_dialog.get())
        if path:
            self.var_template_output.set(path)

    def _template_details(self, layout):
        details = t("Modelo {modelo}", modelo=layout["modelo"])
        if layout["bloque"] is not None:
            details += " · " + t("Bloque {bloque}", bloque=layout["bloque"])
        details += " · " + t("{n} ítems", n=layout["items"])
        details += " · " + t("{n} opciones ({primera}-{ultima})",
                              n=len(layout["opciones"]), primera=layout["opciones"][0],
                              ultima=layout["opciones"][-1])
        return details

    def _generate_template(self):
        try:
            model = self.var_model.get().strip().upper()
            block_text = self.var_block.get()
            block = None if block_text == t("Sin bloque") else int(block_text)
            try:
                items = int(self.var_items.get())
            except ValueError:
                raise ValueError(t("La cantidad de ítems debe ser un número entero.")) from None
            options = int(self.var_options.get())
            subject = self.var_subject.get().strip() or None
            session = self.var_session.get().strip() or None
            text = self.txt_instructions.get("1.0", "end").strip()
            output_text = self.var_template_output.get().strip()
            if not output_text:
                raise ValueError(t("Elige dónde guardar la plantilla PDF."))
            if output_text.rstrip().endswith(("/", "\\")):
                raise ValueError(t("La ruta de salida no puede ser una carpeta."))
            output = Path(output_text)
            if str(output) == ".":
                raise ValueError(t("Elige dónde guardar la plantilla PDF."))
            if output.exists() and output.is_dir():
                raise ValueError(t("La ruta de salida no puede ser una carpeta."))
            if output.suffix.lower() != ".pdf":
                output = output.with_suffix(".pdf")
            logo = self.var_logo.get().strip() or None
            layout = generator.generate_template(output, model, block, text, items,
                                                 options=options, subject=subject,
                                                 session=session, logo=logo)
        except Exception as exc:
            messagebox.showerror(t("No se pudo generar la plantilla"), str(exc), parent=self.root)
            return
        self.last_template = output
        self.last_template_layout = layout
        self.var_template_output.set(str(output))
        self.btn_open_template.config(state="normal")
        details = self._template_details(layout)
        self.lbl_template.config(text=t("Plantilla creada: {salida}  ({detalles})",
                                         salida=output, detalles=details))
        messagebox.showinfo(t("Plantilla generada"),
                            t("Se ha creado la hoja de respuestas:\n{salida}\n\n"
                              "Imprímela y utiliza esa misma versión en la corrección.",
                              salida=output),
                            parent=self.root)

    def _open_template(self):
        if self.last_template and self.last_template.exists():
            _open_path(self.last_template)
        elif self.last_template:
            messagebox.showerror(t("No se puede abrir"),
                                 t("El PDF generado ya no existe: {ruta}",
                                   ruta=self.last_template), parent=self.root)

    # ============================================================== 2. Grading
    def _build_grading(self):
        f = self.frame_grading
        self.template_paths = []
        self.template_info = []
        self.key_entries = {}
        self.scoring_vars = {}
        self.var_weighting = tk.StringVar(value="igual")
        self.weight_vars = {}
        self.weight_entries = {}
        self.results_data = None
        self.results_folder = None
        self.last_results_folder = None
        self.review_server = None
        self._saved_seen = 0

        ttk.Label(f, text=t("Corrige un lote de fotos o PDF escaneados y calcula las notas."),
                  font=(FONT, 11, "bold"), foreground=NAVY).grid(
            row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Label(f, text=t("Añade las plantillas PDF de tus exámenes (la plantilla original que "
                            "aporta la aplicación, sin rellenar ni modificar), elige la carpeta de "
                            "escaneos (donde están los archivos PDF, PNG, JPG, JPEG, TIFF o BMP de "
                            "los exámenes; solo esos archivos) y la de resultados (donde se "
                            "guardarán los resultados del análisis), y pulsa «Corregir exámenes». "
                            "Para calcular las notas, indica las respuestas correctas de cada "
                            "examen (puedes escribirlas, cargarlas desde Excel/CSV o leerlas de una "
                            "hoja rellenada). Si aún no las tienes, puedes corregir ahora y "
                            "añadirlas más tarde con «Recalcular notas» sin volver a escanear."),
                  wraplength=760, justify="left").grid(
            row=1, column=0, columnspan=5, sticky="w", pady=(0, 12))

        ttk.Label(f, text=t("Plantillas de examen:")).grid(row=2, column=0, sticky="nw", pady=6)
        list_frame = ttk.Frame(f)
        list_frame.grid(row=2, column=1, columnspan=3, sticky="ew", pady=6)
        self.lst_templates = tk.Listbox(list_frame, height=4, font=(FONT, 10),
                                         selectmode="extended", relief="solid", borderwidth=1)
        self.lst_templates.pack(side="left", fill="x", expand=True)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.lst_templates.yview)
        scrollbar.pack(side="right", fill="y")
        self.lst_templates.config(yscrollcommand=scrollbar.set)
        template_buttons = ttk.Frame(f)
        template_buttons.grid(row=3, column=1, columnspan=3, sticky="w", pady=(0, 10))
        ttk.Button(template_buttons, text=t("Añadir plantilla(s) PDF…"),
                   command=self._add_templates).pack(side="left")
        ttk.Button(template_buttons, text=t("Quitar seleccionada"),
                   command=self._remove_template).pack(side="left", padx=8)

        self.keys_frame = ttk.LabelFrame(f, text=t("Respuestas correctas (opcional) y puntuación"),
                                           padding=10)
        self.keys_frame.grid(row=4, column=0, columnspan=5, sticky="ew", pady=(0, 10))

        ttk.Label(f, text=t("Carpeta de escaneos:")).grid(row=5, column=0, sticky="w", pady=6)
        self.var_scans = tk.StringVar(value="")
        ttk.Entry(f, textvariable=self.var_scans, width=58).grid(
            row=5, column=1, columnspan=3, sticky="ew", pady=6)
        ttk.Button(f, text=t("Elegir carpeta…"), command=self._choose_scans).grid(
            row=5, column=4, padx=(8, 0))

        ttk.Label(f, text=t("Carpeta de resultados:")).grid(row=6, column=0, sticky="w", pady=6)
        self.var_results_output = tk.StringVar(
            value=str(_documents() / "CorrecTest_resultados"))
        self.ent_results_output = ttk.Entry(f, textvariable=self.var_results_output, width=58)
        self.ent_results_output.grid(row=6, column=1, columnspan=3, sticky="ew", pady=6)
        self.ent_results_output.bind("<FocusOut>", lambda _e: self._check_results_folder())
        self.ent_results_output.bind("<Return>", lambda _e: self._check_results_folder())
        ttk.Button(f, text=t("Elegir carpeta…"), command=self._choose_results_output).grid(
            row=6, column=4, padx=(8, 0))

        self.var_open = tk.BooleanVar(value=False)
        ttk.Checkbutton(f, text=t("Abrir la carpeta de resultados al terminar"),
                        variable=self.var_open).grid(row=7, column=1, columnspan=3,
                                                      sticky="w", pady=(2, 10))

        row_frame = ttk.Frame(f)
        row_frame.grid(row=8, column=0, columnspan=5, sticky="w", pady=(0, 8))
        self.btn_grade = ttk.Button(row_frame, text=t("Corregir exámenes"), style="Accent.TButton",
                                    command=self._grade)
        self.btn_grade.pack(side="left")
        self.prog_grading = ttk.Progressbar(row_frame, mode="indeterminate", length=160)
        self.prog_grading.pack(side="left", padx=12)
        self.btn_recalculate = ttk.Button(row_frame, text=t("Recalcular notas"), state="disabled",
                                          command=self._recalculate)
        self.btn_recalculate.pack(side="left", padx=6)
        self.btn_review = ttk.Button(row_frame, text=t("Revisar incidencias…"), state="disabled",
                                     command=self._open_review)
        self.btn_review.pack(side="left", padx=6)
        self.btn_open_results = ttk.Button(row_frame, text=t("Abrir carpeta de resultados"),
                                           state="disabled", command=self._open_results)
        self.btn_open_results.pack(side="left", padx=6)

        self.lbl_grading_status = ttk.Label(f, text="", foreground="#1F4E79", wraplength=760)
        self.lbl_grading_status.grid(row=9, column=0, columnspan=5, sticky="w", pady=(4, 6))

        self.output_tabs = ttk.Notebook(f)
        self.output_tabs.grid(row=10, column=0, columnspan=5, sticky="nsew")
        self.log_tab = ttk.Frame(self.output_tabs, padding=(1, 4, 1, 1))
        self.grades_tab = ttk.Frame(self.output_tabs, padding=(1, 4, 1, 1))
        self.output_tabs.add(self.log_tab, text=f"  {t('Registro')}  ")
        self.output_tabs.add(self.grades_tab, text=f"  {t('Notas por alumno')}  ")
        self.txt_log = tk.Text(self.log_tab, height=8, wrap="word", font=(FONT, 10),
                               relief="solid", borderwidth=1, state="disabled", background="#FFFFFF")
        self.txt_log.pack(fill="both", expand=True)
        self.grades_table = ttk.Treeview(self.grades_tab, show="headings", height=8)
        self.grades_table.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(self.grades_tab, orient="vertical", command=self.grades_table.yview)
        scroll.pack(side="right", fill="y")
        self.grades_table.config(yscrollcommand=scroll.set)
        f.rowconfigure(10, weight=1)
        f.columnconfigure(1, weight=1)
        self._render_grading_keys()

    def _template_info_label(self, p, code, n_items, options):
        return t("{nombre}  —  {codigo} ({items} ítems, {n} opciones)",
                 nombre=Path(p).name, codigo=code or t("sin preparar"),
                 items=n_items, n=len(options))

    def _add_templates(self):
        initial = Path(self.template_paths[-1]).parent if self.template_paths else _documents()
        paths = dialogs.open_files(
            self.root, t("Elegir plantilla(s) de examen"), initial=initial,
            extensions=(".pdf",), multiple=True,
            native=not self.var_custom_dialog.get())
        if not paths:
            return
        if isinstance(paths, str):
            paths = [paths]
        changed = False
        for path in paths:
            p = Path(path)
            if p in self.template_paths:
                continue
            try:
                loaded = template.load(p)
            except Exception as exc:
                messagebox.showerror(t("Plantilla no válida"), f"{p.name}: {exc}", parent=self.root)
                continue
            if loaded.code is None:
                messagebox.showwarning(
                    t("Plantilla no válida"),
                    t("La plantilla no está preparada. Usa una hoja preparada o genera una nueva."),
                    parent=self.root)
                continue
            if any(info[1] == loaded.code for info in self.template_info):
                messagebox.showwarning(t("Plantilla repetida"),
                                       t("Ya hay una plantilla para el examen {codigo}.",
                                         codigo=loaded.code),
                                       parent=self.root)
                continue
            options = (loaded.layout or {}).get("opciones") or "ABCD"
            self.template_paths.append(p)
            self.template_info.append((p, loaded.code, len(loaded.questions), options))
            label = self._template_info_label(p, loaded.code, len(loaded.questions), options)
            self.lst_templates.insert("end", label)
            changed = True
        if changed:
            self._render_grading_keys()

    def _remove_template(self):
        selection = list(self.lst_templates.curselection())
        for idx in reversed(selection):
            self.lst_templates.delete(idx)
            del self.template_paths[idx]
            del self.template_info[idx]
        if selection:
            self._render_grading_keys()

    def _choose_scans(self):
        folder = dialogs.choose_folder(
            self.root, t("Carpeta con los escaneos o fotos"),
            initial=_initial_folder(self.var_scans.get(), _documents()),
            native=not self.var_custom_dialog.get())
        if folder:
            self.var_scans.set(folder)

    def _choose_results_output(self):
        folder = dialogs.choose_folder(
            self.root, t("Carpeta donde guardar los resultados"),
            initial=_initial_folder(self.var_results_output.get(), _documents()),
            native=not self.var_custom_dialog.get())
        if folder:
            self.var_results_output.set(folder)
            self._check_results_folder()

    def _set_log(self, text):
        self.txt_log.config(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.insert("1.0", text)
        self.txt_log.config(state="disabled")

    def _grade(self):
        if not self.template_paths:
            messagebox.showwarning(t("Falta la plantilla"),
                                   t("Añade al menos una plantilla PDF de examen."), parent=self.root)
            return
        scans_text = self.var_scans.get().strip()
        if not scans_text:
            messagebox.showwarning(t("Faltan los escaneos"),
                                   t("Elige la carpeta que contiene las fotos o PDF."), parent=self.root)
            return
        entry = Path(scans_text)
        if not entry.exists():
            messagebox.showerror(t("Carpeta no encontrada"), t("No existe:\n{ruta}", ruta=entry),
                                 parent=self.root)
            return
        output_text = self.var_results_output.get().strip()
        if not output_text:
            messagebox.showwarning(t("Falta la carpeta de salida"),
                                   t("Elige dónde guardar los resultados."), parent=self.root)
            return
        output = Path(output_text)
        if entry.is_dir():
            try:
                output.resolve().relative_to(entry.resolve())
                messagebox.showerror(
                    t("Carpeta de salida no válida"),
                    t("La carpeta de resultados debe estar fuera de la carpeta de escaneos."),
                    parent=self.root)
                return
            except ValueError:
                pass

        # Re-grading into the same folder keeps answer keys already saved there.
        previous = self._previous_data(output)
        if previous:
            for code, info in previous.get("examenes", {}).items():
                key_entry = self.key_entries.get(code)
                no_key = getattr(self, "no_key_vars", {}).get(code)
                if key_entry and not key_entry[0].get().strip() and not (no_key and no_key.get()):
                    key_entry[0].set(info.get("clave_texto") or "")

        try:
            keys, scoring = self._read_keys_and_scoring()
        except ValueError as exc:
            messagebox.showerror(t("Revisa las respuestas correctas o la puntuación"), str(exc),
                                 parent=self.root)
            return

        try:
            output.mkdir(parents=True, exist_ok=True)
            internals.migrate_legacy(output)
            interna = internals.prepare(output)
            cfg = interna / internals.CONFIG
            internals.atomic_write_text(cfg, _config_toml(self.template_paths, self.template_info,
                                                         keys, scoring))
        except Exception as exc:
            messagebox.showerror(t("No se pudo preparar la corrección"), str(exc), parent=self.root)
            return

        self.btn_open_results.config(state="disabled")
        self.btn_recalculate.config(state="disabled")
        self.btn_review.config(state="disabled")
        if self.review_server is not None:
            self.review_server.close()
            self.review_server = None
        self.lbl_grading_status.config(text=t("Leyendo escaneos y generando resultados…"))
        self._set_log("")

        def task():
            return correction.grade(cfg, entry, output)

        self._launch_task(task, lambda summary: self._grading_finished(output, summary),
                          button=self.btn_grade, progress=self.prog_grading,
                          widgets=[self.btn_recalculate, self.btn_review])

    def _previous_data(self, folder):
        try:
            if internals.has_data(folder):
                return correction.load_data(folder)
        except Exception:
            pass
        return None

    def _grading_finished(self, output, summary):
        self.last_results_folder = output
        errors = summary.get("hojas_con_error", [])
        no_key = summary.get("sin_clave", 0)
        incidences = summary.get("incidencias", [])
        invalid = sum(1 for incidence in incidences
                      if incidence.get("codigo") == "correccion_manual_invalida")
        changed = sum(1 for incidence in incidences
                      if incidence.get("codigo") == "documento_cambiado")
        lines = [
            t("Hojas leídas: {n}", n=summary["hojas_leidas"]),
            t("Corregidas con respuestas correctas: {n}", n=summary["corregidas"]),
            t("Sin respuestas correctas (pendientes de completar): {n}", n=no_key),
            t("Respuestas por revisar: {n}", n=summary["respuestas_por_revisar"]),
            t("DNI por completar: {n}", n=summary["dni_por_completar"]),
            t("DNI repetidos: {repetidos}",
              repetidos=", ".join(summary["dni_repetidos"]) or t("ninguno")),
            t("Valores manuales no válidos: {n}", n=invalid),
            t("Hojas cambiadas tras la preparación: {n}", n=changed),
            t("Hojas con error: {n}", n=len(errors)),
        ]
        for e in errors:
            lines.append(f"  · {e.get('hoja', '')}: {e.get('error', '')}")
        if summary["respuestas_por_revisar"] or summary["dni_por_completar"] or \
                summary.get("dni_repetidos") or invalid or changed:
            lines.append("")
            lines.append(t("Para resolver dudas o DNI pulsa «Revisar incidencias…»: se abre "
                            "revision.html en el navegador y lo que rellenes se guarda directamente "
                            "en los archivos internos de resultados. Después vuelve a pulsar "
                            "«Corregir exámenes»."))
        if no_key:
            lines.append("")
            lines.append(t("Las hojas sin respuestas correctas solo esperan que las indiques: "
                            "escríbelas arriba, en «Respuestas correctas», y pulsa «Recalcular "
                            "notas» sin necesidad de volver a leer los escaneos."))
        lines.append("")
        lines.append(t("Resultado guardado en: {salida}", salida=output))
        lines.append(t("Excel maestro: {excel} · Informes por bloque: "
                        "carpeta «examenes» (subcarpetas bloque_1, bloque_2…).",
                        excel=reports.MASTER_WORKBOOK_NAME))
        self._set_log("\n".join(lines))
        if no_key:
            text = t("Corrección terminada. Faltan las respuestas correctas de "
                      "{n} hoja(s): escríbelas arriba y pulsa «Recalcular notas».", n=no_key)
        else:
            text = t("Corrección terminada. Notas calculadas y Excel actualizados en {salida}.",
                      salida=output)
        self.lbl_grading_status.config(text=text)
        data = self._previous_data(output)
        self.results_folder = output
        self.results_data = data
        if data:
            self._fill_grades_table(data)
        self.btn_open_results.config(state="normal")
        self.btn_recalculate.config(state="normal")
        reviewable = self._review_available(data, output)
        self.btn_review.config(state="normal" if reviewable else "disabled")
        if reviewable and not no_key:
            self.lbl_grading_status.config(
                text=t("Hay incidencias por revisar: pulsa «Revisar incidencias…», resuélvelas en el "
                       "navegador y vuelve a pulsar «Corregir exámenes»."))
        if data and summary["corregidas"]:
            self.output_tabs.select(self.grades_tab)
        if self.var_open.get():
            _open_path(output)

    def _open_results(self):
        folder = self.last_results_folder or self.results_folder
        if folder:
            _open_path(folder)

    def _open_review(self):
        txt = self.var_results_output.get().strip()
        folder = self.results_folder or (Path(txt) if txt else None)
        if not folder or not (Path(folder) / "revision.html").is_file():
            messagebox.showinfo(
                t("Sin incidencias"),
                t("No hay ninguna revisión pendiente: primero pulsa «Corregir exámenes». Si no hay "
                  "dudas ni DNI por completar, no hace falta revisar nada."), parent=self.root)
            return
        if self.review_server is not None and self.review_server.folder != Path(folder):
            self.review_server.close()
            self.review_server = None
        try:
            if self.review_server is None:
                internals.migrate_legacy(Path(folder))
                self.review_server = review.ReviewServer(
                    folder, corrections_folder=internals.folder(folder)).start()
            url = self.review_server.url
        except Exception as exc:
            messagebox.showerror(t("No se puede abrir la revisión"),
                                 t("No se pudo iniciar el servidor local: {error}", error=exc),
                                 parent=self.root)
            return
        self._saved_seen = self.review_server.saved
        try:
            opened = webbrowser.open(url)
        except Exception as exc:
            opened = False
            error = str(exc)
        else:
            error = ""
        if not opened:
            messagebox.showwarning(
                t("No se puede abrir el navegador"),
                (error + "\n\n" if error else "") +
                t("Abre esta dirección en el navegador: {url}", url=url), parent=self.root)
            return
        self.lbl_grading_status.config(
            text=t("Revisión abierta en el navegador. Al pulsar «Guardar en la carpeta de "
                   "resultados» se escribirá correcciones.csv en los archivos internos; después "
                   "pulsa «Corregir exámenes»."))
        self._watch_review()

    def _watch_review(self):
        srv = self.review_server
        if srv is None:
            return
        try:
            if not self.root.winfo_exists():
                return
        except tk.TclError:
            return
        if srv.saved != self._saved_seen:
            self._saved_seen = srv.saved
            self.lbl_grading_status.config(
                text=t("correcciones.csv guardado en los archivos internos de resultados. "
                       "Pulsa «Corregir exámenes» para aplicar las correcciones."))
        self.root.after(400, self._watch_review)

    def close(self):
        if self.review_server is not None:
            self.review_server.close()
            self.review_server = None

    def _review_available(self, data, folder):
        if not data or not folder or not (Path(folder) / "revision.html").is_file():
            return False
        if data.get("pendientes") or data.get("dni_repetidos"):
            return True
        return any(incidence.get("bloqueante")
                   for sheet in data.get("hojas", [])
                   for incidence in sheet.get("incidencias", []))

    def _sync_no_key(self, code):
        widget = getattr(self, "key_widgets", {}).get(code)
        if widget is not None:
            no_key = getattr(self, "no_key_vars", {}).get(code)
            try:
                widget.config(state="disabled" if no_key is not None and no_key.get() else "normal")
            except tk.TclError:
                pass

    def _toggle_no_key(self, code):
        self._sync_no_key(code)

    def _check_results_folder(self):
        txt = self.var_results_output.get().strip()
        if not txt:
            return
        folder = Path(txt)
        data = self._previous_data(folder)
        if not data:
            if self.results_folder == folder:
                self.results_folder = None
                self.results_data = None
                self.grades_table.delete(*self.grades_table.get_children())
                self.btn_recalculate.config(state="disabled")
                self.btn_review.config(state="disabled")
                self.btn_open_results.config(state="disabled")
            return
        self.results_folder = folder
        self.results_data = data
        if not self.template_info:
            self._render_grading_keys(use_config=data.get("config"))
        else:
            for code, info in data.get("examenes", {}).items():
                key_entry = self.key_entries.get(code)
                no_key = getattr(self, "no_key_vars", {}).get(code)
                if key_entry and not key_entry[0].get().strip() and not (no_key and no_key.get()):
                    key_entry[0].set(info.get("clave_texto") or "")
            if self._is_default_scoring():
                self._set_scoring(data.get("config") or {})
            if self._is_default_weighting():
                self._set_weighting(data.get("config") or {})
        self._fill_grades_table(data)
        self.btn_recalculate.config(state="normal")
        self.btn_open_results.config(state="normal")
        hay_revision = self._review_available(data, folder)
        self.btn_review.config(state="normal" if hay_revision else "disabled")
        self.lbl_grading_status.config(
            text=t("Resultados anteriores cargados de {carpeta}. Puedes cambiar las respuestas "
                   "correctas o la puntuación y pulsar «Recalcular notas» sin volver a leer los "
                   "escaneos.",
                   carpeta=folder))
        self.output_tabs.select(self.grades_tab)

    def _set_scoring(self, cfg):
        for field, var in self.scoring_vars.items():
            var.set(str(cfg.get(field, DEFAULT_SCORING[field])))

    def _set_weighting(self, cfg):
        mode = str(cfg.get("ponderacion") or "igual").strip().lower()
        self.var_weighting.set(mode if mode in ("igual", "preguntas", "manual") else "igual")
        weights = cfg.get("pesos") or {}
        for code, var in self.weight_vars.items():
            var.set(str(weights.get(code, 1.0)))
        self._update_weights()

    def _is_default_weighting(self):
        if self.var_weighting.get() != "igual":
            return False
        for var in self.weight_vars.values():
            try:
                if abs(float(var.get().strip().replace(",", ".")) - 1.0) > 1e-9:
                    return False
            except ValueError:
                return False
        return bool(self.weight_vars)

    def _update_weights(self):
        mode = self.var_weighting.get()
        status = "normal" if mode == "manual" else "disabled"
        for entry in self.weight_entries.values():
            entry.config(state=status)

    def _show_key_format(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(t("Formato de las respuestas correctas (Excel/CSV)"))
        dlg.transient(self.root)
        dlg.configure(bg="#F3F5F9")
        header_frame = tk.Frame(dlg, bg=NAVY)
        header_frame.pack(fill="x")
        tk.Label(header_frame, text=t("Formato de las respuestas correctas"), bg=NAVY, fg="white",
                 font=(FONT, 16, "bold")).pack(anchor="w", padx=20, pady=(12, 0))
        tk.Label(header_frame, text=t("Archivo Excel (.xlsx/.xlsm), CSV o texto (.txt); o hoja de "
                             "respuestas rellenada en PDF, PNG o JPEG"),
                 bg=NAVY, fg="#D9E2F3", font=(FONT, 10)).pack(anchor="w", padx=20, pady=(0, 12))
        body = ttk.Frame(dlg, padding=14)
        body.pack(fill="both", expand=True)
        frame = ttk.Frame(body)
        frame.pack(fill="both", expand=True, pady=(0, 10))
        text = tk.Text(frame, height=27, width=82, wrap="word", font=(FONT, 10),
                        relief="solid", borderwidth=1)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.config(yscrollcommand=scrollbar.set)
        text.tag_configure("title", font=(FONT, 10, "bold"), foreground=NAVY)
        text.tag_configure("example", font=("Consolas", 10))
        text.tag_configure("normal", font=(FONT, 10))
        lines = keys.formats_help().strip().splitlines()
        for i, line in enumerate(lines):
            is_title = (line.startswith(("REGLAS", "RULES", "ARAU", "6)")) or
                        (line[:1].isdigit() and ")" in line[:4]))
            label = "title" if is_title else ("example" if line.startswith("   ") else "normal")
            text.insert("end", line + ("\n" if i < len(lines) - 1 else ""), label)
        text.config(state="disabled")
        text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        ttk.Button(body, text=t("Cerrar"), style="Accent.TButton",
                   command=dlg.destroy).pack(anchor="e")
        dlg.bind("<Escape>", lambda _e: dlg.destroy())
        dlg.update_idletasks()
        try:
            x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - dlg.winfo_width()) // 2)
            y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - dlg.winfo_height()) // 2)
            dlg.geometry(f"+{max(0, x)}+{max(0, y)}")
        except tk.TclError:
            pass
        dlg.grab_set()
        dlg.focus_set()
        self.root.wait_window(dlg)

    def _load_keys_file(self):
        if not self.key_entries:
            messagebox.showwarning(
                t("Falta la plantilla"),
                t("Añade primero las plantillas PDF: el programa necesita saber qué exámenes hay "
                  "y cuántas preguntas tiene cada uno para cargar sus respuestas correctas."),
                parent=self.root)
            return
        initial = Path(self.template_paths[-1]).parent if self.template_paths else _documents()
        paths = dialogs.open_files(
            self.root, t("Elegir archivo de respuestas correctas (Excel o CSV)"), initial=initial,
            extensions=(".xlsx", ".xlsm", ".csv", ".txt"), multiple=False,
            native=not self.var_custom_dialog.get())
        if not paths:
            return
        if isinstance(paths, (list, tuple)):
            if not paths:
                return
            path = Path(paths[0])
        else:
            path = Path(paths)
        exams = {code: (n_items, options)
                    for code, (_var, n_items, options) in self.key_entries.items()}
        try:
            loaded_keys = keys.load_keys(path, exams)
        except Exception as exc:
            messagebox.showerror(t("No se pudieron cargar las respuestas correctas"),
                                 f"{path.name}: {exc}", parent=self.root)
            return
        for code, key in loaded_keys.items():
            self.key_entries[code][0].set(key)
            no_key = self.no_key_vars.get(code)
            if no_key is not None:
                no_key.set(False)
            self._sync_no_key(code)
        resumen = ", ".join(
            t("{codigo}: {n} respuestas", codigo=code or t("sin preparar"), n=len(key))
            for code, key in loaded_keys.items())
        messagebox.showinfo(
            t("Respuestas correctas cargadas"),
            t("Se han cargado {n} examen(es) con respuestas correctas desde {nombre} ({resumen})."
              "\n\nRevisa los campos y pulsa «Corregir exámenes» o «Recalcular notas».",
              n=len(loaded_keys), nombre=path.name, resumen=resumen), parent=self.root)

    def _read_answers_from_sheet(self):
        templates = {code: p for p, code, _n, _o in self.template_info if code}
        if not templates:
            messagebox.showwarning(
                t("Falta la plantilla"),
                t("Añade primero al menos una plantilla PDF preparada para leer las respuestas "
                  "correctas de una hoja."), parent=self.root)
            return
        initial = Path(self.template_paths[-1]).parent if self.template_paths else _documents()
        paths = dialogs.open_files(
            self.root, t("Elegir hoja de respuestas correctas"), initial=initial,
            extensions=(".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"), multiple=False,
            native=not self.var_custom_dialog.get())
        if not paths:
            return
        if isinstance(paths, (list, tuple)):
            if not paths:
                return
            path = Path(paths[0])
        else:
            path = Path(paths)
        try:
            loaded_keys = keys.read_key_from_sheet(path, templates)
        except Exception as exc:
            messagebox.showerror(t("No se pudieron cargar las respuestas correctas"),
                                 f"{path.name}: {exc}", parent=self.root)
            return
        for code, key in loaded_keys.items():
            if code in self.key_entries:
                self.key_entries[code][0].set(key)
                no_key = self.no_key_vars.get(code)
                if no_key is not None:
                    no_key.set(False)
                self._sync_no_key(code)
        resumen = ", ".join(
            t("{codigo}: {n} respuestas", codigo=code or t("sin preparar"), n=len(key))
            for code, key in loaded_keys.items())
        messagebox.showinfo(
            t("Respuestas correctas cargadas"),
            t("Se han cargado las respuestas correctas de {nombre} ({resumen}).\n\n"
              "Revisa el campo y pulsa «Corregir exámenes» o «Recalcular notas».",
              nombre=path.name, resumen=resumen), parent=self.root)

    def _is_default_scoring(self):
        for field, var in self.scoring_vars.items():
            try:
                value = float(var.get().strip().replace(",", "."))
            except ValueError:
                return False
            if abs(value - DEFAULT_SCORING[field]) > 1e-9:
                return False
        return bool(self.scoring_vars)

    def _exams_for_keys(self):
        """Return (code, label, items, options, features) for templates or results."""
        exams = []
        if self.template_info:
            for _p, code, n_items, options in self.template_info:
                parts = []
                if code:
                    label = code
                    parts.append(t("Modelo {modelo}", modelo=code[0]))
                    if code[1:].isdigit():
                        parts.append(t("Bloque {bloque}", bloque=code[1:]))
                else:
                    label = t("Sin preparar")
                    parts.append(t("Hoja sin preparar"))
                parts.append(t("{n} ítems", n=n_items))
                if options:
                    parts.append(t("{n} opciones ({primera}-{ultima})", n=len(options),
                                    primera=options[0], ultima=options[-1]))
                exams.append((code or "", label, n_items, options, " · ".join(parts)))
        elif self.results_data:
            for code, info in sorted(self.results_data.get("examenes", {}).items()):
                parts = []
                if info.get("modelo"):
                    parts.append(t("Modelo {modelo}", modelo=info["modelo"]))
                if info.get("bloque") is not None:
                    parts.append(t("Bloque {bloque}", bloque=info["bloque"]))
                parts.append(t("{n} ítems", n=info.get("items", 0)))
                options = info.get("opciones") or "ABCD"
                if options:
                    parts.append(t("{n} opciones ({primera}-{ultima})", n=len(options),
                                    primera=options[0], ultima=options[-1]))
                exams.append((code, code or t("Sin preparar"), info.get("items", 0),
                                 options, " · ".join(parts)))
        return exams

    def _render_grading_keys(self, use_config=None):
        previous_keys = {code: var.get() for code, (var, _n, _o) in self.key_entries.items()}
        previous_scoring = {field: var.get() for field, var in self.scoring_vars.items()}
        previous_weights = {code: var.get() for code, var in self.weight_vars.items()}
        previous_no_key = {code: bool(var.get())
                           for code, var in getattr(self, "no_key_vars", {}).items()}
        cfg = use_config or {}
        if use_config is not None:
            mode = str(cfg.get("ponderacion") or "igual").strip().lower()
            if mode in ("igual", "preguntas", "manual"):
                self.var_weighting.set(mode)
        for child in self.keys_frame.winfo_children():
            child.destroy()
        self.key_entries = {}
        self.key_widgets = {}
        self.no_key_vars = {}
        self.scoring_vars = {}
        self.weight_vars = {}
        self.weight_entries = {}
        exams = self._exams_for_keys()
        actions = ttk.Frame(self.keys_frame)
        actions.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 8))
        buttons = ttk.Frame(actions)
        buttons.pack(fill="x")
        ttk.Button(buttons, text=t("Cargar respuestas correctas desde Excel/CSV…"),
                   command=self._load_keys_file).pack(side="left")
        ttk.Button(buttons, text=t("Leer respuestas correctas de una hoja…"),
                   command=self._read_answers_from_sheet).pack(side="left", padx=(8, 0))
        link = tk.Label(actions, text=t("¿Qué formato debe tener el archivo o la hoja?"),
                        fg="#0563C1", bg="#F3F5F9", cursor="hand2",
                        font=(FONT, 9, "underline"))
        link.pack(anchor="w", pady=(4, 0))
        link.bind("<Button-1>", lambda _e: self._show_key_format())
        if exams:
            ttk.Label(self.keys_frame, text=t("Examen"), font=(FONT, 10, "bold")).grid(
                row=1, column=0, sticky="w", padx=(0, 10))
            ttk.Label(self.keys_frame, text=t("Características"), font=(FONT, 10, "bold")).grid(
                row=1, column=1, sticky="w")
            ttk.Label(self.keys_frame,
                      text=t("Respuestas correctas (opcional)"),
                      font=(FONT, 10, "bold")).grid(row=1, column=2, sticky="w", padx=10)
            row_index = 2
            for code, label, n_items, options, features in exams:
                ttk.Label(self.keys_frame, text=label, font=(FONT, 10, "bold")).grid(
                    row=row_index, column=0, sticky="w", padx=(0, 10), pady=3)
                ttk.Label(self.keys_frame, text=features).grid(
                    row=row_index, column=1, sticky="w", pady=3)
                saved_key = ""
                if self.results_data:
                    saved_key = (self.results_data.get("examenes", {})
                                 .get(code, {}).get("clave_texto") or "")
                value = previous_keys[code] if code in previous_keys else saved_key
                var = tk.StringVar(value=value)
                entry = ttk.Entry(self.keys_frame, textvariable=var, width=42,
                                  font=("Consolas", 10))
                entry.grid(row=row_index, column=2, sticky="w", padx=10, pady=3)
                self.key_entries[code] = (var, n_items, options)
                self.key_widgets[code] = entry
                no_key_var = tk.BooleanVar(value=previous_no_key.get(code, False))
                self.no_key_vars[code] = no_key_var
                ttk.Checkbutton(self.keys_frame, text=t("Sin respuestas correctas"),
                                variable=no_key_var,
                                command=lambda c=code: self._toggle_no_key(c)).grid(
                    row=row_index, column=3, sticky="w", padx=(4, 0), pady=3)
                self._sync_no_key(code)
                if code:
                    if use_config is not None:
                        weight = (cfg.get("pesos") or {}).get(code, 1.0)
                    elif code in previous_weights:
                        weight = previous_weights[code]
                    elif self.results_data:
                        weight = ((self.results_data.get("config") or {}).get("pesos") or {}).get(code, 1.0)
                    else:
                        weight = 1.0
                    self.weight_vars[code] = tk.StringVar(value=str(weight))
                row_index += 1
            ttk.Label(self.keys_frame,
                      text=t("Una letra por pregunta; «-» anula una pregunta."),
                      foreground="#555555").grid(
                row=row_index, column=0, columnspan=4, sticky="w", pady=(2, 0))
            row_index += 1
        else:
            ttk.Label(self.keys_frame,
                      text=t("Añade una o más plantillas PDF para ver aquí sus respuestas correctas. "
                             "Si prefieres leer primero las respuestas del alumnado, deja el campo "
                             "vacío."), wraplength=720).grid(
                row=1, column=0, columnspan=4, sticky="w")
            row_index = 2
        ttk.Separator(self.keys_frame, orient="horizontal").grid(
            row=row_index, column=0, columnspan=4, sticky="ew", pady=(8, 6))
        row_index += 1
        ttk.Label(self.keys_frame, text=t("Puntuación:"), font=(FONT, 10, "bold")).grid(
            row=row_index, column=0, sticky="w", pady=2)
        scoring_frame = ttk.Frame(self.keys_frame)
        scoring_frame.grid(row=row_index, column=1, columnspan=3, sticky="w", pady=2)
        fields = [("acierto", t("Acierto")), ("fallo", t("Fallo")), ("blanco", t("Blanco")),
                  ("nota_sobre", t("Nota sobre"))]
        for field, label in fields:
            ttk.Label(scoring_frame, text=label + ":").pack(side="left", padx=(0, 4))
            if use_config is not None:
                value = cfg.get(field, DEFAULT_SCORING[field])
            else:
                value = previous_scoring.get(field, DEFAULT_SCORING[field])
            var = tk.StringVar(value=str(value))
            ttk.Entry(scoring_frame, textvariable=var, width=9).pack(side="left", padx=(0, 14))
            self.scoring_vars[field] = var
        if exams:
            row_index += 1
            ttk.Label(self.keys_frame, text=t("Nota final:"), font=(FONT, 10, "bold")).grid(
                row=row_index, column=0, sticky="w", pady=2)
            weighting_frame = ttk.Frame(self.keys_frame)
            weighting_frame.grid(row=row_index, column=1, columnspan=3, sticky="w", pady=2)
            for value, text in (("igual", t("Media simple (por defecto)")),
                                 ("preguntas", t("Según nº total de preguntas")),
                                 ("manual", t("Pesos personalizados:"))):
                ttk.Radiobutton(weighting_frame, text=text, variable=self.var_weighting,
                                value=value, command=self._update_weights).pack(
                    side="left", padx=(0, 10))
            for code, weight_var in self.weight_vars.items():
                ttk.Label(weighting_frame, text=f"{code}:").pack(side="left", padx=(2, 2))
                weight_entry = ttk.Entry(weighting_frame, textvariable=weight_var, width=5)
                weight_entry.pack(side="left", padx=(0, 4))
                self.weight_entries[code] = weight_entry
            self._update_weights()

    def _read_keys_and_scoring(self):
        keys = {}
        for code, (var, n_items, options) in self.key_entries.items():
            no_key = self.no_key_vars.get(code)
            if no_key is not None and no_key.get():
                keys[code] = ""
                continue
            try:
                key = correction.normalize_answer_key(var.get(), n_items, options)
            except ValueError as exc:
                raise ValueError(t("Examen {codigo}: {error}",
                                   codigo=code or t("sin preparar"), error=exc)) from None
            keys[code] = key or ""
        scoring = {}
        names = {"acierto": t("Acierto"), "fallo": t("Fallo"), "blanco": t("Blanco"),
                   "nota_sobre": t("Nota sobre")}
        for field, var in self.scoring_vars.items():
            try:
                value = float(var.get().strip().replace(",", "."))
            except ValueError:
                raise ValueError(t("{nombre} debe ser un número.",
                                   nombre=names.get(field, field))) from None
            if not math.isfinite(value):
                raise ValueError(t("El valor de {nombre} no es válido.",
                                   nombre=names.get(field, field)))
            scoring[field] = value
        if scoring.get("nota_sobre", 10.0) <= 0:
            raise ValueError(t("La nota máxima debe ser mayor que cero."))
        if scoring.get("acierto", 1.0) <= 0:
            raise ValueError(t("El acierto debe ser mayor que cero."))
        mode = self.var_weighting.get()
        if mode not in ("igual", "preguntas", "manual"):
            mode = "igual"
        weights = {}
        for code, var in self.weight_vars.items():
            text = var.get().strip().replace(",", ".")
            if mode == "manual":
                try:
                    value = float(text)
                except ValueError:
                    raise ValueError(t("El peso de {codigo} debe ser un número.",
                                       codigo=code)) from None
                if not math.isfinite(value) or value < 0:
                    raise ValueError(t("El peso de {codigo} no puede ser negativo.", codigo=code))
                weights[code] = value
            else:
                try:
                    weights[code] = float(text)
                except ValueError:
                    weights[code] = 1.0
        if mode == "manual" and weights and sum(weights.values()) <= 0:
            raise ValueError(t("Los pesos personalizados deben sumar más de cero."))
        scoring["ponderacion"] = mode
        scoring["pesos"] = weights
        return keys, scoring

    def _recalculate(self):
        folder_text = self.var_results_output.get().strip()
        if not folder_text:
            messagebox.showwarning(t("Falta la carpeta de resultados"),
                                   t("Elige la carpeta de resultados."), parent=self.root)
            return
        folder = Path(folder_text)
        data = self._previous_data(folder)
        if not data:
            messagebox.showwarning(t("Sin resultados"),
                                   t("En esa carpeta todavía no hay resultados: elige una carpeta "
                                     "con una corrección anterior o pulsa antes «Corregir exámenes»."),
                                   parent=self.root)
            return
        if not self.key_entries:
            self.results_folder = folder
            self.results_data = data
            self._render_grading_keys(use_config=data.get("config"))
        try:
            keys, scoring = self._read_keys_and_scoring()
        except ValueError as exc:
            messagebox.showerror(t("Revisa las respuestas correctas o la puntuación"), str(exc),
                                 parent=self.root)
            return
        self.btn_review.config(state="disabled")
        self.lbl_grading_status.config(text=t("Recalculando notas y actualizando los Excel…"))

        def task():
            return correction.recalculate_and_export(folder, keys, scoring)

        self._launch_task(task, lambda summary: self._recalculate_finished(folder, summary),
                          button=self.btn_recalculate, progress=self.prog_grading,
                          widgets=[self.btn_grade, self.btn_review])

    def _recalculate_finished(self, folder, summary):
        self.results_folder = folder
        self.last_results_folder = folder
        self.results_data = correction.load_data(folder)
        self._fill_grades_table(self.results_data)
        reviewable = self._review_available(self.results_data, folder)
        self.btn_review.config(state="normal" if reviewable else "disabled")
        self.lbl_grading_status.config(
            text=t("Notas calculadas y Excel actualizados en {carpeta}. "
                   "Corregidas: {corregidas} · sin respuestas correctas: {sin_clave} "
                   "· pendientes: {respuestas} respuestas y {dni} DNI.",
                   carpeta=folder, corregidas=summary["corregidas"],
                   sin_clave=summary.get("sin_clave", 0),
                   respuestas=summary["respuestas_por_revisar"],
                   dni=summary["dni_por_completar"]))
        self.output_tabs.select(self.grades_tab)
        messagebox.showinfo(t("Notas finales"),
                            t("Se han calculado las notas y se han actualizado "
                              "{excel} y los informes de las subcarpetas "
                              "por bloque de «examenes».", excel=reports.MASTER_WORKBOOK_NAME),
                            parent=self.root)

    def _fill_grades_table(self, data):
        header, rows = reports.student_table(data)
        self.grades_table.delete(*self.grades_table.get_children())
        self.grades_table["columns"] = header
        for i, col in enumerate(header):
            self.grades_table.heading(col, text=col)
            width = 130 if i == 0 or col == t("Nota final") else max(90, min(160, len(str(col)) * 9))
            self.grades_table.column(col, width=width, anchor="center")
        for row in rows:
            values = [f"{v:.2f}" if isinstance(v, float) else v for v in row]
            self.grades_table.insert("", "end", values=values)

def main():
    root = tk.Tk()
    icon = resource_path("CorrecTest.ico")
    if icon.exists():
        try:
            root.iconbitmap(str(icon))
        except tk.TclError:
            pass
    app = Application(root)

    def close():
        app.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


if __name__ == "__main__":
    main()
