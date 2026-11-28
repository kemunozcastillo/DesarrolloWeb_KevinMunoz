"""Contexto que reciben las pruebas: clientes HTTP, páginas de Playwright, MongoDB, logs y helpers de evidencia.

Las sesiones se guardan en caché por corrida para no agotar el límite de logins del gateway (20 por minuto por IP);
un limitador espera si ya hubo `maximo` en la ventana.
"""

import json
import subprocess
import time
from pathlib import Path

import httpx

from pruebas.u3.evidencias import Almacen
from pruebas.u3.recolectores import RegistradorRed, consulta_mongo, evento_http, logs_de_peticion

SITIO = "https://localhost:8080"
API = f"{SITIO}/api/v1"
CUENTAS = {  # cuentas de demostración documentadas en el README (datos ficticios)
    "cliente": ("cliente@correo.cl", "Cliente2026"),
    "otro": ("benjamin.castro@correo.cl", "Clave2026"),
    "admin": ("admin@pokefresh.cl", "Admin2026"),
    "dueno": ("dueno@pokefresh.cl", "Dueno2026"),
    "cocina": ("cocina@pokefresh.cl", "Cocina2026"),
    "despacho": ("despacho@pokefresh.cl", "Despacho2026"),
}
VIEWPORTS = {
    "escritorio": {"viewport": {"width": 1280, "height": 900}},
    "movil": {"viewport": {"width": 390, "height": 812}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True},
}


class LimitadorLogin:
    """Espera cuando ya hubo `maximo` logins dentro de la ventana de `ventana` segundos."""

    def __init__(self, maximo: int = 15, ventana: float = 60.0, reloj=time.monotonic, dormir=time.sleep):
        self.maximo, self.ventana, self.reloj, self.dormir = maximo, ventana, reloj, dormir
        self._marcas: list[float] = []

    def esperar(self) -> None:
        ahora = self.reloj()
        self._marcas = [m for m in self._marcas if ahora - m < self.ventana]
        if len(self._marcas) >= self.maximo:
            self.dormir(self.ventana - (ahora - self._marcas[0]) + 0.5)
            ahora = self.reloj()
            self._marcas = [m for m in self._marcas if ahora - m < self.ventana]
        self._marcas.append(self.reloj())


