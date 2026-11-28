"""Controles de regresión: las suites y los casos de la Unidad 2 que ya existían, ejecutados dentro de la corrida.

Cada suite (pytest de servicios, npm test de gateway, auth-service y graphql-gateway) es un control, y cada caso de
`pruebas/e2e/casos.py` es otro. Van al final de la corrida porque el caso 7.11 bloquea la cuenta del dueño unos 5 minutos.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SUITES = (
    ("pytest servicios", ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"], "servicios"),
    ("npm test gateway", ["npm", "test"], "gateway"),
    ("npm test auth-service", ["npm", "test"], "auth-service"),
    ("npm test graphql-gateway", ["npm", "test"], "graphql-gateway"),
)


def estado_de_suite(codigo: int | None, salida: str) -> str:
    """`bloqueada` si la suite no pudo ejecutarse (sin herramienta, sin tiempo); nunca se aprueba por omisión."""
    if codigo is None:
        return "bloqueada"
    return "aprobada" if codigo == 0 else "fallida"


def parsear_casos(ruta_json: Path) -> list[dict]:
    datos = json.loads(Path(ruta_json).read_text(encoding="utf-8"))
    return [{"origen": f"caso {r['caso']}", "titulo": r["nombre"], "estado": "aprobada" if r["ok"] else "fallida", "detalle": r["obtenido"]} for r in datos["resultados"]]


def asignar_ids(controles: list[dict]) -> list[dict]:
    """C01, C02… en el orden recibido (el orden de ejecución es fijo, así que los IDs son estables entre corridas)."""
    return [{"c": f"C{i:02d}", **c} for i, c in enumerate(controles, start=1)]


def _resumen(salida: str) -> str:
    node = {m.group(1): m.group(2) for m in re.finditer(r"^(?:\S+[ \t]+)?(tests|pass|fail)[ \t]+(\d+)[ \t]*$", salida, re.M)}
    if "tests" in node:
        return f"tests {node['tests']}, pass {node.get('pass', '0')}, fail {node.get('fail', '0')}"
    lineas = [l.strip() for l in salida.splitlines() if re.search(r"(passed|failed|error)", l, re.I)]
    return (lineas[-1] if lineas else salida.strip()[-120:]) or "sin salida"


def _ejecutar(cmd: list[str], cwd: Path, timeout: int) -> tuple[int | None, str]:
    exe = shutil.which(cmd[0])
    if exe is None:
        return None, f"no se encontró {cmd[0]}"
    try:
        r = subprocess.run([exe, *cmd[1:]], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    except subprocess.TimeoutExpired:
        return None, f"superó el tiempo máximo de {timeout} s"
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def correr_regresion(sistema: Path, almacen) -> list[dict]:
    sistema = Path(sistema)
    controles: list[dict] = []
    for nombre, cmd, carpeta in SUITES:
        codigo, salida = _ejecutar(cmd if cmd[0] != "python" else [sys.executable, *cmd[1:]], sistema / carpeta, 900)
        estado = estado_de_suite(codigo, salida)
        resumen = _resumen(salida) if codigo is not None else salida
        eid = almacen.guardar_texto("REG", "log", nombre.replace(" ", "-"), f"$ {' '.join(cmd)}  (en {carpeta}/)\nsalida: código {codigo}\n\n{salida[-4000:]}", descripcion=f"Salida de la suite: {nombre}")
        controles.append({"origen": nombre, "titulo": f"Suite {nombre}", "estado": estado, "detalle": resumen, "evidencias": [eid]})

    carpeta_casos = Path(almacen.carpeta) / "casos"
    carpeta_casos.mkdir(parents=True, exist_ok=True)
    codigo, salida = _ejecutar([sys.executable, "pruebas/e2e/casos.py", "--docker", "--ca", str(sistema / "ca.pem"), "--salida", str(carpeta_casos)], sistema, 1500)
    ruta = carpeta_casos / "e2e-resultados.json"
    if ruta.exists():
        casos = parsear_casos(ruta)
        eid = almacen.guardar_texto("REG", "log", "casos-e2e", ruta.read_text(encoding="utf-8"), descripcion="Resultado detallado de los casos de punta a punta de la Unidad 2")
        for c in casos:
            c["evidencias"] = [eid]
        controles.extend(casos)
    else:
        controles.append({"origen": "casos e2e", "titulo": "Casos de punta a punta", "estado": "bloqueada", "detalle": f"no produjeron resultados: {_resumen(salida)}", "evidencias": []})
    return asignar_ids(controles)
