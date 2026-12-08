"""Recorrido crítico J1: compra completa (inventory, orders, clients, payments). Pruebas P01 a P06.

Cada prueba hace la acción, reúne evidencias vinculadas por el X-Request-Id y compara con el esperado de su ficha.
El estado de cada prueba sale de comparar, nunca está fijo.
"""

import json
import random
import re
import time
import uuid

import httpx

from pruebas.u3.auxiliares import BOWL, ITEMS_BOWL, JS_DESBORDE, TOTAL_BOWL, Comprobaciones, crear_pedido_api, crear_y_pagar, iniciar_pago_api, pagar_en_pasarela, stock_de
from pruebas.u3.contexto import API, SITIO
from pruebas.u3.nucleo import Bloqueada, Observacion

PROY_PEDIDO = {"estado": 1, "total": 1, "venta": 1, "boleta": 1, "pago": 1, "historial": 1, "modoEntrega": 1}


def _compra_ui(ctx, p: str, viewport: str) -> Observacion:
    pagina = ctx.pagina(viewport, "cliente")
    red = ctx.red(pagina)
    ok = Comprobaciones()
    ev: list[str] = []
    desbordes: dict[str, bool] = {}

    def desborde(nombre: str) -> None:
        desbordes[nombre] = pagina.evaluate(JS_DESBORDE)

    antes = stock_de(ctx, ITEMS_BOWL, p, "stock-antes")

    pagina.goto(f"{SITIO}/#/arma-tu-bowl")
    pagina.wait_for_selector("button.opcion")
    for item in ITEMS_BOWL:
        pagina.locator(f'button.opcion[data-id="{item}"]').click()
    desborde("armar")
    ev.append(ctx.ev_captura(pagina, p, "1-bowl-armado"))
    pagina.locator("[data-agregar]").click()
    pagina.wait_for_selector(".aviso-flotante__accion")
    pagina.click(".aviso-flotante__accion")
    pagina.wait_for_selector("text=Continuar al pago")
    desborde("carrito")
    ev.append(ctx.ev_captura(pagina, p, "2-carrito"))
    pagina.click("text=Continuar al pago")
    pagina.wait_for_selector("text=Confirmar pedido")
    pagina.check('input[name="modo"][value="RETIRO"]')
    desborde("checkout")
    ev.append(ctx.ev_captura(pagina, p, "3-checkout"))
    pagina.click('form button[type="submit"]')
    pagina.wait_for_url(re.compile(r"#/pago/PF-"))
    pedido = pagina.url.rsplit("/", 1)[1]
    desborde("pago")
    ev.append(ctx.ev_captura(pagina, p, "4-pago"))
    crear = red.ultimo("/pedidos", "POST")
    ev.append(ctx.ev_solicitud(p, "crear-pedido", crear))
    ev.append(ctx.ev_logs(p, "crear-pedido", crear["rid"]))
    pagina.click("[data-pagar]")
    pagina.wait_for_url(re.compile(r"/pagar/"))
    desborde("pasarela")
    ev.append(ctx.ev_captura(pagina, p, "5-pasarela"))
    pagina.click("button.pagar")
    pagina.wait_for_url(re.compile(r"#/orden/PF-"))
    pagina.wait_for_selector("text=Pagos")
    desborde("orden")
    texto = pagina.inner_text("#contenido")
    ev.append(ctx.ev_captura(pagina, p, "6-pedido-pagado", completa=True))
    graphql = red.ultimo("/graphql", "POST")
    if graphql:
        ev.append(ctx.ev_solicitud(p, "resumen-pedido-graphql", graphql))

    api = ctx.api("cliente").get(f"/pedidos/{pedido}")
    ev.append(ctx.ev_http(p, "pedido-por-api", api, {k: api.json().get(k) for k in ("id", "estado", "total")}))
    ped = ctx.ev_mongo(p, "pedido", "pf_pedidos", "pedidos", {"_id": pedido}, PROY_PEDIDO)
    pagos = ctx.ev_mongo(p, "pagos", "pf_pagos", "pagos", {"pedidoId": pedido}, {"estado": 1, "monto": 1})
    reserva = ctx.ev_mongo(p, "reserva", "pf_inventario", "reservas", {"_id": pedido}, {"estado": 1})
    despues = stock_de(ctx, ITEMS_BOWL, p, "stock-despues")

    ok("la pantalla muestra 'Esperando cocina'", "Esperando cocina" in texto)
    ok("la pantalla muestra el pago 'Aprobado'", "Aprobado" in texto)
    ok("la pantalla muestra el total calculado por el servidor ($6.990)", "$6.990" in texto)
    ok("la API informa el pedido PAGADO", api.status_code == 200 and api.json().get("estado") == "PAGADO")
    ok("el total es el que calculó el servidor", api.json().get("total") == TOTAL_BOWL)
    d = ped[0] if ped else {}
    ok("MongoDB: pedido en PAGADO", d.get("estado") == "PAGADO")
    ok("MongoDB: el pedido tiene venta y boleta", bool((d.get("venta") or {}).get("numero")) and bool((d.get("boleta") or {}).get("numero")))
    ok("MongoDB: un único pago y está APROBADO", len(pagos) == 1 and pagos[0].get("estado") == "APROBADO")
    ok("MongoDB: reserva de stock ACTIVA", bool(reserva) and reserva[0].get("estado") == "ACTIVA")
    controlados = [i for i in ITEMS_BOWL if antes.get(i) is not None]  # la salsa no lleva control de stock
    ok("MongoDB: el stock de cada producto con control (4 de 5; la salsa no lo lleva) bajó 1", len(controlados) == 4 and all(despues.get(i) == antes[i] - 1 for i in controlados))
    if viewport == "movil":
        ok("ninguna pantalla del recorrido tiene desborde horizontal", not any(desbordes.values()))

    hechos = f"pedido {pedido}, estado en MongoDB {d.get('estado')}, total {api.json().get('total')}, venta {(d.get('venta') or {}).get('numero')}, boleta {(d.get('boleta') or {}).get('numero')}, pagos {[x.get('estado') for x in pagos]}, stock {antes} -> {despues}"
    if viewport == "movil":
        hechos += f", desborde horizontal por pantalla {desbordes}"
    return ok.observacion(hechos, ev)


