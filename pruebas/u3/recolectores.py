"""Recolectores de evidencia: red del navegador, logs por X-Request-Id, MongoDB y capturas.

Todo lo que se guarda pasa por el sanitizador: nunca cookies, cabeceras de autenticación ni tokens.
"""

import json
import re
import subprocess
from pathlib import Path

from pruebas.u3.evidencias import Almacen, sanear_cabeceras

SERVICIOS_LOG = ("gateway", "auth", "pedidos", "inventario", "clientes", "pagos", "graphql")


class RegistradorRed:
    """Escucha las respuestas de la API que recibe una página de Playwright."""

    def __init__(self, pagina):
        self.eventos: list[dict] = []
        pagina.on("response", self._respuesta)

    def _respuesta(self, resp) -> None:
        if "/api/" not in resp.url:
            return
        self.eventos.append({
            "metodo": resp.request.method,
            "url": resp.url,
            "estado": resp.status,
            "rid": resp.headers.get("x-request-id"),
            "cabeceras": sanear_cabeceras(dict(resp.headers)),
        })

    def ultimo(self, ruta_contiene: str, metodo: str | None = None) -> dict | None:
        for evento in reversed(self.eventos):
            if ruta_contiene in evento["url"] and (metodo is None or evento["metodo"] == metodo):
                return evento
        return None


def parsear_logs(texto: str, rid: str) -> list[str]:
    return [linea for linea in texto.splitlines() if rid in linea]


def logs_de_peticion(sistema: Path, rid: str, desde: str = "30m") -> dict[str, list[str]]:
    """Líneas de log de cada contenedor que mencionan el X-Request-Id."""
    resultado: dict[str, list[str]] = {}
    for servicio in SERVICIOS_LOG:
        r = subprocess.run(
            ["docker", "compose", "logs", "--no-log-prefix", "--no-color", "--since", desde, servicio],
            cwd=sistema, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        resultado[servicio] = parsear_logs(r.stdout + r.stderr, rid)
    return resultado


def js_consulta(coleccion: str, filtro: dict, proyeccion: dict | None, limite: int) -> str:
    return (
        f'print(JSON.stringify(db.getCollection("{coleccion}").find({json.dumps(filtro)}, '
        f'{json.dumps(proyeccion or {})}).limit({int(limite)}).toArray()));'
    )


def parsear_salida_mongo(salida: str) -> list[dict]:
    for linea in reversed(salida.strip().splitlines()):
        # mongosh por entrada estándar antepone el prompt ("base> ") a la línea de salida
        inicio = linea.find("[")
        if inicio >= 0:
            return json.loads(linea[inicio:].strip())
    raise ValueError(f"la salida de mongosh no trae JSON: {salida[:200]!r}")


def consulta_mongo(sistema: Path, base: str, coleccion: str, filtro: dict, proyeccion: dict | None = None, limite: int = 5) -> list[dict]:
    """Consulta de solo lectura dentro del contenedor mongo, con las credenciales del propio contenedor
    (la clave no pasa por la línea de comandos del anfitrión)."""
    orden = (
        'mongosh --quiet --tls --tlsCAFile /run/tls/ca.pem --host localhost -u "$MONGO_INITDB_ROOT_USERNAME" '
        f'-p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin {base}'
    )
    r = subprocess.run(
        ["docker", "compose", "exec", "-T", "mongo", "sh", "-c", orden],
        cwd=sistema, input=js_consulta(coleccion, filtro, proyeccion, limite),
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
    )
    if r.returncode != 0:
        raise RuntimeError(f"mongosh falló: {r.stderr.strip()[-300:]}")
    return parsear_salida_mongo(r.stdout)


def capturar(pagina, almacen: Almacen, p: str, nombre: str, completa: bool = False, rid: str | None = None) -> str:
    return almacen.guardar_bytes(p, "captura", nombre, pagina.screenshot(full_page=completa), rid=rid)


def _enmascarar(valor):
    """Enmascara el token de una URL de pago (/pagar/<token>) en cualquier parte del cuerpo."""
    if isinstance(valor, str):
        return re.sub(r"(/pagar/)[^/\s\"']+", r"\1***", valor)
    if isinstance(valor, dict):
        return {k: _enmascarar(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_enmascarar(v) for v in valor]
    return valor


def evento_http(resp, cuerpo: dict | None = None) -> dict:
    """Solicitud y respuesta de una llamada httpx como evidencia: cabeceras sanitizadas y token de pago enmascarado."""
    evento = {
        "metodo": resp.request.method, "url": str(resp.request.url), "estado": resp.status_code,
        "rid": {k.lower(): v for k, v in dict(resp.headers).items()}.get("x-request-id"),
        "cabeceras": sanear_cabeceras(dict(resp.headers)),
    }
    if cuerpo is not None:
        evento["cuerpo"] = _enmascarar(cuerpo)
    return evento
