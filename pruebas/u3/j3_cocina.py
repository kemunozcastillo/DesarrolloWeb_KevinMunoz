"""Recorrido crítico J3: cocina, despacho y dependencia de Vault (gateway, pedidos, inventario, Vault). Pruebas P14 a P16."""

import re
import time

from pruebas.u3 import entorno
from pruebas.u3.auxiliares import Comprobaciones, crear_y_pagar
from pruebas.u3.contexto import SITIO
from pruebas.u3.nucleo import Observacion


def _estado(ctx, p: str, nombre: str, pedido: str) -> dict:
    docs = ctx.ev_mongo(p, nombre, "pf_pedidos", "pedidos", {"_id": pedido}, {"estado": 1, "chofer": 1, "historial": 1})
    return docs[0] if docs else {}


def p14(ctx) -> Observacion:
    p = "P14"
    ok, ev = Comprobaciones(), []
    compra = crear_y_pagar(ctx, modo="DELIVERY")
    pedido = compra["id"]
    sel = f'[data-pedido="{pedido}"]'

    cocina = ctx.pagina("escritorio", "cocina")
    red_c = ctx.red(cocina)
    cocina.goto(f"{SITIO}/#/admin/cocina")
    cocina.wait_for_selector(f"{sel} [data-accion=aceptar]")
    ev.append(ctx.ev_captura(cocina, p, "1-cocina-pedido-nuevo"))
    cocina.click(f"{sel} [data-accion=aceptar]")
    cocina.wait_for_selector(f"{sel} [data-accion=terminar]")
    aceptar = red_c.ultimo("/aceptar", "POST")
    ev.append(ctx.ev_solicitud(p, "cocina-acepta", aceptar))
    ev.append(ctx.ev_logs(p, "cocina-acepta", aceptar["rid"]))
    ev.append(ctx.ev_captura(cocina, p, "2-cocina-en-preparacion"))
    cocina.click(f"{sel} [data-accion=terminar]")
    cocina.wait_for_selector(f"{sel} [data-accion=terminar]", state="detached")
    ev.append(ctx.ev_solicitud(p, "cocina-termina", red_c.ultimo("/terminar", "POST")))
    mitad = _estado(ctx, p, "pedido-listo-para-despacho", pedido)

    despacho = ctx.pagina("escritorio", "despacho")
    red_d = ctx.red(despacho)
    despacho.goto(f"{SITIO}/#/admin/despacho")
    despacho.wait_for_selector(f"{sel} [data-chofer]")
    ev.append(ctx.ev_captura(despacho, p, "3-despacho-pedido-listo"))
    despacho.select_option(f"{sel} [data-chofer]", "Andrea Muñoz")
    despacho.click(f"{sel} [data-accion=despachar]")
    despacho.wait_for_selector(f"{sel} [data-accion=entregar]")
    ev.append(ctx.ev_solicitud(p, "despacho-envia", red_d.ultimo("/despachar", "POST")))
    ev.append(ctx.ev_captura(despacho, p, "4-despacho-en-camino"))
    despacho.click(f"{sel} [data-accion=entregar]")
    despacho.wait_for_selector(sel, state="detached")
    entregar = red_d.ultimo("/entregar", "POST")
    ev.append(ctx.ev_solicitud(p, "despacho-entrega", entregar))
    ev.append(ctx.ev_logs(p, "despacho-entrega", entregar["rid"]))

    final = _estado(ctx, p, "pedido-entregado", pedido)
    pasos = [(h.get("estado"), h.get("actor")) for h in final.get("historial", [])]
    actores = {a for _, a in pasos}
    ok("MongoDB: el historial tiene los pasos en orden hasta ENTREGADO", [e for e, _ in pasos] == ["PENDIENTE_PAGO", "PAGADO", "EN_PREPARACION", "LISTO_DESPACHO", "EN_DESPACHO", "ENTREGADO"])
    ok("MongoDB: tras cocina el pedido quedó LISTO_DESPACHO", mitad.get("estado") == "LISTO_DESPACHO")
    ok("MongoDB: el pedido terminó ENTREGADO", final.get("estado") == "ENTREGADO")
    ok("MongoDB: el chofer asignado es Andrea Muñoz", final.get("chofer") == "Andrea Muñoz")
    ok("el historial registra a cocina y a despacho con nombre y rol, por ejemplo 'Francisca Lagos (Cocina)'", any((a or "").endswith("(Cocina)") for a in actores) and any((a or "").endswith("(Encargado de despacho)") for a in actores))
    ok("ningún actor del historial es un correo", not any("@" in (a or "") for a in actores))
    return ok.observacion(f"pedido {pedido}: historial {pasos}; chofer {final.get('chofer')}; estado final {final.get('estado')}", ev)


