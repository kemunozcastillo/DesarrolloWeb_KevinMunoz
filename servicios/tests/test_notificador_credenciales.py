"""C5: el notificador lee su usuario del broker en Vault con su propio token; sin eso no se conecta."""

import httpx
import pytest

from notificador import main as notificador


def _respuesta(estado, cuerpo):
    return httpx.Response(estado, json=cuerpo, request=httpx.Request("GET", "https://vault:8200/x"))


def test_lee_usuario_y_clave_de_su_ruta_con_su_token(tmp_path, monkeypatch):
    token = tmp_path / "notificador.token"
    token.write_text("token-de-prueba\n")
    monkeypatch.setenv("VAULT_ADDR", "https://vault:8200")
    monkeypatch.setenv("VAULT_TOKEN_ARCHIVO", str(token))
    monkeypatch.setenv("ACTIVEMQ_RUTA_VAULT", "poke-fresh/activemq/notificador")
    visto = {}

    def get(url, headers=None, timeout=None, **k):
        visto.update(url=url, token=headers["X-Vault-Token"])
        return _respuesta(200, {"data": {"data": {"usuario": "notificador", "clave": "clave-de-prueba"}}})

    monkeypatch.setattr(notificador.httpx, "get", get)
    assert notificador.credenciales_broker() == ("notificador", "clave-de-prueba")
    assert visto["url"] == "https://vault:8200/v1/secret/data/poke-fresh/activemq/notificador"
    assert visto["token"] == "token-de-prueba"


def test_si_vault_niega_el_acceso_no_hay_credenciales_ni_se_cae_en_anonimo(tmp_path, monkeypatch):
    token = tmp_path / "t"
    token.write_text("x")
    monkeypatch.setenv("VAULT_TOKEN_ARCHIVO", str(token))
    monkeypatch.setenv("ACTIVEMQ_RUTA_VAULT", "poke-fresh/activemq/notificador")
    monkeypatch.setattr(notificador.httpx, "get", lambda *a, **k: _respuesta(403, {"errors": ["permission denied"]}))
    with pytest.raises(RuntimeError, match="Vault"):
        notificador.credenciales_broker()


def test_sin_ruta_configurada_se_mantiene_el_modo_anterior_para_entornos_locales(monkeypatch):
    monkeypatch.delenv("ACTIVEMQ_RUTA_VAULT", raising=False)
    monkeypatch.setenv("ACTIVEMQ_USUARIO", "u")
    monkeypatch.setenv("ACTIVEMQ_CLAVE", "c")
    assert notificador.credenciales_broker() == ("u", "c")
    monkeypatch.delenv("ACTIVEMQ_USUARIO")
    assert notificador.credenciales_broker() == (None, None)
