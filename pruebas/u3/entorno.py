"""Entorno reproducible: versión, reinicio controlado, espera de salud y gestores de fallo con restauración.

Los gestores de fallo (detener un servicio, desconectar Vault, reiniciar otro) restauran SIEMPRE en `finally`;
`restablecer_fallos_pendientes` arregla lo que haya quedado a medias si el arnés murió en medio de una prueba.
"""

import json
import subprocess
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import httpx

# Servicios de un solo uso: terminan solos y no deben tocarse.
UN_SOLO_USO = ("semilla", "tls-init", "vault-init")
# Servicios que Docker no marca como "healthy" (no tienen verificación de salud).
SIN_SALUD = ("activemq", "notificador", "vault")
URL_SALUD = "https://localhost:8080/api/salud"


def _run(sistema: Path, *cmd: str, check: bool = True, timeout: int = 600) -> str:
    r = subprocess.run(list(cmd), cwd=sistema, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} falló: {(r.stderr or r.stdout).strip()[-300:]}")
    return r.stdout


def info_version(sistema: Path) -> dict:
    commit = _run(sistema, "git", "rev-parse", "HEAD").strip()
    rama = _run(sistema, "git", "rev-parse", "--abbrev-ref", "HEAD").strip()
    sucio = bool(_run(sistema, "git", "status", "--porcelain").strip())
    etiqueta = _run(sistema, "git", "describe", "--tags", "--exact-match", "HEAD", check=False).strip() or None
    return {
        "commit": commit, "commit_corto": commit[:7], "rama": rama, "sucio": sucio, "etiqueta": etiqueta,
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
    }


def problemas_servicios(texto_ps: str) -> list[str]:
    """Líneas 'servicio estado' (docker compose ps) -> lista de problemas. Pura."""
    problemas = []
    for linea in texto_ps.strip().splitlines():
        servicio, _, estado = linea.partition(" ")
        if servicio in UN_SOLO_USO:
            continue
        arrancando = "health: starting" in estado
        if not estado.startswith("Up") or "Restarting" in estado or "unhealthy" in estado or arrancando:
            problemas.append(f"{servicio}: {estado.strip()}")
        elif servicio not in SIN_SALUD and "(healthy)" not in estado:
            problemas.append(f"{servicio}: {estado.strip()}")
    return problemas


def _estado_ps(sistema: Path) -> str:
    return _run(sistema, "docker", "compose", "ps", "-a", "--format", "{{.Service}} {{.Status}}", check=False)


def esperar_sano(sistema: Path, timeout: int = 240) -> None:
    """Espera a que todos los servicios estén sanos y /api/salud responda 200; si no, TimeoutError con el detalle."""
    limite = time.monotonic() + timeout
    problemas: list[str] = ["sin consultar"]
    while time.monotonic() < limite:
        problemas = problemas_servicios(_estado_ps(sistema))
        if not problemas:
            try:
                if httpx.get(URL_SALUD, verify=False, timeout=5).status_code == 200:
                    return
                problemas = ["/api/salud no responde 200"]
            except httpx.HTTPError as error:
                problemas = [f"/api/salud: {error.__class__.__name__}"]
        time.sleep(5)
    raise TimeoutError("el sistema no quedó sano a tiempo: " + "; ".join(problemas))


def _responde_como_gateway(url: str) -> str | None:
    """None si responde como el gateway; si no, el motivo."""
    try:
        r = httpx.get(url, verify=False, timeout=5)
    except httpx.HTTPError as error:
        return f"sin respuesta ({error.__class__.__name__})"
    return None if r.status_code == 200 and "gateway" in r.text else "no responde como el gateway"


def precondiciones(sistema: Path) -> list[str]:
    """Problemas que impiden ejecutar. Lista vacía = se puede ejecutar."""
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        return ["Docker no responde (¿está abierto Docker Desktop?)"]
    problemas = problemas_servicios(_estado_ps(sistema))
    motivo = _responde_como_gateway(URL_SALUD)
    return problemas + ([f"localhost:8080 {motivo}"] if motivo else [])