def p01(ctx) -> Observacion:
    return _compra_ui(ctx, "P01", "escritorio")


def p02(ctx) -> Observacion:
    return _compra_ui(ctx, "P02", "movil")


def p03(ctx) -> Observacion:
    p = "P03"
    ok, ev = Comprobaciones(), []
    r1 = crear_pedido_api(ctx, extra_linea={"precioUnitario": 1, "subtotal": 1}, extra_pedido={"total": 1})
    ev.append(ctx.ev_http(p, "pedido-con-precio-falso", r1, {k: r1.json().get(k) for k in ("id", "estado", "total")} if r1.status_code == 201 else None))
    ok("el pedido se crea (201)", r1.status_code == 201)
    pedido = r1.json()
    ok(f"el total es el calculado por el servidor ({TOTAL_BOWL}), no el 1 enviado", pedido.get("total") == TOTAL_BOWL)
    r2 = iniciar_pago_api(ctx, pedido["id"], monto=1)
    pago = r2.json()
    ev.append(ctx.ev_http(p, "pago-con-monto-falso", r2, {k: pago.get(k) for k in ("id", "monto", "estado", "urlPago")}))
    ok("el pago se inicia (201)", r2.status_code == 201)
    ok(f"el monto cobrado es el del pedido ({TOTAL_BOWL}), no el 1 enviado", pago.get("monto") == TOTAL_BOWL)
    token = pago["urlPago"].rsplit("/", 1)[1]
    aviso = json.dumps({"token": token, "orden": pago["id"], "monto": TOTAL_BOWL, "estado": "APROBADO", "referencia": "FALSA"})
    cab = {"Content-Type": "application/json"}
    sin = ctx.api(None).post("/pagos/notificacion", content=aviso, headers=cab)
    falsa = ctx.api(None).post("/pagos/notificacion", content=aviso, headers={**cab, "X-Firma": "0" * 64})
    ev.append(ctx.ev_http(p, "notificacion-sin-firma", sin))
    ev.append(ctx.ev_http(p, "notificacion-firma-falsa", falsa))
    ev.append(ctx.ev_logs(p, "notificacion-sin-firma", ctx.rid(sin)))
    ok("la notificación sin firma se rechaza con 401", sin.status_code == 401)
    ok("la notificación con firma falsa se rechaza con 401", falsa.status_code == 401)
    ped = ctx.ev_mongo(p, "pedido", "pf_pedidos", "pedidos", {"_id": pedido["id"]}, {"estado": 1, "total": 1})
    pagos = ctx.ev_mongo(p, "pagos", "pf_pagos", "pagos", {"pedidoId": pedido["id"]}, {"estado": 1, "monto": 1})
    ok("MongoDB: el pedido sigue en PENDIENTE_PAGO", bool(ped) and ped[0].get("estado") == "PENDIENTE_PAGO")
    ok("MongoDB: ningún pago quedó APROBADO", all(x.get("estado") != "APROBADO" for x in pagos))
    return ok.observacion(f"pedido {pedido['id']}: total {pedido.get('total')}, monto cobrado {pago.get('monto')}, notificaciones {sin.status_code}/{falsa.status_code}, estado en MongoDB {ped[0].get('estado') if ped else None}", ev)


