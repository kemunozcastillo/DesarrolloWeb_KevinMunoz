from pathlib import Path
from types import SimpleNamespace

import pytest

from pruebas.u3 import entorno


class Docker:
    """Sustituye subprocess.run: guarda cada orden y responde según un diccionario de salidas."""

    def __init__(self, salidas=None):
        self.llamadas: list[list[str]] = []
        self.salidas = salidas or {}

    def __call__(self, cmd, **kw):
        self.llamadas.append(list(cmd))
        clave = " ".join(cmd)
        for patron, salida in self.salidas.items():
            if patron in clave:
                return SimpleNamespace(returncode=0, stdout=salida, stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")


@pytest.fixture
def docker(monkeypatch):
    d = Docker()
    monkeypatch.setattr(entorno.subprocess, "run", d)
    monkeypatch.setattr(entorno, "esperar_sano", lambda *a, **k: None)
    return d


def test_info_version_marca_sucio_si_hay_cambios(monkeypatch):
    d = Docker({"rev-parse HEAD": "ce243f3aaaa\n", "abbrev-ref": "unidad-3\n", "status --porcelain": " M archivo.py\n"})
    monkeypatch.setattr(entorno.subprocess, "run", d)
    v = entorno.info_version(Path("."))
    assert v["commit"] == "ce243f3aaaa" and v["commit_corto"] == "ce243f3" and v["rama"] == "unidad-3"
    assert v["sucio"] is True
    assert v["fecha"].count(":") >= 2 and ("+" in v["fecha"][10:] or "-" in v["fecha"][10:])  # trae zona horaria


def test_problemas_servicios_detecta_reinicios_y_no_sanos():
    texto = "auth Up 1 minute (healthy)\npedidos Restarting (3) 20 seconds ago\npagos Up 1 minute (unhealthy)\nsemilla Exited (0) 1 hour ago\nvault Up 1 minute\n"
    problemas = entorno.problemas_servicios(texto)
    assert any("pedidos" in p for p in problemas) and any("pagos" in p for p in problemas)
    assert not any("semilla" in p or "vault" in p or "auth" in p for p in problemas)


def test_detener_servicio_reinicia_aunque_falle_el_bloque(docker):
    with pytest.raises(RuntimeError):
        with entorno.detener_servicio(Path("."), "pagos"):
            raise RuntimeError("la prueba falló")
    assert ["docker", "compose", "stop", "pagos"] in docker.llamadas
    assert ["docker", "compose", "start", "pagos"] in docker.llamadas


def test_desconectar_vault_reconecta_con_alias(monkeypatch):
    d = Docker({"ps -q vault": "abc123\n", "inspect": '{"poke-fresh_privada": {}, "poke-fresh_externa": {}}'})
    monkeypatch.setattr(entorno.subprocess, "run", d)
    monkeypatch.setattr(entorno, "esperar_sano", lambda *a, **k: None)
    with pytest.raises(RuntimeError):
        with entorno.desconectar_vault(Path(".")):
            raise RuntimeError("fallo a medias")
    assert ["docker", "network", "disconnect", "poke-fresh_privada", "abc123"] in d.llamadas
    assert ["docker", "network", "connect", "--alias", "vault", "poke-fresh_privada", "abc123"] in d.llamadas


def test_restablecer_fallos_pendientes_inicia_servicio_detenido(monkeypatch):
    d = Docker({"ps -a": "pagos Exited (0) 2 minutes ago\nauth Up 1 minute (healthy)\nsemilla Exited (0) 1 hour ago\n",
                "ps -q vault": "abc123\n", "inspect": '{"poke-fresh_privada": {}}'})
    monkeypatch.setattr(entorno.subprocess, "run", d)
    monkeypatch.setattr(entorno, "esperar_sano", lambda *a, **k: None)
    informe = entorno.restablecer_fallos_pendientes(Path("."))
    assert ["docker", "compose", "start", "pagos"] in d.llamadas
    assert any("pagos" in linea for linea in informe)
    assert not any("semilla" in linea for linea in informe)  # los de un solo uso no se tocan


def test_ipv4_ocupado_es_advertencia_y_no_bloquea(monkeypatch):
    """En esta máquina otro programa ocupa 127.0.0.1:8080; las pruebas usan localhost (::1). Se declara, no se bloquea."""
    import httpx

    def get(url, **kw):
        if "127.0.0.1" in url:
            raise httpx.ConnectError("sin conexión")
        return SimpleNamespace(status_code=200, text='{"gateway":"ok"}')

    monkeypatch.setattr(entorno.httpx, "get", get)
    monkeypatch.setattr(entorno.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0, stdout="", stderr=""))
    assert entorno.precondiciones(Path(".")) == []
    assert any("IPv4" in a for a in entorno.advertencias())


def test_restablecer_reconecta_vault_a_la_red_privada_con_su_alias(monkeypatch):
    d = Docker({"ps -a": "auth Up 1 minute (healthy)\n", "ps -q vault": "vlt1\n", "ps -q auth": "aut1\n",
                "inspect -f {{json .NetworkSettings.Networks}} vlt1": '{"poke-fresh_externa": {}}',
                "inspect -f {{json .NetworkSettings.Networks}} aut1": '{"poke-fresh_privada": {}}'})
    monkeypatch.setattr(entorno.subprocess, "run", d)
    monkeypatch.setattr(entorno, "esperar_sano", lambda *a, **k: None)
    hecho = entorno.restablecer_fallos_pendientes(Path("."))
    assert ["docker", "network", "connect", "--alias", "vault", "poke-fresh_privada", "vlt1"] in d.llamadas
    assert any("Vault" in h for h in hecho)


def test_precondiciones_informa_servicios_no_sanos_sin_reiniciar(monkeypatch):
    d = Docker({"ps -a": "pedidos Restarting (1) 5 seconds ago\nauth Up 1 minute (healthy)\n"})
    monkeypatch.setattr(entorno.subprocess, "run", d)
    monkeypatch.setattr(entorno.httpx, "get", lambda *a, **k: SimpleNamespace(status_code=200, text='{"gateway":"ok"}'))
    problemas = entorno.precondiciones(Path("."))
    assert any("pedidos" in p for p in problemas)


def test_parsear_imagenes_devuelve_servicio_e_id_corto():
    texto = '[{"ID":"sha256:7ed0e822e768f26d0e1588905f87d4c7","ContainerName":"poke-fresh-graphql-1","Repository":"poke-fresh-graphql","Tag":"latest"},{"ID":"sha256:f3f3f231","ContainerName":"poke-fresh-tls-init-1","Repository":"poke-fresh-tls-init","Tag":"latest"}]'
    assert entorno.parsear_imagenes(texto) == {"poke-fresh-graphql": "7ed0e822e768", "poke-fresh-tls-init": "f3f3f231"}
    assert entorno.parsear_imagenes("") == {}


def test_reiniciar_reconstruye_las_imagenes_desde_el_sistema_bajo_prueba(docker):
    entorno.reiniciar(Path("."))
    assert ["docker", "compose", "up", "-d", "--build"] in docker.llamadas
