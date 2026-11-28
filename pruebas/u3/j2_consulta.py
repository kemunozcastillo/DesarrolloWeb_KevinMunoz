"""Recorrido crítico J2: consulta de pedidos, permisos y GraphQL (gateway, auth, graphql, pedidos, pagos, inventario). Pruebas P07 a P13."""

import hashlib
import json

from pruebas.u3 import entorno
from pruebas.u3.auxiliares import ITEMS_BOWL, JS_DESBORDE, TOTAL_BOWL, Comprobaciones, crear_pedido_api, crear_y_pagar
from pruebas.u3.contexto import SITIO
from pruebas.u3.nucleo import Observacion

CONSULTA_RESUMEN = """query($id: ID!) { resumenPedido(id: $id) {
  pedido { id estado estadoTexto total lineas { descripcion productos { id nombre categoria } } }
  pagos { estado monto } } }"""
CONSULTA_COSTOSA = "{ misPedidos(primeros: 50) { nodos { id lineas { descripcion productos { id nombre categoria disponibleHoy } } } } }"
CONSULTA_GRANDE = "{ misPedidos(primeros: 51) { nodos { id } } }"


def _graphql(cliente, consulta: str, variables: dict | None = None):
    return cliente.post("/graphql", json={"query": consulta, "variables": variables or {}})