def p04(ctx) -> Observacion:
    p = "P04"
    ok, ev = Comprobaciones(), []
    admin = ctx.api("admin")
    item = "top_mango"
    previo = admin.get("/catalogo/items", params={"ids": item}).json()
    if not previo or previo[0].get("stock") is None:
        raise Bloqueada(f"no se pudo leer el stock original de {item} como administrador")
    original = previo[0]["stock"]
    try:
        r = admin.put(f"/catalogo/items/{item}", json={"stock": 1})
        if r.status_code != 200:
            raise Bloqueada(f"no se pudo fijar el stock de {item} en 1 (HTTP {r.status_code})")
        antes = ctx.ev_mongo(p, "pedidos-antes", "pf_pedidos", "pedidos", {}, {"_id": 1}, limite=1000, descripcion="Pedidos existentes antes del intento")
        reservas_antes = ctx.ev_mongo(p, "reservas-antes", "pf_inventario", "reservas", {}, {"_id": 1}, limite=1000)
        pagina = ctx.pagina("escritorio", "cliente")
        red = ctx.red(pagina)
        pagina.goto(f"{SITIO}/#/arma-tu-bowl")
        pagina.wait_for_selector("button.opcion")
        for i in ITEMS_BOWL:
            pagina.locator(f'button.opcion[data-id="{i}"]').click()
        pagina.locator("[data-agregar]").click()
        pagina.wait_for_selector(".aviso-flotante__accion")
        pagina.click(".aviso-flotante__accion")
        pagina.wait_for_selector("text=Continuar al pago")
        pagina.locator("#contenido button:has-text('+')").first.click()  # dos unidades: el mango no alcanza
        ev.append(ctx.ev_captura(pagina, p, "1-carrito-con-dos-unidades"))
        pagina.click("text=Continuar al pago")
        pagina.wait_for_selector("text=Confirmar pedido")
        pagina.click('form button[type="submit"]')
        pagina.wait_for_selector("text=Quedan 1 porciones", timeout=15000)
        ev.append(ctx.ev_captura(pagina, p, "2-mensaje-sin-stock"))
        crear = red.ultimo("/pedidos", "POST")
        ev.append(ctx.ev_solicitud(p, "pedido-sin-stock", crear))
        ev.append(ctx.ev_logs(p, "pedido-sin-stock", crear["rid"]))
        mensaje = pagina.inner_text("body")
        directo = crear_pedido_api(ctx, cantidad=2)  # la misma petición por API, para ver el código de error (no crea nada)
        ev.append(ctx.ev_http(p, "pedido-sin-stock-por-api", directo, directo.json()))
        ok("la API responde 409", crear["estado"] == 409)
        ok("el código de error es SIN_STOCK", directo.status_code == 409 and directo.json().get("codigo") == "SIN_STOCK")
        ok("la interfaz muestra un mensaje comprensible ('Quedan 1 porciones de … y tu pedido necesita 2')", "Quedan 1 porciones" in mensaje and "necesita 2" in mensaje)
        despues = ctx.ev_mongo(p, "pedidos-despues", "pf_pedidos", "pedidos", {}, {"_id": 1}, limite=1000)
        reservas_despues = ctx.ev_mongo(p, "reservas-despues", "pf_inventario", "reservas", {}, {"_id": 1}, limite=1000)
        stock = ctx.ev_mongo(p, "stock", "pf_inventario", "items", {"_id": item}, {"stock": 1})
        ok("MongoDB: no se creó ningún pedido", len(despues) == len(antes))
        ok("MongoDB: no se creó ninguna reserva", len(reservas_despues) == len(reservas_antes))
        ok("MongoDB: el stock sigue en 1", bool(stock) and stock[0].get("stock") == 1)
        hechos = f"API {crear['estado']}, pedidos {len(antes)}->{len(despues)}, reservas {len(reservas_antes)}->{len(reservas_despues)}, stock de {item} en MongoDB {stock[0].get('stock') if stock else None}"
    finally:
        admin.put(f"/catalogo/items/{item}", json={"stock": original})
    restaurado = ctx.ev_mongo(p, "stock-restaurado", "pf_inventario", "items", {"_id": item}, {"stock": 1})
    ok(f"restauración: el stock de {item} volvió a {original}", bool(restaurado) and restaurado[0].get("stock") == original)
    return ok.observacion(hechos, ev)


