"""Radio de despacho: ¿la dirección del cliente está a 3 km o menos del local?

La regla del caso es de DISTANCIA, no de comuna. Para medirla hace falta ubicar la dirección en un mapa (geocodificar).
Esa pieza es un puerto (`Geocodificador`) con una implementación local de demostración, `GeocodificadorLocal`, que
interpola el número de la puerta a lo largo de un eje de calle conocido. Es un doble de prueba DECLARADO:

  - las calles y sus coordenadas son un conjunto pequeño y aproximado para demostrar la regla, no un mapa real;
  - una dirección que no se puede ubicar NO recibe despacho (no se puede garantizar el radio) y el cliente recibe un
    mensaje distinto del de «fuera de radio», con la opción de retirar en el local;
  - en producción se reemplaza por un proveedor de geocodificación (por ejemplo, el de Google Maps o el de OpenStreetMap)
    que implemente `ubicar(direccion, comuna)`, sin tocar la regla ni el servicio de pedidos.

La distancia se mide en línea recta (fórmula de haversine) desde el local, que es lo que dice el caso («a 3 km»).
"""

import math
import re
import unicodedata
from dataclasses import dataclass
from typing import Protocol

RADIO_KM = 3.0
# Av. Providencia 1500, Providencia (el local de Poke Fresh), con las coordenadas que resultan del eje de la calle de abajo.
LOCAL = (-33.42940, -70.61830)


class Geocodificador(Protocol):
    def ubicar(self, direccion: str, comuna: str) -> tuple[float, float] | None: ...


@dataclass(frozen=True)
class Calle:
    """Eje de una calle: el número `desde` está en `p0` y el número `hasta` en `p1`; en medio se interpola."""

    nombre: str
    comunas: tuple[str, ...]
    desde: int
    hasta: int
    p0: tuple[float, float]
    p1: tuple[float, float]


CALLES = [
    Calle("providencia", ("Providencia",), 0, 3500, (-33.4372, -70.6343), (-33.4190, -70.5970)),
    Calle("pedro de valdivia", ("Providencia", "Ñuñoa"), 0, 2500, (-33.4260, -70.6190), (-33.4560, -70.6040)),
    Calle("los leones", ("Providencia",), 0, 1500, (-33.4350, -70.6050), (-33.4150, -70.6000)),
    Calle("recoleta", ("Recoleta",), 0, 3000, (-33.4420, -70.6490), (-33.3990, -70.6430)),
    Calle("italia", ("Ñuñoa",), 0, 3000, (-33.4470, -70.6240), (-33.4560, -70.6000)),
    Calle("irarrazaval", ("Ñuñoa",), 0, 5000, (-33.4530, -70.6480), (-33.4580, -70.5860)),
    Calle("vitacura", ("Vitacura",), 0, 10000, (-33.4190, -70.5990), (-33.3900, -70.5700)),
    Calle("apoquindo", ("Las Condes",), 0, 9000, (-33.4175, -70.6030), (-33.4000, -70.5300)),
    Calle("san diego", ("Santiago",), 0, 2500, (-33.4400, -70.6500), (-33.4620, -70.6500)),
    Calle("libertador bernardo o'higgins", ("Santiago",), 0, 3000, (-33.4440, -70.6700), (-33.4450, -70.6300)),
    Calle("pajaritos", ("Maipú",), 0, 6000, (-33.4900, -70.7500), (-33.5200, -70.7650)),
]

_ALIAS = {"alameda": "libertador bernardo o'higgins", "o'higgins": "libertador bernardo o'higgins", "vicuna mackenna": "vicuna mackenna"}
_PREFIJOS = re.compile(r"^(avenida|avda\.?|av\.?|calle|pasaje|pje\.?)\s+", re.I)


def _normalizar(texto: str) -> str:
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", sin_tildes.lower()).strip()


def _partir(direccion: str) -> tuple[str, int] | None:
    """«Av. Providencia 2133, depto 504» -> («providencia», 2133)."""
    principal = _normalizar(direccion.split(",")[0])
    m = re.fullmatch(r"(.+?)\s+(\d{1,5})(?:\s+.*)?", principal)
    if not m:
        return None
    nombre = _PREFIJOS.sub("", m.group(1)).strip()
    return _ALIAS.get(nombre, nombre), int(m.group(2))


class GeocodificadorLocal:
    """Doble de prueba: ubica por calle, número y comuna dentro de `CALLES`."""

    def __init__(self, calles: list[Calle] | None = None):
        self.calles = calles if calles is not None else CALLES

    def ubicar(self, direccion: str, comuna: str) -> tuple[float, float] | None:
        partes = _partir(direccion or "")
        if not partes:
            return None
        nombre, numero = partes
        for calle in self.calles:
            if calle.nombre == nombre and comuna in calle.comunas and calle.desde <= numero <= calle.hasta:
                t = (numero - calle.desde) / (calle.hasta - calle.desde)
                return (calle.p0[0] + (calle.p1[0] - calle.p0[0]) * t, calle.p0[1] + (calle.p1[1] - calle.p0[1]) * t)
        return None


def distancia_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distancia en línea recta entre dos puntos (lat, lon en grados), fórmula de haversine."""
    r = 6371.0088
    f1, f2 = math.radians(a[0]), math.radians(b[0])
    df, dl = f2 - f1, math.radians(b[1] - a[1])
    h = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def evaluar_despacho(direccion: str, comuna: str, geocodificador: Geocodificador | None = None, local: tuple[float, float] = LOCAL, radio_km: float = RADIO_KM) -> dict:
    """{'ubicable', 'distanciaKm', 'tieneDespacho'}. Sin ubicación no hay despacho: no se puede garantizar el radio."""
    punto = (geocodificador or GeocodificadorLocal()).ubicar(direccion, comuna)
    if punto is None:
        return {"ubicable": False, "distanciaKm": None, "tieneDespacho": False}
    km = distancia_km(local, punto)
    return {"ubicable": True, "distanciaKm": round(km, 1), "tieneDespacho": km <= radio_km + 1e-9}  # 1e-9 km: el error de coma flotante no puede dejar fuera a quien está justo en el límite
