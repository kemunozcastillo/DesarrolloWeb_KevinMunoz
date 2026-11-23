"""
Conexión a MongoDB. Cada servicio usa su propia base (pf_inventario,
pf_pedidos, ...) con su propio usuario, que solo tiene permiso de lectura y
escritura en esa base. Así un servicio no puede leer ni modificar los datos
de otro aunque quisiera: si necesita algo, lo pide por la API del dueño.
"""

import logging
from urllib.parse import quote_plus, urlsplit, urlunsplit

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ReturnDocument, monitoring

from comun import vault
from comun.config import ajustes

from fastapi import Request


async def _uri_con_credenciales() -> str:
    a = ajustes()
    if not a.mongo_ruta_vault:
        return a.mongo_uri
    datos = await vault.leer_secreto(a.mongo_ruta_vault)
    partes = urlsplit(a.mongo_uri)
    netloc = f"{quote_plus(datos['usuario'])}:{quote_plus(datos['clave'])}@{partes.hostname}"
    if partes.port:
        netloc += f":{partes.port}"
    # Se conserva lo que traiga la URI base (por ejemplo tls=true&tlsCAFile=...).
    consulta = "&".join(filter(None, [f"authSource={a.mongo_db}", partes.query]))
    return urlunsplit((partes.scheme, netloc, f"/{a.mongo_db}", consulta, ""))


class RegistroOperaciones(monitoring.CommandListener):
    """Deja en el log del servicio qué consultó o modificó en su base: operación, base y colección.
    Nunca los filtros ni los datos (podrían traer RUN, correos o direcciones)."""

    LECTURAS = {"find": "CONSULTÓ", "aggregate": "CONSULTÓ", "count": "CONSULTÓ", "distinct": "CONSULTÓ"}
    ESCRITURAS = {"insert": "INSERTÓ en", "update": "MODIFICÓ", "findAndModify": "MODIFICÓ", "delete": "ELIMINÓ de"}

    def __init__(self, servicio: str):
        self.registro = logging.getLogger(servicio)

    def started(self, event) -> None:
        verbo = self.LECTURAS.get(event.command_name) or self.ESCRITURAS.get(event.command_name)
        if verbo is None:  # ping del healthcheck, saludo del driver, etc.
            return
        coleccion = event.command.get(event.command_name)
        self.registro.info("%-10s %s %s.%s", "MONGO", verbo, event.database_name, coleccion)

    def succeeded(self, event) -> None:
        pass

    def failed(self, event) -> None:
        if event.command_name in self.LECTURAS or event.command_name in self.ESCRITURAS:
            self.registro.warning("%-10s falló %s: %s", "MONGO", event.command_name, event.failure)


async def conectar() -> tuple[AsyncIOMotorClient, AsyncIOMotorDatabase]:
    a = ajustes()
    cliente = AsyncIOMotorClient(await _uri_con_credenciales(), serverSelectionTimeoutMS=5000, event_listeners=[RegistroOperaciones(a.servicio)])
    return cliente, cliente[a.mongo_db]


def obtener_db(request: Request) -> AsyncIOMotorDatabase:
    """Dependencia de FastAPI. Cada app guarda su base en app.state (las pruebas ponen una en memoria)."""
    base = getattr(request.app.state, "db", None)
    if base is None:
        raise RuntimeError("La base de datos no está conectada.")
    return base


async def siguiente(db, nombre: str) -> int:
    """Correlativo atómico (pedidos, ventas, boletas): $inc no repite números aunque lleguen dos a la vez."""
    doc = await db["contadores"].find_one_and_update(
        {"_id": nombre}, {"$inc": {"valor": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return doc["valor"]