def p05(ctx) -> Observacion:
    p = "P05"
    ok, ev = Comprobaciones(), []
    clave_pedido, clave_pago = uuid.uuid4().hex, uuid.uuid4().hex
    a = crear_pedido_api(ctx, clave=clave_pedido)
    b = crear_pedido_api(ctx, clave=clave_pedido)
    ev.append(ctx.ev_http(p, "pedido-1", a, {"id": a.json().get("id")}))
    ev.append(ctx.ev_http(p, "pedido-2-misma-clave", b, {"id": b.json().get("id")}))
    pedido = a.json()["id"]
    ok("dos creaciones con la misma clave devuelven el mismo pedido", b.json().get("id") == pedido)
    c = iniciar_pago_api(ctx, pedido, clave=clave_pago)
    d = iniciar_pago_api(ctx, pedido, clave=clave_pago)
    ev.append(ctx.ev_http(p, "pago-1", c, {"id": c.json().get("id"), "monto": c.json().get("monto"), "urlPago": c.json().get("urlPago")}))
    ev.append(ctx.ev_http(p, "pago-2-misma-clave", d, {"id": d.json().get("id")}))
    pago = c.json()
    ok("dos inicios de pago con la misma clave devuelven el mismo pago", d.json().get("id") == pago.get("id"))
    r1 = pagar_en_pasarela(ctx, pago["urlPago"])
    r2 = pagar_en_pasarela(ctx, pago["urlPago"])  # la pasarela vuelve a notificar
    ok("la pasarela acepta las dos decisiones (303)", r1.status_code == 303 and r2.status_code == 303)
    token = pago["urlPago"].rsplit("/", 1)[1]
    aviso = json.dumps({"token": token, "orden": pago["id"], "monto": pago["monto"], "estado": "APROBADO", "referencia": "SVP-REPETIDA"}).encode()
    firmada = ctx.api(None).post("/pagos/notificacion", content=aviso, headers={"Content-Type": "application/json", "X-Firma": ctx.firmar(aviso)})
    ev.append(ctx.ev_http(p, "notificacion-firmada-repetida", firmada, firmada.json() if firmada.status_code == 200 else None))
    ev.append(ctx.ev_logs(p, "notificacion-firmada-repetida", ctx.rid(firmada)))
    ok("la notificación firmada repetida responde 200 con repetido=true", firmada.status_code == 200 and firmada.json().get("repetido") is True)
    con_la_clave = ctx.ev_mongo(p, "pedidos-con-la-clave", "pf_pedidos", "pedidos", {"idempotencia": {"$regex": clave_pedido + "$"}}, {"estado": 1}, limite=10,
                                descripcion="Pedidos cuya clave de idempotencia es la usada dos veces (se guarda como cuenta:clave)")
    pedidos = ctx.ev_mongo(p, "pedido", "pf_pedidos", "pedidos", {"_id": pedido}, {"estado": 1, "venta": 1, "historial": 1})
    pagos = ctx.ev_mongo(p, "pagos", "pf_pagos", "pagos", {"pedidoId": pedido}, {"estado": 1})
    d0 = pedidos[0] if pedidos else {}
    numero = (d0.get("venta") or {}).get("numero")
    misma_venta = ctx.ev_mongo(p, "pedidos-con-esa-venta", "pf_pedidos", "pedidos", {"venta.numero": numero}, {"_id": 1}, limite=10) if numero else []
    ok("MongoDB: solo un pedido tiene la clave de idempotencia usada dos veces", len(con_la_clave) == 1 and con_la_clave[0]["_id"] == pedido)
    ok("MongoDB: un solo pago y está APROBADO", len(pagos) == 1 and pagos[0].get("estado") == "APROBADO")
    ok("MongoDB: el historial tiene un único paso PAGADO", [h.get("estado") for h in d0.get("historial", [])].count("PAGADO") == 1)
    ok("MongoDB: el pedido tiene venta y su número no se repite en otro pedido", bool(numero) and len(misma_venta) == 1)
    return ok.observacion(f"pedido {pedido}; pagos en MongoDB {[x.get('estado') for x in pagos]}; historial {[h.get('estado') for h in d0.get('historial', [])]}; notificación repetida HTTP {firmada.status_code}", ev)


