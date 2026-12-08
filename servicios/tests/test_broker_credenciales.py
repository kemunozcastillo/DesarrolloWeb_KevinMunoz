"""C5: el broker ActiveMQ exige usuario y clave; cada servicio los lee de SU ruta de Vault (nunca del compose ni del código)."""

import sys
import types

import pytest

from comun import vault
from comun.config import ajustes
from pedidos import eventos


class ConexionFalsa:
    registro: list = []

    def __init__(self, *a, **k):
        pass

    def set_ssl(self, **k):
        pass

    def connect(self, *args, **kwargs):
        ConexionFalsa.registro.append(("connect", args, kwargs.get("wait")))

    def send(self, **k):
        ConexionFalsa.registro.append(("send", k["destination"]))

    def disconnect(self):
        pass


@pytest.fixture
def stomp_falso(monkeypatch):
    ConexionFalsa.registro = []
    modulo = types.SimpleNamespace(Connection12=ConexionFalsa)
    monkeypatch.setitem(sys.modules, "stomp", modulo)
    return ConexionFalsa


def test_pedidos_se_conecta_al_broker_con_usuario_y_clave(stomp_falso):
    eventos._enviar("/queue/cocina", {"tipo": "PEDIDO_PAGADO"}, ("pedidos", "clave-de-prueba"))
    assert stomp_falso.registro[0] == ("connect", ("pedidos", "clave-de-prueba"), True)
    assert ("send", "/queue/cocina") in stomp_falso.registro


def test_sin_credenciales_ya_no_se_conecta_anonimo(stomp_falso):
    with pytest.raises(RuntimeError, match="credenciales"):
        eventos._enviar("/queue/cocina", {}, None)
    assert stomp_falso.registro == []  # ni siquiera intenta conectarse


async def test_las_credenciales_salen_de_la_ruta_de_vault_configurada(monkeypatch):
    monkeypatch.setenv("ACTIVEMQ_RUTA_VAULT", "poke-fresh/activemq/pedidos")
    ajustes.cache_clear()
    vault.usar_valores_fijos({"poke-fresh/activemq/pedidos": {"usuario": "pedidos", "clave": "xyz"}})
    try:
        assert await eventos._credenciales() == ("pedidos", "xyz")
    finally:
        vault.usar_valores_fijos(None)
        ajustes.cache_clear()


async def test_si_vault_no_entrega_las_credenciales_no_se_publica_y_el_pedido_sigue(monkeypatch, stomp_falso):
    monkeypatch.setenv("ACTIVEMQ_HOST", "activemq")
    monkeypatch.setenv("ACTIVEMQ_RUTA_VAULT", "poke-fresh/activemq/pedidos")
    ajustes.cache_clear()
    vault.usar_valores_fijos({})  # Vault sin esa ruta (o sin permiso)
    try:
        assert await eventos.publicar("/queue/cocina", {"tipo": "PEDIDO_PAGADO"}) is False  # mejor esfuerzo: no rompe el pago
        assert stomp_falso.registro == []
    finally:
        vault.usar_valores_fijos(None)
        ajustes.cache_clear()
