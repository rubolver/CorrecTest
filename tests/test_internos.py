import json
import os

import pytest

from correctest import internals as internals


def test_migra_archivos_tecnicos_y_conserva_visibles(tmp_path):
    legado = {
        "datos.json": json.dumps({"hojas": [{"control": "control\\a.png"}]}),
        "resumen.json": "{}",
        "correccion.toml": 'opciones = "ABCD"\n',
        "correcciones.csv": "hoja;campo;valor\na.png;dni;12345678Z\n",
    }
    for name, text in legado.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    (tmp_path / "control").mkdir()
    (tmp_path / "control" / "a.png").write_bytes(b"png")
    (tmp_path / "control" / "b.png").write_bytes(b"png-viejo")
    (tmp_path / "revision.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "Resultados_CorrecTest.xlsx").write_bytes(b"xlsx")

    assert internals.migrate_legacy(tmp_path) is True
    interna = tmp_path / ".correctest"
    for name in legado:
        assert not (tmp_path / name).exists()
        assert (interna / name).is_file()
    assert not (tmp_path / "control").exists()
    assert sorted(p.name for p in (interna / "control").iterdir()) == ["a.png", "b.png"]
    data = json.loads((interna / "datos.json").read_text(encoding="utf-8"))
    assert data["hojas"][0]["control"] == ".correctest/control/a.png"
    assert (tmp_path / "revision.html").is_file()
    assert (tmp_path / "Resultados_CorrecTest.xlsx").is_file()
    assert internals.migrate_legacy(tmp_path) is False


def test_migracion_conserva_el_archivo_mas_reciente(tmp_path):
    (tmp_path / "datos.json").write_text('{"version": 0}', encoding="utf-8")
    interna = tmp_path / ".correctest"
    interna.mkdir()
    (interna / "datos.json").write_text('{"version": 1}', encoding="utf-8")
    (tmp_path / "control").mkdir()
    (tmp_path / "control" / "a.png").write_bytes(b"antiguo")
    (interna / "control").mkdir()
    (interna / "control" / "a.png").write_bytes(b"nuevo")
    os.utime(tmp_path / "datos.json", (1, 1))
    os.utime(tmp_path / "control" / "a.png", (1, 1))

    internals.migrate_legacy(tmp_path)
    assert json.loads((interna / "datos.json").read_text(encoding="utf-8")) == {"version": 1}
    assert (interna / "control" / "a.png").read_bytes() == b"nuevo"
    assert not (tmp_path / "datos.json").exists()
    assert not (tmp_path / "control").exists()


def test_migration_failure_keeps_original_state(tmp_path, monkeypatch):
    interna = tmp_path / ".correctest"
    interna.mkdir()
    (interna / "datos.json").write_text('{"version": 2}', encoding="utf-8")
    (tmp_path / "datos.json").write_text('{"version": 1}', encoding="utf-8")
    (tmp_path / "resumen.json").write_text("{}", encoding="utf-8")
    real_copy = internals.shutil.copy2

    def failing_copy(src, dst, *args, **kwargs):
        if str(src).endswith("resumen.json"):
            raise OSError("disk full")
        return real_copy(src, dst, *args, **kwargs)

    monkeypatch.setattr(internals.shutil, "copy2", failing_copy)
    with pytest.raises(OSError):
        internals.migrate_legacy(tmp_path)
    assert (interna / "datos.json").read_text(encoding="utf-8") == '{"version": 2}'
    assert (tmp_path / "datos.json").is_file()
    assert (tmp_path / "resumen.json").is_file()
    assert not list(tmp_path.glob(".correctest-staging-*"))
    assert not list(tmp_path.glob(".correctest-old-*"))