def p06(ctx) -> Observacion:
    p = "P06"
    ok, ev = Comprobaciones(), []
    antes = stock_de(ctx, ITEMS_BOWL, p, "stock-antes-de-comprar")
    compra = crear_y_pagar(ctx)
    pedido = compra["id"]
    pagado = stock_de(ctx, ITEMS_BOWL, p, "stock-tras-comprar")
    ok("tras comprar, el stock de cada producto con control bajó 1", all(pagado.get(i) == antes[i] - 1 for i in ITEMS_BOWL if antes.get(i) is not None))
    pagina = ctx.pagina("escritorio", "cliente")
    red = ctx.red(pagina)
    pagina.goto(f"{SITIO}/#/orden/{pedido}")
    pagina.wait_for_selector("[data-anular]")
    ev.append(ctx.ev_captura(pagina, p, "1-pedido-pagado-antes-de-anular"))
    pagina.click("[data-anular]")
    pagina.fill("#dialogo-motivo", "Prueba P06: me equivoqué de dirección")
    ev.append(ctx.ev_captura(pagina, p, "2-dialogo-de-motivo"))
    pagina.click('dialog button[type="submit"]')
    pagina.wait_for_selector(".estado-pedido:has-text('Anulado')", timeout=15000)
    ev.append(ctx.ev_captura(pagina, p, "3-pedido-anulado", completa=True))
    anular = red.ultimo("/anular", "POST")
    ev.append(ctx.ev_solicitud(p, "anular-pedido", anular))
    ev.append(ctx.ev_logs(p, "anular-pedido", anular["rid"]))
    ped = ctx.ev_mongo(p, "pedido", "pf_pedidos", "pedidos", {"_id": pedido}, {"estado": 1, "venta": 1, "anulacion": 1})
    pagos = ctx.ev_mongo(p, "pagos", "pf_pagos", "pagos", {"pedidoId": pedido}, {"estado": 1})
    reserva = ctx.ev_mongo(p, "reserva", "pf_inventario", "reservas", {"_id": pedido}, {"estado": 1})
    final = stock_de(ctx, ITEMS_BOWL, p, "stock-tras-anular")
    d = ped[0] if ped else {}
    ok("la API responde 200 a la anulación", anular["estado"] == 200)
    ok("MongoDB: pedido ANULADO", d.get("estado") == "ANULADO")
    ok("MongoDB: la venta quedó anulada", (d.get("venta") or {}).get("anulada") is True)
    ok("MongoDB: el pago quedó DEVUELTO", len(pagos) == 1 and pagos[0].get("estado") == "DEVUELTO")
    ok("MongoDB: la reserva quedó LIBERADA", bool(reserva) and reserva[0].get("estado") == "LIBERADA")
    ok("MongoDB: el stock volvió al valor anterior a la compra", final == antes)
    return ok.observacion(f"pedido {pedido}: estado {d.get('estado')}, venta anulada {(d.get('venta') or {}).get('anulada')}, pago {[x.get('estado') for x in pagos]}, reserva {[x.get('estado') for x in reserva]}, stock {antes} -> {pagado} -> {final}", ev)


