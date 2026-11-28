from types import SimpleNamespace

from pruebas.u3.recolectores import RegistradorRed, js_consulta, parsear_logs, parsear_salida_mongo


class PaginaFalsa:
    def __init__(self):
        self.manejadores = {}

    def on(self, evento, funcion):
        self.manejadores[evento] = funcion


def respuesta(url, estado, cabeceras, metodo="GET"):
    return SimpleNamespace(url=url, status=estado, headers=cabeceras, request=SimpleNamespace(method=metodo))


def test_parsear_logs_filtra_por_rid():
    texto = "a rid=abc\n[abc] AUTH ok\notra linea\n[xyz] AUTH ok\n"
    assert parsear_logs(texto, "abc") == ["a rid=abc", "[abc] AUTH ok"]


def test_registrador_ignora_cabeceras_secretas():
    pagina = PaginaFalsa()
    reg = RegistradorRed(pagina)
    pagina.manejadores["response"](respuesta(
        "https://localhost:8080/api/v1/pedidos", 201,
        {"x-request-id": "r1", "set-cookie": "pf_sesion=zzz", "content-type": "application/json"}, "POST"))
    assert reg.eventos == [{"metodo": "POST", "url": "https://localhost:8080/api/v1/pedidos", "estado": 201, "rid": "r1",
                            "cabeceras": {"x-request-id": "r1", "content-type": "application/json"}}]
    assert "pf_sesion" not in str(reg.eventos)


def test_registrador_solo_guarda_llamadas_a_la_api():
    pagina = PaginaFalsa()
    reg = RegistradorRed(pagina)
    pagina.manejadores["response"](respuesta("https://localhost:8080/css/styles.css", 200, {}))
    pagina.manejadores["response"](respuesta("https://localhost:8080/api/v1/catalogo/items", 200, {"x-request-id": "r2"}))
    assert [e["rid"] for e in reg.eventos] == ["r2"]
    assert reg.ultimo("catalogo")["estado"] == 200
    assert reg.ultimo("catalogo", "POST") is None


def test_js_consulta_codifica_filtro_y_limite():
    js = js_consulta("pedidos", {"_id": "PF-00001"}, {"estado": 1}, 3)
    assert 'db.getCollection("pedidos")' in js
    assert '{"_id": "PF-00001"}' in js and '.limit(3)' in js and "print(JSON.stringify(" in js


def test_parsear_salida_mongo_ignora_ruido():
    salida = 'Current Mongosh Log ID: x\n[{"_id": "PF-1", "estado": "PAGADO"}]\n'
    assert parsear_salida_mongo(salida) == [{"_id": "PF-1", "estado": "PAGADO"}]
    assert parsear_salida_mongo("[]\n") == []
    # mongosh por entrada estándar antepone el prompt "base> " a la línea de salida
    assert parsear_salida_mongo('pf_pedidos> [{"_id": "PF-1"}]\n\n') == [{"_id": "PF-1"}]
