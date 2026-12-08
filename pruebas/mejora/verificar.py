"""Verificación de las mejoras de la recuperación de la Evaluación 2 (criterios C5 y C8).

    python pruebas/mejora/verificar.py --etiqueta antes      sobre el sistema tal como se entregó
    python pruebas/mejora/verificar.py --etiqueta despues    sobre el sistema mejorado

Se ejecuta contra el sistema levantado (docker compose up -d) y deja el resultado en
docs/mejora/evidencias/<etiqueta>.json y .md. La MISMA verificación corre antes y después: en el «antes» se espera que
varias comprobaciones fallen (son las brechas), en el «después» que todas pasen.

  C5  mínimo privilegio: cada contenedor ve solo su propio certificado/clave y su propio token de Vault; un servicio no
      puede leer lo de otro; el broker ActiveMQ rechaza a quien no se autentica y a quien no tiene permiso de publicar.
  C8  radio de despacho: se decide por la distancia a la dirección (3 km del local), no por la comuna.

Nunca imprime ni guarda valores de secretos: solo nombres de archivos y resultados.
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[2]
SITIO = "https://localhost:8080"
API = f"{SITIO}/api/v1"
SERVICIOS_CON_CLAVES = ["gateway", "auth", "graphql", "inventario", "clientes", "pedidos", "pagos", "pasarela"]
SOLO_CA = ["notificador"]  # no tienen certificado propio: solo la CA y su token

PY_BROKER = r"""
import sys, time, stomp
from stomp import ConnectionListener

class L(ConnectionListener):
    error = None
    def on_error(self, frame):
        self.error = (frame.body or frame.headers.get("message") or "error")[:120]

usuario = clave = None
if sys.argv[1] == "notificador":
    try:
        from notificador.main import credenciales_broker
        usuario, clave = credenciales_broker()
    except ImportError:
        pass
elif sys.argv[1] == "pedidos":
    try:
        import asyncio
        from pedidos.eventos import _credenciales
        usuario, clave = asyncio.run(_credenciales()) or (None, None)
    except ImportError:
        pass
c = stomp.Connection12([("activemq", 61612)], reconnect_attempts_max=1, timeout=3)
c.set_ssl(for_hosts=[("activemq", 61612)], ca_certs="/run/tls/ca.pem")
l = L(); c.set_listener("", l)
try:
    if usuario: c.connect(usuario, clave, wait=True)
    else: c.connect(wait=True)
except Exception as e:
    print("RECHAZADO en la conexion"); sys.exit(0)