def _dv(cuerpo: str) -> str:
    suma, factor = 0, 2
    for d in reversed(cuerpo):
        suma += int(d) * factor
        factor = 2 if factor == 7 else factor + 1
    r = 11 - suma % 11
    return "0" if r == 11 else "K" if r == 10 else str(r)


def _cliente_de_prueba(ctx, p: str, indice: int, direccion: str, comuna: str):
    """Alta por el administrador, verificación del correo (el código viene en la respuesta en modo demostración) e ingreso."""
    marca = random.randint(31_000_000, 38_999_999)
    cuerpo_run = str(marca)
    correo = f"p17.{marca}.{indice}@correo.cl"
    alta = ctx.api("admin").post("/clientes", json={"run": f"{cuerpo_run}-{_dv(cuerpo_run)}", "nombre": f"Cliente P17 {indice}", "direccion": direccion, "region": "Región Metropolitana de Santiago",
                                                    "provincia": "Santiago", "comuna": comuna, "fechaNacimiento": "1995-04-10", "sexo": "N", "email": correo, "telefono": f"+56 9 5{marca % 1000:03d} {indice:04d}"})
    if alta.status_code != 201:
        raise RuntimeError(f"no se pudo dar de alta al cliente de prueba ({direccion}): HTTP {alta.status_code}")
    datos = alta.json()
    sesion = httpx.Client(base_url=API, verify=str(ctx.ca), headers={"Origin": SITIO}, timeout=20)
    ctx.limitador.esperar()
    sesion.post("/auth/verificar", json={"email": correo, "codigo": str(datos["codigoDemo"])})
    ctx.limitador.esperar()
    entrada = sesion.post("/auth/login", json={"email": correo, "clave": datos["claveTemporal"]})
    if entrada.status_code != 200:
        raise RuntimeError(f"no se pudo ingresar con el cliente de prueba ({direccion}): HTTP {entrada.status_code}")
    return datos["cliente"]["id"], sesion


