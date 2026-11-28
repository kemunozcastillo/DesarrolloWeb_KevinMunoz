import pytest

from pruebas.u3.evidencias import Almacen, buscar_secretos, escanear_carpeta, sanear_cabeceras


def test_sanear_quita_cookie_y_authorization():
    cab = {"Cookie": "pf_sesion=abc", "Authorization": "Basic x", "Set-Cookie": "pf_sesion=zzz; HttpOnly",
           "X-Request-Id": "r1", "Content-Type": "application/json"}
    assert sanear_cabeceras(cab) == {"x-request-id": "r1", "content-type": "application/json"}


def test_buscar_secretos_detecta_cookie_y_clave_demo():
    assert "pf_sesion=" in buscar_secretos("Cookie: pf_sesion=abc123")
    assert "Cliente2026" in buscar_secretos('{"clave": "Cliente2026"}')
    assert "set-cookie" in buscar_secretos("Set-Cookie: x=1")
    assert buscar_secretos("pedido PF-00081 estado PAGADO") == []


def test_almacen_numera_por_corrida(tmp_path):
    a = Almacen(tmp_path, "RUN01")
    b = Almacen(tmp_path, "RUN02")
    assert a.guardar_texto("P01", "log", "gateway", "linea") == "E001"
    assert a.guardar_texto("P01", "mongo", "pedido", "{}") == "E002"
    assert b.guardar_bytes("P02", "captura", "paso1", b"\x89PNG") == "E001"
    indice = a.indice()
    assert [e["id"] for e in indice] == ["E001", "E002"]
    assert indice[0]["ruta"] == "RUN01/E001-P01-log-gateway.txt"
    assert (tmp_path / "RUN01" / "E002-P01-mongo-pedido.json").exists()


def test_almacen_rechaza_texto_con_secretos(tmp_path):
    a = Almacen(tmp_path, "RUN01")
    with pytest.raises(ValueError):
        a.guardar_texto("P01", "log", "malo", "Set-Cookie: pf_sesion=abc")
    assert list((tmp_path / "RUN01").glob("E*")) == []


def test_almacen_no_pisa_evidencias_existentes(tmp_path):
    Almacen(tmp_path, "RUN01").guardar_texto("P01", "log", "a", "x")
    segundo = Almacen(tmp_path, "RUN01")
    assert segundo.guardar_texto("P01", "log", "b", "y") == "E002"


def test_escanear_carpeta_reporta_archivo(tmp_path):
    (tmp_path / "ok.txt").write_text("todo limpio", encoding="utf-8")
    (tmp_path / "malo.json").write_text('{"h": "Authorization: Basic abc"}', encoding="utf-8")
    (tmp_path / "foto.png").write_bytes(b"\x89PNG pf_sesion=binario")
    hallados = escanear_carpeta(tmp_path)
    assert [(p.name, s) for p, s in hallados] == [("malo.json", "authorization:")]
