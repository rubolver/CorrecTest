"""File and folder dialogs.

Standard Windows dialogs are used by default (with This PC, OneDrive, network, etc.).
As an alternative, a custom Tk chooser avoids loading shell extensions in the application;
it can be enabled from the interface if the Windows dialog fails.
"""
import contextlib
import os
import string
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .i18n import t

FONT = "Segoe UI"


@contextlib.contextmanager
def _silence_critical_errors():
    """Prevent a shell extension failure from showing the "Bad image" warning."""
    if os.name != "nt":
        yield
        return
    kernel = previous = None
    ok = 0
    try:
        import ctypes
        kernel = ctypes.windll.kernel32
        previous = ctypes.c_uint(0)
        ok = kernel.SetThreadErrorMode(0x0001, ctypes.byref(previous))  # SEM_FAILCRITICALERRORS
    except Exception:
        ok = 0
    try:
        yield
    finally:
        if ok and kernel is not None and previous is not None:
            try:
                kernel.SetThreadErrorMode(previous.value, None)
            except Exception:
                pass


def _dialog_start(initial):
    if not initial:
        return None
    try:
        path = Path(str(initial)).expanduser()
        if path.is_dir():
            return str(path)
        if path.parent.is_dir():
            return str(path.parent)
    except OSError:
        pass
    return None


def _special_folder_csidl(csidl):
    if os.name != "nt":
        return None
    try:
        import ctypes
        buffer = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buffer) == 0:
            path = Path(buffer.value)
            if path.is_dir():
                return path
    except Exception:
        pass
    return None


def _canonical_known_folders():
    result, seen = [], set()

    def add(label, path):
        try:
            path = Path(path)
            key = str(path).lower()
            if path.is_dir() and key not in seen:
                result.append((label, path))
                seen.add(key)
        except OSError:
            pass

    if os.name == "nt":
        add("Escritorio", _special_folder_csidl(0x0010) or Path.home() / "Desktop")
        for name in ("Downloads", "Descargas"):
            add("Descargas", Path.home() / name)
            add("Descargas", Path.home() / "OneDrive" / name)
        add("Documentos", _special_folder_csidl(0x0005) or Path.home() / "Documents")
        add("Imágenes", _special_folder_csidl(0x0027) or Path.home() / "Pictures")
        add("Música", _special_folder_csidl(0x000D) or Path.home() / "Music")
        add("Vídeos", _special_folder_csidl(0x000E) or Path.home() / "Videos")
    else:
        for label, name in (("Escritorio", "Desktop"), ("Descargas", "Downloads"),
                            ("Documentos", "Documents"), ("Imágenes", "Pictures")):
            add(label, Path.home() / name)
    add("Inicio", Path.home())
    return result


def known_folders():
    """List of (label, path) for quick access: Desktop, Downloads, etc."""
    return [(t(label), path) for label, path in _canonical_known_folders()]


def desktop_folder():
    for label, path in _canonical_known_folders():
        if label == "Escritorio":
            return path
    return Path.home()


