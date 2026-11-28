"""Operaciones de apoyo compartidas por los recorridos (J1, J2, J3): crear y pagar pedidos por API, stock y comprobaciones."""

import uuid

import httpx

from pruebas.u3.contexto import SITIO
from pruebas.u3.nucleo import Observacion

BOWL = {"tamanoId": "regular", "baseIds": ["base_quinoa"], "proteinaIds": ["pro_salmon"], "salsaIds": ["sal_goma"], "toppingIds": ["top_mango", "top_edamame"]}
ITEMS_BOWL = ["base_quinoa", "pro_salmon", "sal_goma", "top_mango", "top_edamame"]
TOTAL_BOWL = 6990  # regular; no lleva premium ni extras
JS_DESBORDE = "() => document.documentElement.scrollWidth > window.innerWidth + 1"


class Comprobaciones:
    """Junta las comprobaciones de una prueba: la prueba es `aprobada` solo si todas se cumplen."""

    def __init__(self):
        self.filas: list[tuple[str, bool]] = []

    def __call__(self, descripcion: str, condicion: bool) -> bool:
        self.filas.append((descripcion, bool(condicion)))
        return bool(condicion)

    @property
    def fallos(self) -> list[str]:
        return [d for d, ok in self.filas if not ok]

    def observacion(self, hechos: str, evidencias: list[str]) -> Observacion:
        ok = len(self.fallos) == 0
        texto = f"{hechos}. Comprobaciones: {len(self.filas) - len(self.fallos)}/{len(self.filas)} cumplidas"
        if not ok:
            texto += "; NO se cumplió: " + " | ".join(self.fallos)
        return Observacion(texto, "aprobada" if ok else "fallida", evidencias, "" if ok else "no se cumplieron todas las comprobaciones")


def crear_pedido_api(ctx, rol: str = "cliente", entrada: dict | None = None, modo: str = "RETIRO", cantidad: int = 1,
                     clave: str | None = None, extra_linea: dict | None = None, extra_pedido: dict | None = None) -> httpx.Response:
    linea = {"tipo": "BOWL", "cantidad": cantidad, "entrada": entrada or BOWL, **(extra_linea or {})}
    cuerpo = {"modoEntrega": modo, "lineas": [linea], **(extra_pedido or {})}
    return ctx.api(rol).post("/pedidos", json=cuerpo, headers={"Idempotency-Key": clave or uuid.uuid4().hex})


def iniciar_pago_api(ctx, pedido_id: str, rol: str = "cliente", clave: str | None = None, monto: int | None = None) -> httpx.Response:
    cuerpo = {"pedidoId": pedido_id, **({"monto": monto} if monto is not None else {})}
    return ctx.api(rol).post("/pagos", json=cuerpo, headers={"Idempotency-Key": clave or uuid.uuid4().hex})


def pagar_en_pasarela(ctx, url_pago: str, decision: str = "APROBADO") -> httpx.Response:
    """Hace lo que hace el botón de la página de Servipag: POST con la decisión (la pasarela notifica al sistema)."""
    with httpx.Client(timeout=20, verify=str(ctx.ca)) as nav:
        return nav.post(url_pago, data={"decision": decision}, follow_redirects=False)


def crear_y_pagar(ctx, rol: str = "cliente", modo: str = "RETIRO", entrada: dict | None = None) -> dict:
    """Pedido nuevo, pagado de verdad en la pasarela simulada. Devuelve ids y los eventos HTTP para dejar evidencia."""
    r1 = crear_pedido_api(ctx, rol, entrada, modo)
    if r1.status_code != 201:
        raise RuntimeError(f"no se pudo crear el pedido de apoyo: HTTP {r1.status_code} {r1.text[:150]}")
    pedido = r1.json()
    r2 = iniciar_pago_api(ctx, pedido["id"], rol)
    if r2.status_code != 201:
        raise RuntimeError(f"no se pudo iniciar el pago de apoyo: HTTP {r2.status_code}")
    pago = r2.json()
    r3 = pagar_en_pasarela(ctx, pago["urlPago"])
    if r3.status_code != 303:
        raise RuntimeError(f"la pasarela no respondió 303 al pagar: HTTP {r3.status_code}")
    return {"id": pedido["id"], "pedido": pedido, "pago": pago, "r_pedido": r1, "r_pago": r2, "r_pasarela": r3}


def stock_de(ctx, ids: list[str], p: str, nombre: str) -> dict[str, int | None]:
    docs = ctx.ev_mongo(p, nombre, "pf_inventario", "items", {"_id": {"$in": ids}}, {"stock": 1}, limite=len(ids),
                        descripcion="Stock de los productos del bowl, leído directamente de MongoDB")
    return {d["_id"]: d.get("stock") for d in docs}


def ruta_orden(pedido_id: str) -> str:
    return f"{SITIO}/#/orden/{pedido_id}"
