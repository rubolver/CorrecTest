import tkinter as tk
from pathlib import Path

import pytest

from correctest import dialogs as dialogs


@pytest.fixture(scope="module")
def root():
    try:
        window = tk.Tk()
    except tk.TclError:
        pytest.skip("Tk no disponible en este entorno")
    window.withdraw()
    yield window
    window.destroy()


@pytest.fixture
def carpetas(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "uno.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "dos.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "nota.txt").write_text("hola", encoding="utf-8")
    return tmp_path


def test_abrir_varios_pdf(root, carpetas):
    dlg = dialogs.PathDialog(root, "Abrir", "open", initial_directory=carpetas,
                             extensions=(".pdf",), multiple=True)
    root.update()
    names = [dlg.lst.get(i) for i in range(dlg.lst.size())]
    assert names == ["[Carpeta] sub", "dos.pdf", "uno.pdf"]
    for i, (_n, _p, is_dir) in enumerate(dlg.entries):
        if not is_dir:
            dlg.lst.selection_set(i)
    dlg._accept()
    assert sorted(Path(r).name for r in dlg.result) == ["dos.pdf", "uno.pdf"]


def test_elegir_carpeta(root, carpetas):
    dlg = dialogs.PathDialog(root, "Carpeta", "folder", initial_directory=carpetas)
    root.update()
    dlg.lst.selection_set(0)
    dlg._accept()
    assert Path(dlg.result).name == "sub"


def test_accesos_rapidos_incluyen_escritorio(root, carpetas):
    dlg = dialogs.PathDialog(root, "Carpeta", "folder", initial_directory=carpetas)
    root.update()
    buttons = []

    def recorrer(widget):
        for child in widget.winfo_children():
            if child.winfo_class() == "TButton":
                buttons.append(child.cget("text"))
            recorrer(child)

    recorrer(dlg)
    assert "Escritorio" in buttons and "Inicio" in buttons
    assert dialogs.desktop_folder().is_dir()
    dlg._cancel()


def test_guardar_anade_extension(root, carpetas):
    dlg = dialogs.PathDialog(root, "Guardar", "save", initial_directory=carpetas,
                             initial_name="mi_hoja", extensions=(".pdf",))
    root.update()
    dlg._accept()
    assert dlg.result == str(carpetas.resolve() / "mi_hoja.pdf")


def test_envoltorios_dialogos_nativos(monkeypatch, carpetas):
    llamadas = {}

    def askdirectory(**kw):
        llamadas["carpeta"] = kw
        return str(carpetas)

    def askopenfilenames(**kw):
        llamadas["abrir"] = kw
        return (str(carpetas / "uno.pdf"), str(carpetas / "dos.pdf"))

    def asksaveasfilename(**kw):
        llamadas["guardar"] = kw
        return str(carpetas / "mi_hoja.pdf")

    monkeypatch.setattr(dialogs.filedialog, "askdirectory", askdirectory)
    monkeypatch.setattr(dialogs.filedialog, "askopenfilenames", askopenfilenames)
    monkeypatch.setattr(dialogs.filedialog, "asksaveasfilename", asksaveasfilename)

    assert dialogs.choose_folder(None, "Carpeta", initial=carpetas) == str(carpetas)
    assert llamadas["carpeta"]["initialdir"] == str(carpetas)
    paths = dialogs.open_files(None, "Abrir", initial=carpetas, extensions=(".pdf",),
                                    multiple=True)
    assert len(paths) == 2 and llamadas["abrir"]["filetypes"] == [("Plantillas PDF", "*.pdf")]
    assert dialogs.open_files(None, "Abrir", initial=carpetas, extensions=(".pdf",)) == \
        str(carpetas / "uno.pdf")
    path = dialogs.save_file(None, "Guardar", initial=carpetas,
                                    initial_name="plantilla_A1.pdf", extensions=(".pdf",))
    assert path == str(carpetas / "mi_hoja.pdf")
    assert llamadas["guardar"]["defaultextension"] == ".pdf"
    assert llamadas["guardar"]["initialfile"] == "plantilla_A1.pdf"