class PathDialog(tk.Toplevel):
    """Choose a folder, an existing file or a save path.

    mode: "folder", "open" or "save".
    Result in .result:
      - "folder": str | None
      - "open": str | None (multiple=False) or list[str] | None (multiple=True)
      - "save": str | None
    """

    def __init__(self, parent, title, mode, initial_directory=None, initial_name="",
                 extensions=None, multiple=False):
        super().__init__(parent)
        self.parent = parent
        self.mode = mode
        self.multiple = multiple
        self.extensions = tuple(extension.lower() for extension in (extensions or ()))
        self.result = None
        self.directory = None
        self.entries = []

        self.title(title)
        self.transient(parent)
        self.grab_set()
        self.geometry("780x560")
        self.minsize(620, 440)
        self.configure(bg="#F3F5F9")
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Escape>", lambda _event: self._cancel())

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        top = ttk.Frame(frame)
        top.pack(fill="x")
        ttk.Label(top, text=t("Unidad:")).grid(row=0, column=0, sticky="w")
        self.var_drive = tk.StringVar()
        self.cmb_drive = ttk.Combobox(top, textvariable=self.var_drive, state="readonly",
                                      width=10, values=self._drives())
        self.cmb_drive.grid(row=0, column=1, sticky="w", padx=(4, 14))
        self.cmb_drive.bind("<<ComboboxSelected>>", self._change_drive)

        ttk.Label(top, text=t("Carpeta:")).grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.var_directory = tk.StringVar()
        self.ent_directory = ttk.Entry(top, textvariable=self.var_directory)
        self.ent_directory.grid(row=1, column=1, columnspan=4, sticky="ew", pady=(8, 0))
        self.ent_directory.bind("<Return>", lambda _event: self._go_to_text())
        ttk.Button(top, text=t("Ir"), command=self._go_to_text).grid(
            row=1, column=5, padx=(6, 0), pady=(8, 0))
        ttk.Button(top, text=t("Subir"), command=self._up).grid(
            row=1, column=6, padx=(6, 0), pady=(8, 0))
        top.columnconfigure(2, weight=1)

        ttk.Label(frame, text=t("Doble clic para entrar en una carpeta o elegir un archivo."),
                  foreground="#595959").pack(anchor="w", pady=(10, 4))

        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)
        sidebar = ttk.Frame(body)
        sidebar.pack(side="left", fill="y", padx=(0, 10))
        ttk.Label(sidebar, text=t("Accesos rápidos"), font=(FONT, 9, "bold")).pack(
            anchor="w", pady=(0, 4))
        for label, path in known_folders():
            ttk.Button(sidebar, text=label, width=15,
                       command=lambda selected=path: self._load(selected)).pack(fill="x", pady=2)

        middle = ttk.Frame(body)
        middle.pack(side="left", fill="both", expand=True)
        self.lst = tk.Listbox(middle, selectmode="extended" if multiple else "browse",
                              font=(FONT, 10), activestyle="dotbox", relief="solid",
                              borderwidth=1)
        self.lst.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(middle, orient="vertical", command=self.lst.yview)
        scrollbar.pack(side="right", fill="y")
        self.lst.config(yscrollcommand=scrollbar.set)
        self.lst.bind("<Double-Button-1>", self._double_click)
        self.lst.bind("<Return>", lambda _event: self._accept())

        self.var_name = tk.StringVar(value=initial_name)
        if mode == "save":
            name_row = ttk.Frame(frame)
            name_row.pack(fill="x", pady=(10, 0))
            ttk.Label(name_row, text=t("Nombre de archivo:")).pack(side="left")
            self.ent_name = ttk.Entry(name_row, textvariable=self.var_name)
            self.ent_name.pack(side="left", fill="x", expand=True, padx=8)
            self.ent_name.bind("<Return>", lambda _event: self._accept())

        self.lbl_warning = ttk.Label(frame, text="", foreground="#9C0006", wraplength=730)
        self.lbl_warning.pack(anchor="w", pady=(8, 0))

        footer = ttk.Frame(frame)
        footer.pack(fill="x", pady=(8, 0))
        ok_text = {"folder": t("Seleccionar esta carpeta"), "open": t("Abrir"),
                   "save": t("Guardar")}[mode]
        self.btn_ok = ttk.Button(footer, text=ok_text, style="Accent.TButton",
                                 command=self._accept)
        self.btn_ok.pack(side="right")
        ttk.Button(footer, text=t("Cancelar"), command=self._cancel).pack(side="right", padx=8)

        self._load(self._valid_directory(initial_directory))
        self.update_idletasks()
        self._center()
        if mode == "save":
            self.ent_name.focus_set()
            self.ent_name.icursor("end")
        else:
            self.lst.focus_set()

    def _center(self):
        try:
            width, height = self.winfo_width(), self.winfo_height()
            x = self.parent.winfo_rootx() + max(0, (self.parent.winfo_width() - width) // 2)
            y = self.parent.winfo_rooty() + max(0, (self.parent.winfo_height() - height) // 2)
            self.geometry(f"+{max(0, x)}+{max(0, y)}")
        except tk.TclError:
            pass

    def _drives(self):
        if os.name != "nt":
            return ["/"]
        drives = []
        for letter in string.ascii_uppercase:
            if Path(f"{letter}:\\").exists():
                drives.append(f"{letter}:\\")
        return drives or ["C:\\"]

    def _valid_directory(self, path):
        if path:
            candidate = Path(str(path)).expanduser()
            try:
                if candidate.is_file():
                    candidate = candidate.parent
                if candidate.is_dir():
                    return candidate
            except OSError:
                pass
        for fallback in (Path.home() / "Documents", Path.home() / "Documentos", Path.home()):
            try:
                if fallback.is_dir():
                    return fallback
            except OSError:
                pass
        return Path("C:\\") if Path("C:\\").exists() else Path("/")

    def _warning(self, text=""):
        self.lbl_warning.config(text=text)

    # ------------------------------------------------------------------ navigation
    def _load(self, directory):
        try:
            path = Path(directory).expanduser().resolve()
            if not path.is_dir():
                raise OSError(t("La ruta no es una carpeta."))
            children = sorted(path.iterdir(), key=lambda item: (not self._is_dir(item), item.name.lower()))
        except OSError as exc:
            self._warning(t("No se puede abrir la carpeta: {error}", error=exc))
            return
        self._warning()
        self.directory = path
        self.var_directory.set(str(path))
        drive = path.anchor or ""
        if drive and drive in self.cmb_drive["values"]:
            self.var_drive.set(drive)
        self.entries = []
        for child in children:
            try:
                is_dir = child.is_dir()
            except OSError:
                continue
            if is_dir:
                self.entries.append((child.name, child, True))
            elif self.mode != "folder":
                if not self.extensions or child.suffix.lower() in self.extensions:
                    self.entries.append((child.name, child, False))
        self.lst.delete(0, "end")
        for name, _path, is_dir in self.entries:
            self.lst.insert("end", t("[Carpeta] {nombre}", nombre=name) if is_dir else name)

    @staticmethod
    def _is_dir(path):
        try:
            return path.is_dir()
        except OSError:
            return False

    def _change_drive(self, _event=None):
        value = self.var_drive.get()
        if value:
            self._load(value)

    def _up(self):
        if self.directory is None:
            return
        parent = self.directory.parent
        if parent != self.directory:
            self._load(parent)

    def _go_to_text(self):
        text = self.var_directory.get().strip().strip('"')
        if not text:
            return
        path = Path(text).expanduser()
        try:
            if path.is_dir():
                self._load(path)
            elif path.is_file():
                if self.mode == "open":
                    self.result = str(path) if not self.multiple else [str(path)]
                    self.destroy()
                elif self.mode == "save":
                    self._load(path.parent)
                    self.var_name.set(path.name)
                else:
                    self._load(path.parent)
            else:
                self._warning(t("La ruta no existe."))
        except OSError as exc:
            self._warning(str(exc))

    def _double_click(self, event):
        index = self.lst.nearest(event.y)
        if index < 0 or index >= len(self.entries):
            return
        _name, path, is_dir = self.entries[index]
        if is_dir:
            self._load(path)
        else:
            self.lst.selection_clear(0, "end")
            self.lst.selection_set(index)
            self._accept()

    # ------------------------------------------------------------------ accept
    def _accept(self):
        if self.mode == "folder":
            selection = self.lst.curselection()
            if selection and selection[0] < len(self.entries):
                _name, path, is_dir = self.entries[selection[0]]
                if is_dir:
                    self.result = str(path)
                    self.destroy()
                    return
            self.result = str(self.directory)
            self.destroy()
            return

        if self.mode == "open":
            selection = self.lst.curselection()
            files = [self.entries[index][1] for index in selection
                     if index < len(self.entries) and not self.entries[index][2]]
            if not files:
                if len(selection) == 1 and selection[0] < len(self.entries) \
                        and self.entries[selection[0]][2]:
                    self._load(self.entries[selection[0]][1])
                    return
                self._warning(t("Selecciona un archivo de la lista."))
                return
            paths = [str(path) for path in files]
            if not self.multiple:
                paths = paths[:1]
            self.result = paths if self.multiple else paths[0]
            self.destroy()
            return

        if self.mode == "save":
            name = self.var_name.get().strip()
            if not name:
                self._warning(t("Escribe un nombre de archivo."))
                return
            if any(char in name for char in '<>:"/\\|?*'):
                self._warning(t("El nombre de archivo contiene caracteres no permitidos."))
                return
            if name in (".", ".."):
                self._warning(t("El nombre de archivo contiene caracteres no permitidos."))
                return
            path = self.directory / name
            if self.extensions and path.suffix.lower() not in self.extensions:
                path = path.with_suffix(self.extensions[0])
            if path.exists() and not messagebox.askyesno(
                    t("Sobrescribir"), t("El archivo ya existe:\n{ruta}\n\n¿Quieres sustituirlo?",
                                         ruta=path),
                    parent=self):
                return
            self.result = str(path)
            self.destroy()

    def _cancel(self):
        self.result = None
        self.destroy()


def _file_types(extensions, description=None):
    description = description or t("Documento PDF")
    extensions = tuple(extensions or ())
    if extensions == (".pdf",):
        return [(description, "*.pdf")]
    if extensions:
        return [(description, " ".join(f"*{extension}" for extension in extensions)),
                (t("Todos los archivos"), "*.*")]
    return [(t("Todos los archivos"), "*.*")]


def choose_folder(parent, title, initial=None, native=True):
    if native:
        options = {"parent": parent, "title": title, "mustexist": True}
        start = _dialog_start(initial)
        if start:
            options["initialdir"] = start
        with _silence_critical_errors():
            path = filedialog.askdirectory(**options)
        return path or None
    dialog = PathDialog(parent, title, "folder", initial_directory=initial)
    parent.wait_window(dialog)
    return dialog.result


def open_files(parent, title, initial=None, extensions=None, multiple=False, initial_name="",
               native=True, description=None):
    if native:
        options = {"parent": parent, "title": title,
                   "filetypes": _file_types(extensions, description or t("Plantillas PDF"))}
        start = _dialog_start(initial)
        if start:
            options["initialdir"] = start
        if initial_name:
            options["initialfile"] = initial_name
        with _silence_critical_errors():
            paths = filedialog.askopenfilenames(**options)
        if not paths:
            return None
        return list(paths) if multiple else paths[0]
    dialog = PathDialog(parent, title, "open", initial_directory=initial,
                        initial_name=initial_name, extensions=extensions, multiple=multiple)
    parent.wait_window(dialog)
    return dialog.result


def save_file(parent, title, initial=None, initial_name="", extensions=None, native=True,
              description=None):
    if native:
        options = {"parent": parent, "title": title,
                   "filetypes": _file_types(extensions, description or t("Documento PDF"))}
        start = _dialog_start(initial)
        if start:
            options["initialdir"] = start
        if initial_name:
            options["initialfile"] = initial_name
        if extensions:
            options["defaultextension"] = tuple(extensions)[0]
        with _silence_critical_errors():
            path = filedialog.asksaveasfilename(**options)
        return path or None
    dialog = PathDialog(parent, title, "save", initial_directory=initial,
                        initial_name=initial_name, extensions=extensions)
    parent.wait_window(dialog)
    return dialog.result
