"""Contratos entre el frontend y el API Gateway: ¿cada llamada que hace la interfaz existe en la tabla de rutas del gateway?

    python -m pruebas.u3.contratos               imprime el resumen
    python -m pruebas.u3.contratos --escribir    además guarda docs/unidad3/contratos.md

Es un análisis estático (lee el JavaScript y la tabla de rutas): no reemplaza ejecutar las pantallas, pero detecta una
ruta o un verbo que la interfaz usa y el gateway no publica, que es el error de integración más barato de cometer.
"""

import re
import sys
from pathlib import Path
from urllib.parse import urlparse

RAIZ_REPO = Path(__file__).resolve().parents[2]
METODOS = {"get": "GET", "post": "POST", "put": "PUT", "patch": "PATCH", "eliminar": "DELETE", "graphql": "POST"}
_PLANTILLA = re.compile(r"\$\{(?:[^{}]|\{[^{}]*\})*\}")
_LLAMADA = re.compile(r"\b(?:PF\.)?api\.(get|post|put|patch|eliminar|graphql)\(")
_RUTA_HELPER = re.compile(r"\bruta\(\s*\w+(?:\s*,\s*[\"'](\w+)[\"'])?\s*\)")
_LITERAL = re.compile(r"""(?:"(/[^"]*)"|'(/[^']*)'|`(/(?:[^`\\]|\\.)*)`)""")


def normalizar(ruta: str) -> str:
    """Parámetros (`${id}`, `${encodeURIComponent(id)}`) a `:id`, y sin consulta."""
    return _PLANTILLA.sub(":id", ruta).split("?")[0]


def _primer_argumento(js: str, desde: int) -> str:
    """Texto del primer argumento de una llamada, respetando paréntesis, llaves y cadenas."""
    profundidad, comilla, i = 0, None, desde
    while i < len(js):
        c = js[i]
        if comilla:
            if c == "\\":
                i += 1
            elif c == comilla:
                comilla = None
        elif c in "\"'`":
            comilla = c
        elif c in "([{":
            profundidad += 1
        elif c in ")]}":
            if profundidad == 0:
                break
            profundidad -= 1
        elif c == "," and profundidad == 0:
            break
        i += 1
    return js[desde:i]


def llamadas_en_js(js: str) -> set[tuple[str, str]]:
    llamadas: set[tuple[str, str]] = set()
    for m in _LLAMADA.finditer(js):
        metodo = METODOS[m.group(1)]
        if m.group(1) == "graphql":
            llamadas.add(("POST", "/graphql"))
            continue
        argumento = _primer_argumento(js, m.end())
        helper = _RUTA_HELPER.search(argumento)
        if helper:  # ruta(id, "anular") -> /pedidos/:id/anular
            llamadas.add((metodo, "/pedidos/:id" + (f"/{helper.group(1)}" if helper.group(1) else "")))
            continue
        for lit in _LITERAL.finditer(argumento):
            llamadas.add((metodo, normalizar(next(g for g in lit.groups() if g))))
    return llamadas


def llamadas_frontend(dir_frontend: Path) -> set[tuple[str, str]]:
    llamadas: set[tuple[str, str]] = set()
    for archivo in sorted(Path(dir_frontend).rglob("*.js")):
        llamadas |= llamadas_en_js(archivo.read_text(encoding="utf-8"))
    return llamadas


def rutas_gateway(archivo: Path) -> set[tuple[str, str]]:
    """Las de la tabla `rutas.js` más las que atiende el propio gateway (`/auth/login`, `/auth/sesion`, …)."""
    archivo = Path(archivo)
    rutas = {(m.group(1), m.group(2)) for m in re.finditer(r'\[\s*"(GET|POST|PUT|PATCH|DELETE)",\s*"(/[^"]*)"', archivo.read_text(encoding="utf-8"))}
    propias = archivo.with_name("sesion.js")
    if propias.exists():
        for m in re.finditer(r'router\.(get|post|put|patch|delete)\(\s*"(/[^"]*)"', propias.read_text(encoding="utf-8")):
            rutas.add((m.group(1).upper(), "/auth" + m.group(2)))
    return rutas


def _clave(ruta: tuple[str, str]) -> tuple[str, str]:
    return ruta[0], re.sub(r":\w+", ":p", ruta[1])


def _como_regex(patron: str) -> re.Pattern:
    return re.compile("^" + re.sub(r":\w+", "[^/]+", re.escape(patron).replace("\\:", ":")) + "/?$")