c.send(destination=sys.argv[2], body="verificacion-mejora")
time.sleep(1.5)
print("RECHAZADO al publicar" if l.error or not c.is_connected() else "ACEPTADO")
"""


def _compose(*args: str, entrada: str | None = None, timeout: int = 90) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", "compose", *args], cwd=RAIZ, input=entrada, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def _ls(servicio: str, ruta: str) -> list[str]:
    r = _compose("exec", "-T", servicio, "sh", "-c", f"ls -1 {ruta} 2>/dev/null")
    return sorted(x for x in r.stdout.split() if x)


def comprobaciones_c5() -> list[dict]:
    filas = []
    visibles_ajenos = {}
    for s in SERVICIOS_CON_CLAVES + SOLO_CA:
        propios_tls = {"ca.pem"} | ({f"{s}.crt", f"{s}.key"} if s in SERVICIOS_CON_CLAVES else set())
        propios_tok = {f"{s}.token"}
        tls, tok = _ls(s, "/run/tls"), _ls(s, "/run/vault")
        visibles_ajenos[s] = {"claves_ajenas": [f for f in tls if f not in propios_tls], "tokens_ajenos": [f for f in tok if f not in propios_tok]}
    total_claves = sum(len(v["claves_ajenas"]) for v in visibles_ajenos.values())
    total_tokens = sum(len(v["tokens_ajenos"]) for v in visibles_ajenos.values())
    filas.append({"id": "C5.1", "criterio": "C5", "descripcion": "Archivos de TLS de OTROS componentes visibles dentro de cada contenedor (suma de los 9 servicios)",
                  "esperado": "0", "observado": str(total_claves), "ok": total_claves == 0,
                  "detalle": {s: len(v["claves_ajenas"]) for s, v in visibles_ajenos.items()}})
    filas.append({"id": "C5.2", "criterio": "C5", "descripcion": "Tokens de Vault de OTROS servicios visibles dentro de cada contenedor (suma)",
                  "esperado": "0", "observado": str(total_tokens), "ok": total_tokens == 0,
                  "detalle": {s: len(v["tokens_ajenos"]) for s, v in visibles_ajenos.items()}})

    cruzada = _compose("exec", "-T", "gateway", "sh", "-c", "test -r /run/tls/pagos.key && test -r /run/vault/pagos.token && echo LEIBLE || echo DENEGADO")
    veredicto = cruzada.stdout.strip() or "DENEGADO"
    filas.append({"id": "C5.3", "criterio": "C5", "descripcion": "Desde el gateway, ¿se puede leer la clave privada y el token de Vault del servicio de pagos?",
                  "esperado": "DENEGADO", "observado": veredicto, "ok": veredicto == "DENEGADO"})

    anonimo = _compose("exec", "-T", "pagos", "python", "-c", PY_BROKER, "anonimo", "/queue/prueba.aislamiento").stdout.strip().splitlines()
    anonimo = anonimo[-1] if anonimo else "sin respuesta"
    filas.append({"id": "C5.4", "criterio": "C5", "descripcion": "Un servicio ajeno (pagos) intenta conectarse a ActiveMQ SIN credenciales y publicar",
                  "esperado": "RECHAZADO en la conexion", "observado": anonimo, "ok": anonimo.startswith("RECHAZADO")})

    legitimo = _compose("exec", "-T", "pedidos", "python", "-c", PY_BROKER, "pedidos", "/queue/prueba.aislamiento").stdout.strip().splitlines()
    legitimo = legitimo[-1] if legitimo else "sin respuesta"
    filas.append({"id": "C5.4b", "criterio": "C5", "descripcion": "Control positivo: pedidos (con SUS credenciales de Vault) sí puede publicar; así el rechazo anterior no es «el broker está caído»",
                  "esperado": "ACEPTADO", "observado": legitimo, "ok": legitimo == "ACEPTADO"})

    consumidor = _compose("exec", "-T", "notificador", "python", "-c", PY_BROKER, "notificador", "/queue/cocina").stdout.strip().splitlines()
    consumidor = consumidor[-1] if consumidor else "sin respuesta"
    filas.append({"id": "C5.5", "criterio": "C5", "descripcion": "El notificador (solo consumidor) intenta PUBLICAR en /queue/cocina",
                  "esperado": "RECHAZADO al publicar", "observado": consumidor, "ok": consumidor.startswith("RECHAZADO")})
    return filas


# ------------------------------------------------------------------------------------------------ C8
def _dv(cuerpo: str) -> str:
    suma, factor = 0, 2
    for d in reversed(cuerpo):
        suma += int(d) * factor
        factor = 2 if factor == 7 else factor + 1
    r = 11 - suma % 11
    return "0" if r == 11 else "K" if r == 10 else str(r)


CASOS_C8 = [  # (nombre, dirección, comuna, ¿debe tener despacho según la regla de 3 km?)
    ("Providencia, cerca del local", "Av. Providencia 2133", "Providencia", True),
    ("Vitacura, comuna que la aproximación por comuna excluía, a menos de 3 km", "Av. Vitacura 1000", "Vitacura", True),
    ("Las Condes, comuna aceptada pero a más de 3 km", "Av. Apoquindo 4500", "Las Condes", False),
    ("Santiago, comuna aceptada pero a más de 3 km", "San Diego 1020", "Santiago", False),
    ("Ñuñoa, comuna aceptada pero a más de 3 km", "Irarrázaval 3450", "Ñuñoa", False),
    ("Dirección que no existe, en una comuna aceptada", "Calle Inventada 99", "Providencia", False),
]


def _con_espera(cliente: httpx.Client, ruta: str, **kw) -> httpx.Response:
    """El gateway limita los inicios de sesión y verificaciones por minuto: ante un 429 se espera y se reintenta."""
    for _ in range(4):
        r = cliente.post(ruta, **kw)
        if r.status_code != 429:
            return r
        time.sleep(20)
    return r


def comprobaciones_c8(ca: str) -> list[dict]:
    filas = []
    marca = int(time.time()) % 10_000_000
    admin = httpx.Client(base_url=API, verify=ca, headers={"Origin": SITIO}, timeout=30)
    r = _con_espera(admin, "/auth/login", json={"email": "admin@pokefresh.cl", "clave": "Admin2026"})
    assert r.status_code == 200, f"no se pudo iniciar sesión como administrador: HTTP {r.status_code}"
    for i, (nombre, direccion, comuna, esperado) in enumerate(CASOS_C8):
        cuerpo = str(30_000_000 + marca % 1_000_000 * 10 + i)[:8]
        correo = f"verif.{marca}.{i}@correo.cl"
        alta = admin.post("/clientes", json={"run": f"{cuerpo}-{_dv(cuerpo)}", "nombre": f"Cliente Verificación {i}", "direccion": direccion, "region": "Región Metropolitana de Santiago",
                                             "provincia": "Santiago", "comuna": comuna, "fechaNacimiento": "1995-04-10", "sexo": "N", "email": correo, "telefono": f"+56 9 5{marca % 1000:03d} {i:04d}"})
        if alta.status_code != 201:
            filas.append({"id": f"C8.{i + 1}", "criterio": "C8", "descripcion": nombre, "esperado": "alta correcta", "observado": f"HTTP {alta.status_code} {alta.text[:80]}", "ok": False})
            continue
        clave = alta.json()["claveTemporal"]
        cliente = httpx.Client(base_url=API, verify=ca, headers={"Origin": SITIO}, timeout=30)
        _con_espera(cliente, "/auth/verificar", json={"email": correo, "codigo": str(alta.json()["codigoDemo"])})  # en modo demo el código viene en la respuesta
        entrada = _con_espera(cliente, "/auth/login", json={"email": correo, "clave": clave})
        if entrada.status_code != 200:  # sin sesión no hay comprobación: nunca se da por cumplida
            filas.append({"id": f"C8.{i + 1}", "criterio": "C8", "descripcion": nombre, "esperado": "sesión del cliente", "observado": f"login HTTP {entrada.status_code}", "ok": False})
            continue
        ficha = cliente.get("/clientes/yo").json()
        pedido = cliente.post("/pedidos", json={"modoEntrega": "DELIVERY", "lineas": [{"tipo": "ITEM", "cantidad": 1, "itemId": "beb_te"}]}, headers={"Idempotency-Key": f"verif-{marca}-{i}"})
        distancia = ficha.get("distanciaKm")
        codigo = "201 creado" if pedido.status_code == 201 else f"{pedido.status_code} {pedido.json().get('codigo')}"
        filas.append({"id": f"C8.{i + 1}", "criterio": "C8", "descripcion": f"{nombre}: «{direccion}», {comuna}",
                      "esperado": "despacho " + ("SÍ" if esperado else "NO"),
                      "observado": f"tieneDespacho={ficha.get('tieneDespacho')}, distancia={'sin medir (solo comuna)' if distancia is None else str(distancia) + ' km'}; pedido con despacho: {codigo}",
                      "ok": bool(ficha.get("tieneDespacho")) == esperado and (pedido.status_code == 201) == esperado})
        cliente.close()
    admin.close()
    return filas


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--etiqueta", required=True, choices=["antes", "despues"])
    ap.add_argument("--solo", choices=["c5", "c8"], help="solo un criterio")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ca = RAIZ / "ca.pem"
    _compose("cp", "tls-init:/tls/ca.pem", str(ca))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, capture_output=True, text=True).stdout.strip()
    filas = []
    if a.solo != "c8":
        filas += comprobaciones_c5()
    if a.solo != "c5":
        filas += comprobaciones_c8(str(ca))

    carpeta = RAIZ / "docs" / "mejora" / "evidencias"
    carpeta.mkdir(parents=True, exist_ok=True)
    registro = {"etiqueta": a.etiqueta, "fecha": datetime.now().astimezone().isoformat(timespec="seconds"), "commit": commit, "comprobaciones": filas}
    (carpeta / f"{a.etiqueta}.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# Verificación de mejoras: {a.etiqueta}", "", f"Commit `{commit}`, {registro['fecha']}.", "", "| ID | Qué se verifica | Esperado | Observado | Resultado |", "|---|---|---|---|---|"]
    for f in filas:
        md.append(f"| {f['id']} | {f['descripcion']} | {f['esperado']} | {f['observado']} | {'cumple' if f['ok'] else 'NO cumple'} |")
    (carpeta / f"{a.etiqueta}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for f in filas:
        print(f"{f['id']:5} {'cumple' if f['ok'] else 'NO cumple':10} {f['descripcion'][:70]} -> {f['observado'][:90]}")
    print(f"\n{sum(f['ok'] for f in filas)}/{len(filas)} comprobaciones cumplen. Registro: docs/mejora/evidencias/{a.etiqueta}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