def advertencias() -> list[str]:
    """Condiciones del entorno que no bloquean pero deben declararse en el informe."""
    motivo = _responde_como_gateway(URL_SALUD.replace("localhost", "127.0.0.1"))
    if motivo:
        return [f"127.0.0.1:8080 (IPv4) {motivo}: otro programa puede ocupar ese puerto; las pruebas usan localhost, que resuelve a IPv6"]
    return []


def reiniciar(sistema: Path) -> None:
    """Estado inicial controlado: sin datos previos e imágenes construidas desde el código del sistema bajo prueba
    (las imágenes se llaman igual en cualquier copia del proyecto: sin --build se reutilizarían las de otra versión)."""
    _run(sistema, "docker", "compose", "down", "-v")
    _run(sistema, "docker", "compose", "up", "-d", "--build")
    esperar_sano(sistema)


def parsear_imagenes(texto: str) -> dict[str, str]:
    """Salida JSON de `docker compose images` -> {imagen: id corto}. Pura."""
    if not texto.strip():
        return {}
    return {x["Repository"]: x["ID"].removeprefix("sha256:")[:12] for x in json.loads(texto)}


def imagenes(sistema: Path) -> dict[str, str]:
    return parsear_imagenes(_run(sistema, "docker", "compose", "images", "--format", "json", check=False))


def reiniciar_servicio(sistema: Path, nombre: str) -> None:
    _run(sistema, "docker", "compose", "restart", nombre)
    esperar_sano(sistema)


@contextmanager
def detener_servicio(sistema: Path, nombre: str):
    _run(sistema, "docker", "compose", "stop", nombre)
    try:
        yield
    finally:
        _run(sistema, "docker", "compose", "start", nombre)
        esperar_sano(sistema)


def _vault_y_red(sistema: Path) -> tuple[str, str]:
    contenedor = _run(sistema, "docker", "compose", "ps", "-q", "vault").strip()
    redes = json.loads(_run(sistema, "docker", "inspect", "-f", "{{json .NetworkSettings.Networks}}", contenedor))
    red = next((n for n in redes if n.endswith("_privada")), None)
    return contenedor, red


@contextmanager
def desconectar_vault(sistema: Path):
    contenedor, red = _vault_y_red(sistema)
    if red is None:
        raise RuntimeError("Vault no está conectado a la red privada: no se puede simular su caída")
    _run(sistema, "docker", "network", "disconnect", red, contenedor)
    try:
        yield
    finally:
        _run(sistema, "docker", "network", "connect", "--alias", "vault", red, contenedor)
        esperar_sano(sistema)


def restablecer_fallos_pendientes(sistema: Path) -> list[str]:
    """Si un arranque anterior murió con un servicio detenido o Vault desconectado, lo restaura. Devuelve lo que hizo."""
    hecho = []
    for linea in _estado_ps(sistema).strip().splitlines():
        servicio, _, estado = linea.partition(" ")
        if servicio not in UN_SOLO_USO and estado.startswith(("Exited", "Created")):
            _run(sistema, "docker", "compose", "start", servicio)
            hecho.append(f"{servicio} estaba detenido: se inició")
    contenedor, red = _vault_y_red(sistema)
    if contenedor and red is None:
        # El nombre de la red privada se toma de otro contenedor del mismo proyecto (auth está solo en ella).
        auth = _run(sistema, "docker", "compose", "ps", "-q", "auth").strip()
        redes = json.loads(_run(sistema, "docker", "inspect", "-f", "{{json .NetworkSettings.Networks}}", auth)) if auth else {}
        privada = next((n for n in redes if n.endswith("_privada")), None)
        if privada is None:
            raise RuntimeError("Vault está fuera de la red privada y no se pudo determinar su nombre para reconectarlo")
        _run(sistema, "docker", "network", "connect", "--alias", "vault", privada, contenedor)
        hecho.append(f"Vault estaba fuera de la red privada ({privada}): se reconectó con el alias vault")
    if hecho:
        esperar_sano(sistema)
    return hecho


def exportar_ca(sistema: Path) -> Path:
    """Copia la CA de prueba (se regenera con cada `down -v`) para que httpx verifique el certificado del gateway."""
    destino = Path(sistema) / "ca.pem"
    _run(sistema, "docker", "compose", "cp", "tls-init:/tls/ca.pem", str(destino))
    return destino
