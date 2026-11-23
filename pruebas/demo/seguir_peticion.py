"""
Sigue UNA petición por todos los contenedores usando su X-Request-Id.

    python pruebas/demo/seguir_peticion.py <X-Request-Id>
    python pruebas/demo/seguir_peticion.py <X-Request-Id> --desde 10m

El identificador sale del navegador (Inspeccionar > Red > la petición > Encabezados de respuesta > x-request-id)
o de la respuesta de la API. Para cada contenedor muestra solo las líneas de esa petición:

    2) API Gateway     pidió validación al Auth Service y a Vault, y enrutó la llamada
    3) Auth Service    validó la sesión antes del enrutamiento
    4) Backend         verificó la credencial interna contra el secreto de Vault y decidió si atendía
    5) Persistencia    qué consultó o modificó en MongoDB (las líneas MONGO no llevan el id: se muestran
                       las que ocurrieron mientras el backend atendía esa petición)

Requiere el CLI de docker y el sistema levantado (docker compose up -d), y ejecutarlo desde la carpeta del proyecto.
"""

import argparse
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FECHA = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3})")

parser = argparse.ArgumentParser()
parser.add_argument("id", help="X-Request-Id de la petición")
parser.add_argument("--desde", default="1h", help="hasta cuándo atrás buscar (por defecto 1h)")
args = parser.parse_args()

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def logs(servicio: str) -> list[str]:
    r = subprocess.run(
        ["docker", "compose", "logs", "--no-log-prefix", "--no-color", "--since", args.desde, servicio],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return (r.stdout + r.stderr).splitlines()


def hora(linea: str):
    m = FECHA.match(linea)
    return datetime.strptime(m.group(1).replace(",", "."), "%Y-%m-%d %H:%M:%S.%f") if m else None


def titulo(texto: str) -> None:
    print(f"\n{'=' * 100}\n{texto}\n{'=' * 100}")


encontrado = False

titulo("2) CONTENEDOR API GATEWAY: pidió validación al Auth Service y a Vault, y enrutó la llamada")
for l in (x for x in logs("gateway") if args.id in x):
    print(l); encontrado = True

titulo("3) CONTENEDOR AUTH SERVICE: validó la sesión antes del enrutamiento")
for l in (x for x in logs("auth") if args.id in x):
    print(l); encontrado = True

titulo("4) CONTENEDOR BACKEND: verificó la credencial interna contra Vault y facilitó o impidió la llamada")
ventanas = []  # (servicio, inicio, fin) de cada backend que atendió la petición
for servicio in ("pedidos", "inventario", "clientes", "pagos"):
    lineas = logs(servicio)
    propias = [l for l in lineas if args.id in l]
    if not propias:
        continue
    encontrado = True
    print(f"--- {servicio}")
    for l in propias:
        print(l)
    horas = [h for h in map(hora, propias) if h]
    if horas:
        ventanas.append((servicio, lineas, min(horas), max(horas)))

titulo("5) CONTENEDOR PERSISTENCIA: qué consultó o modificó el backend en MongoDB durante esa petición")
hubo = False
for servicio, lineas, ini, fin in ventanas:
    for l in lineas:
        h = hora(l)
        if h and " MONGO " in l and ini <= h <= fin:
            print(f"{servicio:11}| {l}"); hubo = True
if not hubo:
    print("(ninguna operación de base de datos en esta petición: se rechazó antes de llegar a MongoDB o no la necesitaba)")

if not encontrado:
    print(f"\nNo hay líneas con el id «{args.id}». Revisa que el id sea el de x-request-id y que el sistema esté levantado.")
    sys.exit(1)
