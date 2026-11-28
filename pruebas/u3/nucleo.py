"""Modelos básicos del arnés de la Unidad 3: estados, fichas de prueba y observaciones."""

from dataclasses import dataclass, field
from typing import Literal

Estado = Literal["aprobada", "fallida", "bloqueada", "no_ejecutada"]
Tipo = Literal["exito", "rechazo", "limite", "recuperacion"]
Viewport = Literal["escritorio", "movil", "n/a"]


@dataclass
class Ficha:
    """Una prueba definida ANTES de ejecutarse: qué se hace, qué se espera y cómo se comprueba."""

    id: str
    titulo: str
    flujo: str
    tipo: Tipo
    viewport: Viewport
    requisitos: list[str]
    criterio: str
    precondiciones: list[str]
    procedimiento: list[str]
    esperado: str
    verificacion: list[str]
    restauracion: str


@dataclass
class Observacion:
    """Lo que se observó al ejecutar una prueba (se registra antes de interpretarlo)."""

    observado: str
    estado: Estado
    evidencias: list[str] = field(default_factory=list)
    motivo: str = ""


class Bloqueada(Exception):
    """Una precondición no se cumple: la prueba no puede ejecutarse (se registra como bloqueada, con su motivo)."""
