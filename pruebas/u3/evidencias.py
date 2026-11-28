"""Almacén de evidencias numeradas por corrida y sanitizador.

Una evidencia nunca debe llevar cookies, cabeceras de autenticación, tokens ni contraseñas: el almacén rechaza el
texto que las contenga y `escanear_carpeta` comprueba una carpeta completa antes de entregarla.
"""

import re
from pathlib import Path

PERMITIDAS = ("x-request-id", "content-type", "content-length", "strict-transport-security", "location", "cache-control")

# Patrones que no pueden aparecer en ninguna evidencia (se comparan sin distinguir mayúsculas, salvo las claves).
PATRONES = ("pf_sesion=", "set-cookie", "authorization:", "x-credencial-interna", "x-vault-token")
CLAVES_DEMO = ("Cliente2026", "Admin2026", "Dueno2026", "Cocina2026", "Despacho2026", "Clave2026")

EXTENSION = {"captura": "png", "solicitud": "json", "mongo": "json", "log": "txt"}
TEXTOS = {".txt", ".json", ".md", ".csv", ".log", ".html", ".har"}


def sanear_cabeceras(cab: dict[str, str]) -> dict[str, str]:
    """Deja solo las cabeceras de la lista permitida, con la clave en minúscula."""
    return {k.lower(): v for k, v in cab.items() if k.lower() in PERMITIDAS}


def buscar_secretos(texto: str) -> list[str]:
    bajo = texto.lower()
    hallados = [p for p in PATRONES if p in bajo]
    hallados += [c for c in CLAVES_DEMO if re.search(rf"\b{c}\b", texto)]
    return hallados


def escanear_carpeta(ruta: Path) -> list[tuple[Path, str]]:
    """Archivos de texto de la carpeta con algún secreto. Los binarios (capturas) se omiten."""
    hallados: list[tuple[Path, str]] = []
    for archivo in sorted(Path(ruta).rglob("*")):
        if archivo.is_file() and archivo.suffix.lower() in TEXTOS:
            for patron in buscar_secretos(archivo.read_text(encoding="utf-8", errors="ignore")):
                hallados.append((archivo, patron))
    return hallados


class Almacen:
    """Guarda evidencias de una corrida como RAIZ/RUN/E001-P01-tipo-nombre.ext y lleva su índice."""

    def __init__(self, raiz: Path, run: str):
        self.raiz = Path(raiz)
        self.run = run
        self.carpeta = self.raiz / run
        self.carpeta.mkdir(parents=True, exist_ok=True)
        # Si la carpeta ya tiene evidencias, la numeración continúa: nunca se pisa una existente.
        self._n = len(list(self.carpeta.glob("E[0-9][0-9][0-9]-*")))
        self._indice: list[dict] = []

    def _siguiente(self, p: str, tipo: str, nombre: str) -> tuple[str, Path]:
        self._n += 1
        eid = f"E{self._n:03d}"
        ext = EXTENSION.get(tipo, "txt")
        return eid, self.carpeta / f"{eid}-{p}-{tipo}-{nombre}.{ext}"

    def _registrar(self, eid: str, ruta: Path, p: str, tipo: str, rid: str | None, descripcion: str) -> None:
        self._indice.append({"id": eid, "p": p, "tipo": tipo, "ruta": ruta.relative_to(self.raiz).as_posix(), "rid": rid, "descripcion": descripcion})

    def guardar_texto(self, p: str, tipo: str, nombre: str, contenido: str, rid: str | None = None, descripcion: str = "") -> str:
        hallados = buscar_secretos(contenido)
        if hallados:
            raise ValueError(f"la evidencia {p}/{tipo}/{nombre} contiene secretos ({', '.join(hallados)}): no se guarda")
        eid, ruta = self._siguiente(p, tipo, nombre)
        ruta.write_text(contenido, encoding="utf-8")
        self._registrar(eid, ruta, p, tipo, rid, descripcion)
        return eid

    def guardar_bytes(self, p: str, tipo: str, nombre: str, datos: bytes, rid: str | None = None, descripcion: str = "") -> str:
        eid, ruta = self._siguiente(p, tipo, nombre)
        ruta.write_bytes(datos)
        self._registrar(eid, ruta, p, tipo, rid, descripcion)
        return eid

    def indice(self) -> list[dict]:
        return list(self._indice)