def p17(ctx) -> Observacion:
    p = "P17"
    ok, ev = Comprobaciones(), []
    casos = [("las-condes", "Av. Apoquindo 4500", "Las Condes"), ("vitacura", "Av. Vitacura 1000", "Vitacura"), ("inventada", "Calle Inventada 99", "Providencia")]
    resultados = {}
    for i, (nombre, direccion, comuna) in enumerate(casos):
        cid, sesion = _cliente_de_prueba(ctx, p, i, direccion, comuna)
        ficha = sesion.get("/clientes/yo")
        ev.append(ctx.ev_http(p, f"ficha-{nombre}", ficha, {k: ficha.json().get(k) for k in ("comuna", "tieneDespacho", "distanciaKm", "direccionUbicable")}))
        pedido = sesion.post("/pedidos", json={"modoEntrega": "DELIVERY", "lineas": [{"tipo": "ITEM", "cantidad": 1, "itemId": "beb_te"}]}, headers={"Idempotency-Key": uuid.uuid4().hex})
        cuerpo = pedido.json()
        ev.append(ctx.ev_http(p, f"pedido-con-despacho-{nombre}", pedido, {k: cuerpo.get(k) for k in ("id", "estado", "codigo", "mensaje")}))
        ev.append(ctx.ev_logs(p, f"pedido-con-despacho-{nombre}", ctx.rid(pedido)))
        en_base = ctx.ev_mongo(p, f"pedidos-de-{nombre}", "pf_pedidos", "pedidos", {"clienteId": cid}, {"estado": 1, "modoEntrega": 1}, limite=10)
        resultados[nombre] = {"estado": pedido.status_code, "codigo": cuerpo.get("codigo"), "mensaje": cuerpo.get("mensaje", ""), "pedidos_en_base": len(en_base), "ficha": ficha.json()}
        sesion.close()

    lejos, cerca, inventada = resultados["las-condes"], resultados["vitacura"], resultados["inventada"]
    ok("Las Condes (Av. Apoquindo 4500): el pedido con despacho se rechaza con 400 FUERA_DE_RADIO", lejos["estado"] == 400 and lejos["codigo"] == "FUERA_DE_RADIO")
    ok("el rechazo indica los kilómetros (por ejemplo «5,3 km»)", bool(re.search(r"\d+,\d km", lejos["mensaje"])))
    ok("la ficha informa la distancia y que no tiene despacho", lejos["ficha"].get("tieneDespacho") is False and lejos["ficha"].get("distanciaKm") is not None)
    ok("Vitacura (Av. Vitacura 1000, comuna que la aproximación por comuna rechazaba): el pedido con despacho se acepta (201)", cerca["estado"] == 201)
    ok("la dirección inventada se rechaza con 400 DIRECCION_NO_UBICABLE", inventada["estado"] == 400 and inventada["codigo"] == "DIRECCION_NO_UBICABLE")
    ok("MongoDB: no quedó ningún pedido de los dos casos rechazados y sí uno del aceptado", lejos["pedidos_en_base"] == 0 and inventada["pedidos_en_base"] == 0 and cerca["pedidos_en_base"] == 1)

    pagina = ctx.pagina("escritorio")
    pagina.goto(f"{SITIO}/#/registro")
    pagina.wait_for_selector('input[name="direccion"]')
    avisos = {}
    for nombre, direccion, comuna in casos[:2]:
        pagina.fill('input[name="direccion"]', direccion)
        pagina.select_option('select[name="region"]', "Región Metropolitana de Santiago")
        pagina.select_option('select[name="provincia"]', "Santiago")
        pagina.select_option('select[name="comuna"]', comuna)
        pagina.wait_for_function("() => document.querySelector('[data-cobertura]').textContent.trim().length > 0", timeout=15000)
        time.sleep(1.0)  # la distancia llega de la API después del cambio de comuna
        avisos[nombre] = pagina.inner_text("[data-cobertura]")
        ev.append(ctx.ev_captura(pagina, p, f"registro-aviso-{nombre}"))
    ok("el formulario de registro avisa la distancia en kilómetros para Las Condes (no solo la comuna)", "km" in avisos["las-condes"])
    ok("el formulario avisa la distancia para Vitacura y que tiene despacho", "km" in avisos["vitacura"] and "despacho gratis" in avisos["vitacura"])
    return ok.observacion(f"Las Condes: {lejos['estado']} {lejos['codigo']} «{lejos['mensaje'][:70]}»; Vitacura: {cerca['estado']}; dirección inventada: {inventada['estado']} {inventada['codigo']}; pedidos en MongoDB {lejos['pedidos_en_base']}/{cerca['pedidos_en_base']}/{inventada['pedidos_en_base']}; avisos del formulario {avisos}", ev)


FUNCIONES_J1 = {"P01": p01, "P02": p02, "P03": p03, "P04": p04, "P05": p05, "P06": p06, "P17": p17}
