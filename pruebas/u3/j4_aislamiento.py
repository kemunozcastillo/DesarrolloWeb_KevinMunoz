"""Recorrido J4: mínimo privilegio en montajes y broker (mejora C5). Prueba P18.

Solo lee: lista NOMBRES de archivo dentro de los contenedores (nunca su contenido), comprueba con `test -r` si algo es legible,
prueba el broker con un mensaje a una cola propia sin consumidor y mira el log del notificador tras una compra pagada.
"""

import json
import re
import time

from pruebas.mejora.verificar import PY_BROKER, SERVICIOS_CON_CLAVES, SOLO_CA
from pruebas.u3 import entorno
from pruebas.u3.auxiliares import Comprobaciones, crear_y_pagar
from pruebas.u3.nucleo import Observacion


def _compose(ctx, *args: str) -> str:
    return entorno._run(ctx.sistema, "docker", "compose", *args, check=False, timeout=120)


def _nombres(ctx, servicio: str, ruta: str) -> list[str]:
    return sorted(x for x in _compose(ctx, "exec", "-T", servicio, "sh", "-c", f"ls -1 {ruta} 2>/dev/null").split() if x)


def _ultima_linea(texto: str) -> str:
    lineas = [l.strip() for l in texto.strip().splitlines() if l.strip()]
    return lineas[-1] if lineas else "sin respuesta"


def p18(ctx) -> Observacion:
    p = "P18"
    ok, ev = Comprobaciones(), []

    visibles = {}
    for s in SERVICIOS_CON_CLAVES + SOLO_CA:
        propios_tls = {"ca.pem"} | ({f"{s}.crt", f"{s}.key"} if s in SERVICIOS_CON_CLAVES else set())
        tls, tok = _nombres(ctx, s, "/run/tls"), _nombres(ctx, s, "/run/vault")
        visibles[s] = {"tls": tls, "tokens": tok, "tls_ajenos": [f for f in tls if f not in propios_tls], "tokens_ajenos": [f for f in tok if f != f"{s}.token"]}
    ev.append(ctx.almacen.guardar_texto(p, "log", "archivos-visibles-por-contenedor", json.dumps(visibles, ensure_ascii=False, indent=2),
                                        descripcion="Nombres de archivo (nunca su contenido) que cada contenedor ve en /run/tls y /run/vault"))
    tls_ajenos = sum(len(v["tls_ajenos"]) for v in visibles.values())
    tok_ajenos = sum(len(v["tokens_ajenos"]) for v in visibles.values())

    cruzada = _ultima_linea(_compose(ctx, "exec", "-T", "gateway", "sh", "-c", "test -r /run/tls/pagos.key && test -r /run/vault/pagos.token && echo LEIBLE || echo DENEGADO"))
    anonimo = _ultima_linea(_compose(ctx, "exec", "-T", "pagos", "python", "-c", PY_BROKER, "anonimo", "/queue/prueba.aislamiento"))
    pedidos = _ultima_linea(_compose(ctx, "exec", "-T", "pedidos", "python", "-c", PY_BROKER, "pedidos", "/queue/prueba.aislamiento"))
    notificador = _ultima_linea(_compose(ctx, "exec", "-T", "notificador", "python", "-c", PY_BROKER, "notificador", "/queue/cocina"))
    ev.append(ctx.almacen.guardar_texto(p, "log", "pruebas-del-broker", json.dumps({
        "pagos_sin_credenciales": anonimo, "pedidos_con_sus_credenciales": pedidos, "notificador_publica_en_cocina": notificador,
        "lectura_cruzada_desde_gateway": cruzada}, ensure_ascii=False, indent=2), descripcion="Resultado de cada intento (sin credenciales ni contenido de archivos)"))

    compra = crear_y_pagar(ctx)  # el flujo de compra debe seguir funcionando con el broker autenticado
    consumido, registro = False, ""
    for _ in range(10):
        registro = _compose(ctx, "logs", "--since", "3m", "notificador")
        if re.search(rf"nuevo pedido {compra['id']}\b", registro):
            consumido = True
            break
        time.sleep(1.5)
    lineas = [l for l in registro.splitlines() if compra["id"] in l]
    ev.append(ctx.almacen.guardar_texto(p, "log", "notificador-consume-el-aviso", "\n".join(lineas) or "(sin líneas para ese pedido)", descripcion=f"Líneas del notificador sobre el pedido {compra['id']}"))
    broker_log = [l for l in _compose(ctx, "logs", "--since", "10m", "activemq").splitlines() if re.search(r"not authorized|password is invalid", l)]
    ev.append(ctx.almacen.guardar_texto(p, "log", "broker-rechaza", "\n".join(broker_log[-6:]) or "(el broker no registró rechazos)", descripcion="Rechazos registrados por ActiveMQ (sin credenciales ni mensajes)"))

    ok("ningún contenedor ve certificados o claves de otro componente", tls_ajenos == 0)
    ok("ningún contenedor ve tokens de Vault de otro servicio", tok_ajenos == 0)
    ok("desde el gateway no se puede leer la clave ni el token de pagos", cruzada == "DENEGADO")
    ok("ActiveMQ rechaza la conexión sin credenciales", anonimo.startswith("RECHAZADO"))
    ok("control positivo: pedidos, con sus credenciales de Vault, sí puede publicar (el rechazo no es un broker caído)", pedidos == "ACEPTADO")
    ok("el notificador no puede publicar en /queue/cocina", notificador.startswith("RECHAZADO"))
    ok("tras una compra pagada, el notificador consume el aviso a cocina", consumido)
    return ok.observacion(f"archivos de TLS ajenos visibles {tls_ajenos}, tokens ajenos {tok_ajenos}; lectura cruzada {cruzada}; pagos sin credenciales: {anonimo}; pedidos: {pedidos}; notificador publicando: {notificador}; aviso del pedido {compra['id']} consumido: {consumido}", ev)


FUNCIONES_J4 = {"P18": p18}