def comparar(front: set[tuple[str, str]], gateway: set[tuple[str, str]]) -> dict:
    claves_gateway = {_clave(g) for g in gateway}
    claves_front = {_clave(f) for f in front}
    regex_gateway = [(m, _como_regex(p)) for m, p in gateway]

    def existe(f: tuple[str, str]) -> bool:
        return _clave(f) in claves_gateway or any(m == f[0] and r.match(f[1]) for m, r in regex_gateway)

    return {
        "faltan_en_gateway": sorted(f for f in front if not existe(f)),
        "sin_uso_en_frontend": sorted(g for g in gateway if _clave(g) not in claves_front),
        "coinciden": sorted(f for f in front if existe(f)),
    }


def verificar_respuestas(eventos: list[dict], rutas_conocidas: set[tuple[str, str]]) -> list[str]:
    """Durante una corrida: respuestas 5xx en rutas que el gateway sí publica. (Los 4xx son rechazos esperados de muchas pruebas.)"""
    regex = [(m, _como_regex(p)) for m, p in rutas_conocidas]
    problemas = []
    for e in eventos:
        ruta = urlparse(e["url"]).path.removeprefix("/api/v1")
        if e["estado"] >= 500 and any(m == e["metodo"] and r.match(ruta) for m, r in regex):
            problemas.append(f"{e['metodo']} {ruta} respondió {e['estado']}")
    return problemas


def _markdown(r: dict, front: set, gateway: set) -> str:
    def tabla(filas, titulo):
        return f"| {titulo} |\n|---|\n" + "\n".join(f"| `{m} {p}` |" for m, p in filas) if filas else "_ninguna_"

    return f"""# Contratos entre el frontend y el API Gateway

Análisis estático generado con `python -m pruebas.u3.contratos --escribir`: lee las llamadas `api.get/post/put/patch/eliminar/graphql`
del JavaScript de `frontend/js` y las compara con la tabla de rutas `gateway/src/rutas.js` (más las rutas `/auth/*` que atiende el propio gateway).

- Llamadas distintas en el frontend: **{len(front)}**
- Rutas publicadas por el gateway: **{len(gateway)}**
- Llamadas del frontend con ruta y verbo en el gateway: **{len(r['coinciden'])}**
- Llamadas del frontend que el gateway **no** publica: **{len(r['faltan_en_gateway'])}**
- Rutas del gateway que el frontend no usa: **{len(r['sin_uso_en_frontend'])}**

## Llamadas del frontend que el gateway no publica

{tabla(r['faltan_en_gateway'], 'Método y ruta')}

## Rutas del gateway sin uso en el frontend

{tabla(r['sin_uso_en_frontend'], 'Método y ruta')}

Las rutas sin uso no rompen la integración: el webhook de pagos lo llama la pasarela, no la interfaz; `GET /pagos` queda disponible para clientes de la API (la pantalla del pedido obtiene los pagos por GraphQL); y las que figuren como sin uso en el frontend, como `GET /pedidos/configuracion`, son candidatas a retirarse porque una ruta publicada y sin uso agranda la superficie expuesta.
El reporte descargable en CSV se arma en el navegador con los datos de `GET /reportes/ventas`; este análisis cubre esa ruta, no la generación del archivo.

## Rutas que usa el frontend

{chr(10).join(f"- `{m} {p}`" for m, p in r['coinciden'])}
"""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    front = llamadas_frontend(RAIZ_REPO / "frontend" / "js")
    gateway = rutas_gateway(RAIZ_REPO / "gateway" / "src" / "rutas.js")
    r = comparar(front, gateway)
    print(f"frontend: {len(front)} llamadas distintas; gateway: {len(gateway)} rutas")
    print(f"coinciden {len(r['coinciden'])}; faltan en el gateway {len(r['faltan_en_gateway'])}; sin uso en el frontend {len(r['sin_uso_en_frontend'])}")
    for m, p in r["faltan_en_gateway"]:
        print(f"  FALTA en el gateway: {m} {p}")
    if "--escribir" in argv:
        destino = RAIZ_REPO / "docs" / "unidad3" / "contratos.md"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(_markdown(r, front, gateway), encoding="utf-8")
        print(f"escrito {destino}")
    return 1 if r["faltan_en_gateway"] else 0


if __name__ == "__main__":
    sys.exit(main())
