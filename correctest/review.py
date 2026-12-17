"""Minimal local server so revision.html can save correcciones.csv in its results folder.

A browser cannot write to disk from a page opened as a local file (file://).
CorrecTest serves the page from 127.0.0.1 with a random token and the page's button
POSTs the CSV; the server writes it into the internal results folder.
"""
import csv
import io
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .i18n import t

MAX_BODY = 2 * 1024 * 1024
HEADER = "hoja;campo;valor"
FULL_HEADER = "hoja;campo;valor;documento;pagina;examen;huella"
_BASE_FIELDS = ["hoja", "campo", "valor"]
_OPTIONAL_FIELDS = ["documento", "pagina", "examen", "huella"]


def _valid_header(line):
    fields = [field.strip() for field in line.split(";")]
    if fields[:3] != _BASE_FIELDS:
        return False
    if fields == _BASE_FIELDS:
        return True
    return set(fields) <= set(_BASE_FIELDS + _OPTIONAL_FIELDS) and "huella" in fields


class ReviewServer:
    """Serve revision.html from a results folder and receive corrections."""

    def __init__(self, folder, corrections_folder=None):
        self.folder = Path(folder)
        self.corrections_folder = Path(corrections_folder) if corrections_folder else self.folder
        self.token = secrets.token_urlsafe(18)
        self._httpd = None
        self._thread = None
        self._lock = threading.Lock()
        self.saved = 0

    def start(self):
        if self._httpd is not None:
            return self
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def _send(self, status, body, content_type):
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def _authorized(self):
                return urlparse(self.path).path.startswith(f"/{owner.token}/")

            def do_GET(self):
                route = urlparse(self.path).path
                if not self._authorized():
                    self._send(403, t("No autorizado").encode("utf-8"),
                               "text/plain; charset=utf-8")
                    return
                if route.endswith("revision.html") or route == f"/{owner.token}/":
                    data = owner._page()
                    if data is None:
                        self._send(404, t("No existe revision.html").encode("utf-8"),
                                   "text/plain; charset=utf-8")
                    else:
                        self._send(200, data, "text/html; charset=utf-8")
                else:
                    self._send(404, t("No encontrado").encode("utf-8"),
                               "text/plain; charset=utf-8")

            def do_POST(self):
                route = urlparse(self.path).path
                if not self._authorized() or not route.endswith("/guardar"):
                    self._send(403, t("No autorizado").encode("utf-8"),
                               "text/plain; charset=utf-8")
                    return
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                    if length <= 0 or length > MAX_BODY:
                        raise ValueError(t("tamaño del archivo no válido"))
                    total = owner.save(self.rfile.read(length))
                    body = json.dumps({"ok": True, "guardadas": total}).encode("utf-8")
                    self._send(200, body, "application/json; charset=utf-8")
                except Exception as exc:
                    body = json.dumps({"ok": False, "error": str(exc)}).encode("utf-8")
                    self._send(400, body, "application/json; charset=utf-8")

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self

    def close(self):
        with self._lock:
            httpd, self._httpd, self._thread = self._httpd, None, None
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()

    @property
    def url(self):
        if self._httpd is None:
            raise RuntimeError(t("El servidor de revisión no está iniciado."))
        host, port = self._httpd.server_address[:2]
        return f"http://{host}:{port}/{self.token}/revision.html"

    def _page(self):
        path = self.folder / "revision.html"
        return path.read_bytes() if path.is_file() else None

    def save(self, body):
        """Validate the received CSV and save it as correcciones.csv in the internal folder."""
        text = body.decode("utf-8-sig")
        lines = text.splitlines()
        if not lines or not _valid_header(lines[0]):
            raise ValueError(t("el archivo recibido no tiene el formato esperado"))
        reader = csv.reader(io.StringIO(text), delimiter=";")
        header = next(reader)
        for row in reader:
            if len(row) != len(header):
                raise ValueError(t("el archivo recibido no tiene el formato esperado"))
        if not any(field in header for field in _OPTIONAL_FIELDS):
            normalized = [field.strip() for field in header]
            if normalized != _BASE_FIELDS:
                raise ValueError(t("el archivo recibido no tiene el formato esperado"))
        with self._lock:
            self.corrections_folder.mkdir(parents=True, exist_ok=True)
            path = self.corrections_folder / "correcciones.csv"
            temporary = self.corrections_folder / "correcciones.csv.tmp"
            temporary.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))
            temporary.replace(path)
            self.saved += 1
        return sum(1 for line in lines[1:] if line.strip())
