import json
import urllib.error
import urllib.request

import pytest

from correctest import correction as correction, internals as internals, review as review


@pytest.fixture()
def folder(tmp_path):
    correction._review_page(tmp_path / "revision.html", [
        {"hoja": "hoja a.png", "campo": "dni", "motivo": "falta la letra", "recorte": ""},
        {"hoja": "hoja a.png", "campo": "1", "motivo": "varias opciones", "opciones": "ABCD",
         "recorte": ""},
    ], "ABCD")
    page_text = (tmp_path / "revision.html").read_text(encoding="utf-8")
    assert "PREVIAS" not in page_text and "METADATA_ACTUAL" not in page_text
    assert "META_GUARDADA" not in page_text
    return tmp_path


def _pedir(url, data=None):
    peticion = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(peticion, timeout=5) as respuesta:
        return respuesta.status, respuesta.read()


def test_guardar_correcciones_en_la_carpeta(folder):
    srv = review.ReviewServer(folder).start()
    try:
        status, body = _pedir(srv.url)
        assert status == 200
        html = body.decode("utf-8")
        assert "Guardar en la carpeta de resultados" in html
        assert "fetch('guardar'" in html

        csv_texto = '\ufeffhoja;campo;valor\n"hoja a.png";"dni";"12345678Z"\n"hoja a.png";"1";"A"\n'
        status, body = _pedir(srv.url.rsplit("/", 1)[0] + "/guardar", csv_texto.encode("utf-8"))
        assert status == 200
        assert json.loads(body) == {"ok": True, "guardadas": 2}
        guardado = (folder / "correcciones.csv").read_text(encoding="utf-8-sig")
        assert guardado.splitlines()[0] == "hoja;campo;valor"
        assert correction.read_corrections(folder / "correcciones.csv") == {
            ("hoja a.png", "dni"): "12345678Z", ("hoja a.png", "1"): "A"}
        assert srv.saved == 1
    finally:
        srv.close()


def test_guardar_correcciones_en_la_carpeta_interna(folder):
    interna = internals.prepare(folder)
    srv = review.ReviewServer(folder, corrections_folder=interna).start()
    try:
        csv_texto = '\ufeffhoja;campo;valor\n"hoja a.png";"dni";"12345678Z"\n'
        status, body = _pedir(srv.url.rsplit("/", 1)[0] + "/guardar", csv_texto.encode("utf-8"))
        assert status == 200
        assert json.loads(body)["ok"] is True
        assert (interna / "correcciones.csv").is_file()
        assert not (folder / "correcciones.csv").exists()
    finally:
        srv.close()


def test_solo_acepta_su_token_y_formato_valido(folder):
    srv = review.ReviewServer(folder).start()
    try:
        base = srv.url.rsplit("/", 1)[0]
        with pytest.raises(urllib.error.HTTPError) as error:
            _pedir(base.rsplit("/", 1)[0] + "/otro-token/revision.html")
        assert error.value.code == 403

        with pytest.raises(urllib.error.HTTPError) as error:
            _pedir(base + "/guardar", b"esto no es un csv")
        assert error.value.code == 400
        assert not (folder / "correcciones.csv").exists()
    finally:
        srv.close()


def test_html_local_mantiene_descarga(folder):
    pagina = (folder / "revision.html").read_text(encoding="utf-8")
    assert "a.download = 'correcciones.csv'" in pagina
    assert "location.protocol === 'http:'" in pagina