def p15(ctx) -> Observacion:
    p = "P15"
    ok, ev = Comprobaciones(), []
    pedido = crear_y_pagar(ctx)["id"]
    antes = _estado(ctx, p, "estado-antes", pedido)
    a = ctx.api("despacho").post(f"/pedidos/{pedido}/aceptar")
    b = ctx.api("cocina").post(f"/pedidos/{pedido}/despachar", json={"chofer": "Luis Contreras"})
    ajeno = crear_y_pagar(ctx, "otro")["id"]  # pedido PAGADO de otra clienta: la cola de cocina sí lo contiene
    c = ctx.api("cliente").get("/pedidos", params={"cola": "cocina"})
    ev.append(ctx.ev_http(p, "despacho-intenta-aceptar", a))
    ev.append(ctx.ev_http(p, "cocina-intenta-despachar", b))
    ev.append(ctx.ev_http(p, "cliente-pide-la-cola-de-cocina", c, {"filas": len(c.json()), "ids": sorted(x.get("id") for x in c.json())} if c.status_code == 200 else None))
    ev.append(ctx.ev_logs(p, "despacho-intenta-aceptar", ctx.rid(a)))
    ev.append(ctx.ev_logs(p, "cocina-intenta-despachar", ctx.rid(b)))
    despues = _estado(ctx, p, "estado-despues", pedido)
    ok("despacho no puede aceptar: 403", a.status_code == 403)
    ok("cocina no puede despachar: 403", b.status_code == 403)
    ok("el log del gateway deja la línea DENEGADO de cada rechazo", all(any("DENEGADO" in linea for linea in ctx.logs(ctx.rid(r)).get("gateway", [])) for r in (a, b)))
    ids = {x.get("id") for x in c.json()} if c.status_code == 200 else set()
    suyos = {d["_id"] for d in ctx.ev_mongo(p, "pedidos-de-la-clienta", "pf_pedidos", "pedidos", {"clienteId": "cli_demo_1"}, {"_id": 1}, limite=1000)}
    ok("el cliente no recibe la cola de cocina: 403 o solo sus propios pedidos", c.status_code == 403 or (c.status_code == 200 and ids <= suyos))
    ok("el pedido de otra clienta no aparece en lo que recibe el cliente", ajeno not in ids)
    cola_de_cocina = {x.get("id") for x in ctx.api("cocina").get("/pedidos").json()}
    ok("control del escenario: la cola de cocina sí contiene el pedido de la otra clienta (la ausencia anterior es filtrado real)", ajeno in cola_de_cocina)
    ok("MongoDB: el estado del pedido no cambió", antes.get("estado") == despues.get("estado") == "PAGADO")
    ok("MongoDB: el historial no ganó pasos", len(antes.get("historial", [])) == len(despues.get("historial", [])))
    return ok.observacion(f"pedido {pedido}: despacho→aceptar {a.status_code}, cocina→despachar {b.status_code}, cliente→cola {c.status_code} ({len(ids)} pedidos, todos suyos: {ids <= suyos}); estado antes {antes.get('estado')}, después {despues.get('estado')}", ev)


def p16(ctx) -> Observacion:
    p = "P16"
    ok, ev = Comprobaciones(), []
    anonimo = ctx.api(None)
    with entorno.desconectar_vault(ctx.sistema):
        time.sleep(31)  # el gateway guarda lo leído de Vault durante 30 s
        r = anonimo.get("/catalogo/items")
        ev.append(ctx.ev_http(p, "catalogo-con-vault-caido", r, r.json() if "json" in r.headers.get("content-type", "") else None))
        ev.append(ctx.ev_logs(p, "catalogo-con-vault-caido", ctx.rid(r)))
        pagina = ctx.pagina("escritorio")
        pagina.goto(f"{SITIO}/#/menu")
        pagina.wait_for_selector("text=Intenta en unos minutos", timeout=20000)
        ev.append(ctx.ev_captura(pagina, p, "1-menu-con-vault-caido"))
        texto = pagina.inner_text("#contenido")
    despues = ctx.api(None, nueva=True).get("/catalogo/items")
    ev.append(ctx.ev_http(p, "catalogo-tras-reconectar-vault", despues, {"productos": len(despues.json()) if despues.status_code == 200 else None}))
    ok("con Vault desconectado, el catálogo responde 503 y no deja pasar", r.status_code == 503)
    ok("el código es SECRETOS_NO_DISPONIBLES", (r.json() or {}).get("codigo") == "SECRETOS_NO_DISPONIBLES")
    ok("la interfaz muestra un mensaje comprensible ('Intenta en unos minutos')", "Intenta en unos minutos" in texto)
    ok("la respuesta de error no expone datos internos (sin rutas, sin trazas)", not re.search(r"Traceback|/app/|vault:8200|token", r.text, re.I))
    ok("al reconectar Vault, el catálogo vuelve a responder 200", despues.status_code == 200)
    return ok.observacion(f"con Vault desconectado: catálogo {r.status_code} {(r.json() or {}).get('codigo')}; tras reconectar: {despues.status_code}", ev)


FUNCIONES_J3 = {"P14": p14, "P15": p15, "P16": p16}