class Contexto:
    def __init__(self, sistema: Path, run: str, almacen: Almacen, ca: Path, limitador: LimitadorLogin | None = None):
        self.sistema, self.run, self.almacen, self.ca = Path(sistema), run, almacen, Path(ca)
        self.limitador = limitador or LimitadorLogin()
        self.advertencias: list[str] = []
        self.redes: dict = {}
        self._clientes: dict[str, httpx.Client] = {}
        self._pw = None
        self._navegador = None
        self._contextos: list = []

    # ---------------------------------------------------------------------------------- HTTP
    def api(self, rol: str | None = None, nueva: bool = False) -> httpx.Client:
        """Cliente de la API; con `rol`, ya con sesión iniciada (guardada en caché salvo `nueva=True`)."""
        clave = rol or "anonimo"
        if clave in self._clientes and not nueva:
            return self._clientes[clave]
        cliente = httpx.Client(base_url=API, verify=str(self.ca), headers={"Origin": SITIO}, timeout=20)
        if rol:
            self.limitador.esperar()
            correo, clave_demo = CUENTAS[rol]
            r = cliente.post("/auth/login", json={"email": correo, "clave": clave_demo})
            if r.status_code != 200:
                raise RuntimeError(f"no se pudo iniciar sesión como {rol}: HTTP {r.status_code}")
        if not nueva:
            self._clientes[clave] = cliente
        return cliente

    @staticmethod
    def rid(respuesta) -> str | None:
        return respuesta.headers.get("x-request-id")

    # ---------------------------------------------------------------------------------- navegador
    def _lanzar(self) -> None:
        if self._navegador is None:
            from playwright.sync_api import sync_playwright

            self._pw = sync_playwright().start()
            self._navegador = self._pw.chromium.launch()

    def pagina(self, viewport: str, rol: str | None = None):
        """Página nueva en su propio contexto de navegador (sin cookies compartidas); con `rol`, con sesión por el formulario."""
        self._lanzar()
        contexto = self._navegador.new_context(**VIEWPORTS[viewport], locale="es-CL", ignore_https_errors=True)
        self._contextos.append(contexto)
        pagina = contexto.new_page()
        self.redes[pagina] = RegistradorRed(pagina)
        if rol:
            self._ingresar(pagina, rol)
        return pagina

    def red(self, pagina) -> RegistradorRed:
        return self.redes[pagina]

    def _ingresar(self, pagina, rol: str) -> None:
        self.limitador.esperar()
        correo, clave = CUENTAS[rol]
        pagina.goto(f"{SITIO}/#/ingresar")
        pagina.fill('input[name="email"]', correo)
        pagina.fill('input[name="clave"]', clave)
        pagina.click('form button[type="submit"]')
        pagina.wait_for_function("() => !location.hash.startsWith('#/ingresar')", timeout=15000)

    def navegador_info(self) -> dict:
        return {"nombre": "chromium", "version": self._navegador.version if self._navegador else "no usado"}

    # ---------------------------------------------------------------------------------- datos y logs
    def mongo(self, base: str, coleccion: str, filtro: dict, proyeccion: dict | None = None, limite: int = 5) -> list[dict]:
        return consulta_mongo(self.sistema, base, coleccion, filtro, proyeccion, limite)

    def logs(self, rid: str) -> dict[str, list[str]]:
        return logs_de_peticion(self.sistema, rid)

    # ---------------------------------------------------------------------------------- evidencias
    def ev_captura(self, pagina, p: str, nombre: str, completa: bool = False, rid: str | None = None) -> str:
        return self.almacen.guardar_bytes(p, "captura", nombre, pagina.screenshot(full_page=completa), rid=rid)

    def ev_solicitud(self, p: str, nombre: str, evento: dict, descripcion: str = "") -> str:
        """Guarda una solicitud/respuesta observada (el evento ya viene sanitizado por el registrador)."""
        return self.almacen.guardar_texto(p, "solicitud", nombre, json.dumps(evento, ensure_ascii=False, indent=2), rid=evento.get("rid"), descripcion=descripcion)

    def ev_http(self, p: str, nombre: str, resp, cuerpo: dict | None = None, descripcion: str = "") -> str:
        """Guarda una llamada hecha con httpx (cabeceras sanitizadas, token de pago enmascarado)."""
        evento = evento_http(resp, cuerpo)
        return self.almacen.guardar_texto(p, "solicitud", nombre, json.dumps(evento, ensure_ascii=False, indent=2), rid=evento["rid"], descripcion=descripcion)

    def firmar(self, cuerpo: bytes) -> str:
        """Firma HMAC-SHA256 de una notificación de pago. El secreto se lee de Vault DENTRO del contenedor de pagos
        (con su propio token) y nunca sale de ahí: solo se devuelve la firma."""
        codigo = "\n".join([
            "import sys, hmac, hashlib, os, httpx",
            "t = open(os.environ['VAULT_TOKEN_ARCHIVO']).read().strip()",
            "r = httpx.get(os.environ['VAULT_ADDR'] + '/v1/secret/data/poke-fresh/pasarela/comercio', headers={'X-Vault-Token': t})",
            "print(hmac.new(r.json()['data']['data']['secreto_firma'].encode(), sys.stdin.buffer.read(), hashlib.sha256).hexdigest())",
        ])
        r = subprocess.run(["docker", "compose", "exec", "-T", "pagos", "python", "-c", codigo], cwd=self.sistema, input=cuerpo, capture_output=True, timeout=60)
        if r.returncode != 0:
            raise RuntimeError(f"no se pudo firmar: {r.stderr.decode(errors='replace').strip()[-200:]}")
        return r.stdout.decode().strip()

    def ev_logs(self, p: str, nombre: str, rid: str) -> str:
        lineas = {s: ls for s, ls in self.logs(rid).items() if ls}
        return self.almacen.guardar_texto(p, "log", nombre, json.dumps(lineas, ensure_ascii=False, indent=2), rid=rid, descripcion="Líneas de log de cada contenedor con este X-Request-Id")

    def ev_mongo(self, p: str, nombre: str, base: str, coleccion: str, filtro: dict, proyeccion: dict | None = None, limite: int = 5, descripcion: str = "") -> list[dict]:
        docs = self.mongo(base, coleccion, filtro, proyeccion, limite)
        self.almacen.guardar_texto(p, "mongo", nombre, json.dumps({"consulta": f"{base}.{coleccion}", "filtro": filtro, "resultado": docs}, ensure_ascii=False, indent=2),
                                   descripcion=descripcion or f"Consulta independiente a {base}.{coleccion}")
        return docs

    # ---------------------------------------------------------------------------------- ciclo de vida
    def olvidar_sesiones(self) -> None:
        for cliente in self._clientes.values():
            cliente.close()
        self._clientes.clear()

    def cerrar(self) -> None:
        self.olvidar_sesiones()
        for contexto in self._contextos:
            try:
                contexto.close()
            except Exception:  # noqa: BLE001
                pass
        if self._navegador:
            self._navegador.close()
        if self._pw:
            self._pw.stop()
