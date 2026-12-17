"""Paths and migration of the internal technical files of a results folder."""
import csv
import json
import os
import shutil
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from .i18n import t

FOLDER = ".correctest"
DATA = "datos.json"
SUMMARY = "resumen.json"
CONFIG = "correccion.toml"
CORRECTIONS = "correcciones.csv"
CONTROL = "control"

_FILES = (DATA, SUMMARY, CONFIG, CORRECTIONS)
_LOCK_STATE = threading.local()


def folder(output):
    return Path(output) / FOLDER


def path(output, name):
    return folder(output) / name


def control_relative(filename):
    return f"{FOLDER}/{CONTROL}/{filename}"


def prepare(output):
    internal = folder(output)
    (internal / CONTROL).mkdir(parents=True, exist_ok=True)
    return internal


def has_data(output):
    output = Path(output)
    return path(output, DATA).is_file() or (output / DATA).is_file()


def atomic_write_bytes(target, data):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".ct-", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def atomic_write_text(target, text, encoding="utf-8"):
    atomic_write_bytes(target, text.encode(encoding))


@contextmanager
def output_lock(output):
    """Prevent concurrent operations on the same results folder."""
    resolved = str(Path(output).resolve())
    held = getattr(_LOCK_STATE, "paths", None)
    if held is None:
        held = set()
        _LOCK_STATE.paths = held
    if resolved in held:
        yield
        return
    internal = folder(output)
    internal.mkdir(parents=True, exist_ok=True)
    lock_path = internal / ".lock"
    try:
        descriptor = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError(t("La carpeta de resultados está siendo usada por otro proceso.")) from None
    try:
        with os.fdopen(descriptor, "w", encoding="ascii") as handle:
            handle.write(f"{os.getpid()} {time.time()}\n")
        held.add(resolved)
        try:
            yield
        finally:
            held.discard(resolved)
    finally:
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def _move_atomic(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".ct-", suffix=".tmp", dir=str(destination.parent))
    os.close(descriptor)
    try:
        shutil.copy2(source, temporary)
        os.replace(temporary, destination)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    source.unlink()


def _choose_newest(source, destination):
    if source.stat().st_mtime > destination.stat().st_mtime:
        destination.unlink()
        _move_atomic(source, destination)
    else:
        source.unlink()


def _merge_corrections(source, destination, remove_source=True):
    """Merge corrections by (sheet, field); for duplicates the newest file wins."""

    def read(path_value):
        with path_value.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, delimiter=";")
            fields = reader.fieldnames or ["hoja", "campo", "valor"]
            rows = {}
            for row in reader:
                if None in row or not row.get("hoja") or not row.get("campo"):
                    continue
                rows[(row["hoja"].strip(), row["campo"].strip())] = row
            return fields, rows

    fields_source, rows_source = read(source)
    fields_dest, rows_dest = read(destination)
    newest = rows_source if source.stat().st_mtime > destination.stat().st_mtime else rows_dest
    other = rows_dest if newest is rows_source else rows_source
    combined = dict(other)
    combined.update(newest)
    fields = fields_source if len(fields_source) >= len(fields_dest) else fields_dest
    if not all(field in fields for field in ("hoja", "campo", "valor")):
        fields = ["hoja", "campo", "valor"]
    temporary = destination.with_suffix(".csv.tmp")
    with temporary.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter=";", extrasaction="ignore")
        writer.writeheader()
        for key in sorted(combined):
            row = combined[key]
            writer.writerow({field: row.get(field, "") for field in fields})
    os.replace(temporary, destination)
    if remove_source:
        source.unlink()


def _update_control_paths(data_path):
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    changed = False
    for sheet in data.get("hojas", []):
        control = str(sheet.get("control") or "").replace("\\", "/")
        if control.startswith(f"{CONTROL}/"):
            sheet["control"] = f"{FOLDER}/{control}"
            changed = True
    if changed:
        atomic_write_text(data_path, json.dumps(data, ensure_ascii=False, indent=2))


def migrate_legacy(output):
    """Move technical files from older versions into .correctest/.

    Leave only deliverables in the root (master Excel, examenes/ and revision.html).
    Return True if any file was moved.
    """
    output = Path(output)
    if not output.is_dir():
        return False
    legacy_control = output / CONTROL
    has_legacy = any((output / name).is_file() for name in _FILES) or legacy_control.is_dir()
    if not has_legacy:
        return False

    internal = folder(output)
    staging = Path(tempfile.mkdtemp(prefix=".correctest-staging-", dir=str(output)))
    old_internal = None
    try:
        if internal.is_dir():
            shutil.copytree(internal, staging, dirs_exist_ok=True)
        for name in _FILES:
            source = output / name
            if not source.is_file():
                continue
            destination = staging / name
            if name == CORRECTIONS and destination.exists():
                _merge_corrections(source, destination, remove_source=False)
            elif not destination.exists() or \
                    source.stat().st_mtime > destination.stat().st_mtime:
                shutil.copy2(source, destination)

        if legacy_control.is_dir():
            destination_control = staging / CONTROL
            destination_control.mkdir(parents=True, exist_ok=True)
            for item in legacy_control.iterdir():
                if not item.is_file():
                    continue
                destination = destination_control / item.name
                if not destination.exists() or \
                        item.stat().st_mtime > destination.stat().st_mtime:
                    shutil.copy2(item, destination)

        if (staging / DATA).is_file():
            _update_control_paths(staging / DATA)

        # Swap the complete new internal state in one step, keeping a rollback copy.
        if internal.exists():
            old_internal = output / f".correctest-old-{os.getpid()}-{id(staging)}"
            os.replace(internal, old_internal)
        try:
            os.replace(staging, internal)
        except Exception:
            if old_internal is not None and old_internal.exists() and not internal.exists():
                try:
                    os.replace(old_internal, internal)
                    old_internal = None
                except OSError:
                    pass
            raise
        staging = None

        # Remove legacy files only after the new internal state is committed.
        for name in _FILES:
            source = output / name
            if source.is_file():
                source.unlink()
        if legacy_control.is_dir():
            for item in list(legacy_control.iterdir()):
                if item.is_file():
                    item.unlink()
            try:
                legacy_control.rmdir()
            except OSError:
                pass
        if old_internal is not None and old_internal.exists():
            shutil.rmtree(old_internal, ignore_errors=True)
        return True
    finally:
        if staging is not None and staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