def _huella(docs: list[dict]) -> str:
    return hashlib.sha256(json.dumps(docs, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _consulta_pedido(ctx, p: str, viewport: str) -> Observacion:
    ok, ev = Comprobaciones(), []
    compra = crear_y_pagar(ctx)
    pedido = compra["id"]
    pagina = ctx.pagina(viewport, "cliente")
    red = ctx.red(pagina)
    pagina.goto(f"{SITIO}/#/orden/{pedido}")
    pagina.wait_for_selector("text=Pagos")
    pagina.wait_for_selector(".orden__pagos li")
    texto = pagina.inner_text("#contenido")
    desborde = pagina.evaluate(JS_DESBORDE)
    ev.append(ctx.ev_captura(pagina, p, "1-pedido", completa=True))
    graphql = red.ultimo("/graphql", "POST")
    if graphql:
        ev.append(ctx.ev_solicitud(p, "resumen-pedido-que-hizo-la-pantalla", graphql))
        ev.append(ctx.ev_logs(p, "resumen-pedido-graphql", graphql["rid"]))
    rest = ctx.api("cliente").get(f"/pedidos/{pedido}")
    ev.append(ctx.ev_http(p, "pedido-rest", rest, {k: rest.json().get(k) for k in ("id", "estado", "total")}))
    gql = _graphql(ctx.api("cliente"), CONSULTA_RESUMEN, {"id": pedido})
    resumen = (gql.json().get("data") or {}).get("resumenPedido") or {}
    ev.append(ctx.ev_http(p, "resumen-pedido-graphql", gql, {"pedido": (resumen.get("pedido") or {}).get("id"), "pagos": resumen.get("pagos")}))
    doc = ctx.ev_mongo(p, "pedido", "pf_pedidos", "pedidos", {"_id": pedido}, {"estado": 1, "total": 1})
    pagos = ctx.ev_mongo(p, "pagos", "pf_pagos", "pagos", {"pedidoId": pedido}, {"estado": 1, "monto": 1})
    ok("la pantalla muestra el identificador del pedido", pedido in texto)
    ok("la pantalla muestra el estado 'Esperando cocina'", "Esperando cocina" in texto)
    ok("la pantalla muestra el pago 'Aprobado'", "Aprobado" in texto)
    ok("la pantalla muestra los productos del bowl (Quinoa, Salmón, Mango)", all(x in texto for x in ("Quinoa", "Salmón", "Mango")))
    ok("REST responde 200 con el mismo estado y total que MongoDB", rest.status_code == 200 and bool(doc) and rest.json().get("estado") == doc[0].get("estado") and rest.json().get("total") == doc[0].get("total") == TOTAL_BOWL)
    cats = {x["categoria"] for x in (resumen.get("pedido") or {}).get("lineas", [{}])[0].get("productos", [])}
    ok("GraphQL combina pedido, pagos y productos (tres subsistemas)", bool(resumen) and bool(resumen.get("pagos")) and {"BASE", "PROTEINA", "SALSA", "TOPPING"} <= cats)
    ok("GraphQL y MongoDB coinciden en el estado y el total del pedido", (resumen.get("pedido") or {}).get("estado") == doc[0].get("estado") and (resumen.get("pedido") or {}).get("total") == doc[0].get("total"))
    ok("GraphQL y MongoDB coinciden en el pago", bool(resumen.get("pagos")) and [x["estado"] for x in resumen["pagos"]] == [x["estado"] for x in pagos] and resumen["pagos"][0]["monto"] == pagos[0]["monto"])
    if viewport == "movil":
        ok("la pantalla del pedido no tiene desborde horizontal", not desborde)
    else:
        nueva = ctx.api("cliente", nueva=True)  # otra sesión (otro login): el pedido es un dato guardado, no de la sesión
        otra = nueva.get(f"/pedidos/{pedido}")
        ev.append(ctx.ev_http(p, "pedido-en-sesion-nueva", otra, {k: otra.json().get(k) for k in ("id", "estado")}))
        ok("en una sesión nueva el pedido sigue ahí con el mismo estado", otra.status_code == 200 and otra.json().get("estado") == "PAGADO")
        nueva.close()
    return ok.observacion(f"pedido {pedido}: pantalla, REST, GraphQL y MongoDB ({doc[0].get('estado') if doc else None}, pagos {[x.get('estado') for x in pagos]}); categorías en GraphQL {sorted(cats)}" + (f"; desborde horizontal {desborde}" if viewport == "movil" else ""), ev)


def p07(ctx) -> Observacion:
    return _consulta_pedido(ctx, "P07", "escritorio")


def p13(ctx) -> Observacion:
    return _consulta_pedido(ctx, "P13", "movil")


def p08(ctx) -> Observacion:
    p = "P08"
    ok, ev = Comprobaciones(), []
    pedido = crear_pedido_api(ctx).json()["id"]
    antes = ctx.ev_mongo(p, "documento-antes", "pf_pedidos", "pedidos", {"_id": pedido}, None, descripcion="Documento completo del pedido antes del intento ajeno")
    ajeno = ctx.api("otro")
    rest = ajeno.get(f"/pedidos/{pedido}")
    ev.append(ctx.ev_http(p, "rest-de-otra-clienta", rest))
    ev.append(ctx.ev_logs(p, "rest-de-otra-clienta", ctx.rid(rest)))
    gql = _graphql(ajeno, CONSULTA_RESUMEN, {"id": pedido})
    ev.append(ctx.ev_http(p, "graphql-de-otra-clienta", gql, gql.json()))
    despues = ctx.ev_mongo(p, "documento-despues", "pf_pedidos", "pedidos", {"_id": pedido}, None)
    logs = ctx.logs(ctx.rid(rest))
    ok("REST responde 404", rest.status_code == 404)
    ok("la respuesta REST no trae datos del pedido", pedido not in rest.text or "no encontr" in rest.text.lower())
    ok("GraphQL devuelve resumenPedido null", (gql.json().get("data") or {}).get("resumenPedido") is None)
    ok("el documento en MongoDB es idéntico (misma huella)", bool(antes) and _huella(antes) == _huella(despues))
    pedidos_log = " ".join(logs.get("pedidos", []))
    ok("el log del backend registra la verificación de identidad (PERMISO) y su respuesta 404 para ese pedido", "PERMISO" in pedidos_log and f"GET /pedidos/{pedido} 404" in pedidos_log)
    return ok.observacion(f"pedido {pedido} de cliente@: REST de otra clienta {rest.status_code}, GraphQL resumenPedido {(gql.json().get('data') or {}).get('resumenPedido')}; huella antes {_huella(antes)[:12]}, después {_huella(despues)[:12]}", ev)


def p09(ctx) -> Observacion:
    p = "P09"
    ok, ev = Comprobaciones(), []
    pedido = crear_pedido_api(ctx).json()["id"]
    anonimo = ctx.api(None)
    r = anonimo.get(f"/pedidos/{pedido}")
    ev.append(ctx.ev_http(p, "rest-sin-sesion", r))
    ev.append(ctx.ev_logs(p, "rest-sin-sesion", ctx.rid(r)))
    g = _graphql(anonimo, CONSULTA_RESUMEN, {"id": pedido})
    ev.append(ctx.ev_http(p, "graphql-sin-sesion", g))
    pagina = ctx.pagina("escritorio")
    pagina.goto(f"{SITIO}/#/orden/{pedido}")
    pagina.wait_for_function("() => location.hash.startsWith('#/ingresar')", timeout=15000)
    ev.append(ctx.ev_captura(pagina, p, "1-redirige-a-ingreso"))
    logs = ctx.logs(ctx.rid(r))
    gateway = " ".join(logs.get("gateway", []))
    ok("REST sin sesión responde 401 SIN_SESION", r.status_code == 401 and r.json().get("codigo") == "SIN_SESION")
    ok("GraphQL sin sesión responde 401", g.status_code == 401)
    ok("la interfaz lleva a la pantalla de ingreso", "#/ingresar" in pagina.url)
    ok("el log del gateway muestra la denegación y que no se reenvió", "DENEGADO" in gateway and "no se reenvía" in gateway)
    ok("ningún backend recibió la petición (sin líneas de pedidos con ese X-Request-Id)", not logs.get("pedidos"))
    return ok.observacion(f"REST {r.status_code} {r.json().get('codigo')}, GraphQL {g.status_code}, la interfaz terminó en {pagina.url.split('#')[1]}; líneas del gateway: {len(logs.get('gateway', []))}", ev)


def p10(ctx) -> Observacion:
    p = "P10"
    ok, ev = Comprobaciones(), []
    pagina = ctx.pagina("escritorio", "cliente")
    pagina.goto(f"{SITIO}/#/arma-tu-bowl")
    pagina.wait_for_selector("button.opcion")
    ev.append(ctx.ev_captura(pagina, p, "1-sesion-activa"))
    entorno.reiniciar_servicio(ctx.sistema, "auth")  # las sesiones viven en la memoria del Auth Service
    with pagina.expect_response(lambda r: "/api/v1/pedidos" in r.url and r.status == 401, timeout=20000) as info:
        pagina.evaluate("() => { location.hash = '#/mis-pedidos'; }")  # la siguiente acción del cliente
    respuesta = info.value
    cuerpo = {"estado": respuesta.status, "cuerpo": respuesta.json()}
    ev.append(ctx.almacen.guardar_texto(p, "solicitud", "respuesta-observada", json.dumps(cuerpo, ensure_ascii=False, indent=2), rid=respuesta.headers.get("x-request-id"), descripcion="Respuesta de la API a la primera petición hecha con la sesión vencida"))
    if respuesta.headers.get("x-request-id"):
        ev.append(ctx.ev_logs(p, "peticion-con-sesion-vencida", respuesta.headers["x-request-id"]))
    pagina.wait_for_function("() => location.hash.startsWith('#/ingresar')", timeout=15000)
    pagina.wait_for_selector("text=Ingresa de nuevo", timeout=15000)
    ev.append(ctx.ev_captura(pagina, p, "2-vuelve-a-ingreso-con-mensaje"))
    texto = pagina.inner_text("#contenido")
    ctx.olvidar_sesiones()
    ok("la API responde 401 SESION_EXPIRADA", cuerpo["estado"] == 401 and (cuerpo["cuerpo"] or {}).get("codigo") == "SESION_EXPIRADA")
    ok("la interfaz vuelve a la pantalla de ingreso", "#/ingresar" in pagina.url)
    ok("la interfaz muestra el mensaje de sesión cerrada", "Ingresa de nuevo" in texto)
    ok("no se muestran datos de pedidos", "Pedido PF-" not in texto)
    return ok.observacion(f"tras reiniciar auth: API {cuerpo['estado']} {(cuerpo['cuerpo'] or {}).get('codigo')}; la interfaz terminó en {pagina.url.split('#')[1]} con el mensaje de sesión cerrada", ev)


def p11(ctx) -> Observacion:
    p = "P11"
    ok, ev = Comprobaciones(), []
    cliente = ctx.api("cliente")
    a = _graphql(cliente, CONSULTA_COSTOSA)
    b = _graphql(cliente, CONSULTA_GRANDE)
    ev.append(ctx.ev_http(p, "consulta-costosa", a, a.json()))
    ev.append(ctx.ev_http(p, "pagina-de-51", b, b.json()))
    ev.append(ctx.ev_logs(p, "consulta-costosa", ctx.rid(a)))
    ja, jb = a.json(), b.json()
    ok("la consulta costosa se rechaza con el mensaje de costo ('cuesta … máximo permitido')", "cuesta" in ja["errors"][0]["message"] and "máximo" in ja["errors"][0]["message"])
    ok("se rechaza en la validación, antes de ejecutar (GRAPHQL_VALIDATION_FAILED)", ja["errors"][0]["extensions"]["code"] == "GRAPHQL_VALIDATION_FAILED")
    ok("la consulta costosa no devuelve datos", not ja.get("data"))
    ok("pedir 51 por página responde BAD_USER_INPUT", jb["errors"][0]["extensions"]["code"] == "BAD_USER_INPUT")
    ok("pedir 51 por página no devuelve datos", not (jb.get("data") or {}).get("misPedidos"))
    return ok.observacion(f"costo: «{ja['errors'][0]['message']}»; página de 51: {jb['errors'][0]['extensions']['code']}", ev)


def p12(ctx) -> Observacion:
    p = "P12"
    ok, ev = Comprobaciones(), []
    compra = crear_y_pagar(ctx)
    pedido = compra["id"]
    cliente = ctx.api("cliente")
    with entorno.detener_servicio(ctx.sistema, "pagos"):
        g = _graphql(cliente, CONSULTA_RESUMEN, {"id": pedido})
        ev.append(ctx.ev_http(p, "graphql-con-pagos-detenido", g, g.json()))
        ev.append(ctx.ev_logs(p, "graphql-con-pagos-detenido", ctx.rid(g)))
        pagina = ctx.pagina("escritorio", "cliente")
        pagina.goto(f"{SITIO}/#/orden/{pedido}")
        pagina.wait_for_selector("text=No pudimos consultar los pagos en este momento.", timeout=20000)
        ev.append(ctx.ev_captura(pagina, p, "1-pantalla-con-pagos-caido", completa=True))
        texto = pagina.inner_text("#contenido")
    j = g.json()
    resumen = (j.get("data") or {}).get("resumenPedido") or {}
    ok("el pedido llega aunque pagos no responda", (resumen.get("pedido") or {}).get("id") == pedido)
    ok("pagos viene null y hay un error parcial", resumen.get("pagos") is None and bool(j.get("errors")))
    ok("la pantalla avisa 'No pudimos consultar los pagos en este momento.'", "No pudimos consultar los pagos en este momento." in texto)
    ok("la pantalla no inventa pagos (no dice 'Aprobado')", "Aprobado" not in texto)
    logs_caida = ctx.logs(ctx.rid(g))
    ok("el log muestra que pedidos e inventario atendieron la consulta y que pagos no registró ninguna línea", bool(logs_caida.get("pedidos")) and bool(logs_caida.get("inventario")) and not logs_caida.get("pagos"))
    pagos_db = ctx.ev_mongo(p, "pagos", "pf_pagos", "pagos", {"pedidoId": pedido}, {"estado": 1, "monto": 1}, descripcion="El pago existe en la base aunque el servicio estuvo detenido: el null era indisponibilidad, no falta de datos")
    ok("MongoDB: el pago del pedido existe y está APROBADO (el null fue indisponibilidad, no datos faltantes)", len(pagos_db) == 1 and pagos_db[0].get("estado") == "APROBADO")
    despues = _graphql(cliente, CONSULTA_RESUMEN, {"id": pedido})
    ev.append(ctx.ev_http(p, "graphql-tras-restaurar-pagos", despues, despues.json()))
    pagos = ((despues.json().get("data") or {}).get("resumenPedido") or {}).get("pagos")
    ok("al restaurar pagos, la consulta vuelve a traer el pago aprobado", bool(pagos) and pagos[0]["estado"] == "APROBADO")
    return ok.observacion(f"pedido {pedido}: con pagos detenido, pagos={resumen.get('pagos')} y {len(j.get('errors') or [])} error(es) parcial(es); tras restaurar, pagos {[x['estado'] for x in pagos or []]}", ev)


FUNCIONES_J2 = {"P07": p07, "P08": p08, "P09": p09, "P10": p10, "P11": p11, "P12": p12, "P13": p13}
