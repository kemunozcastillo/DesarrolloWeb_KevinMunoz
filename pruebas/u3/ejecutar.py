"""Ejecutor de corridas de la Unidad 3.

    python pruebas/u3/ejecutar.py --run RUN01                    corrida completa desde un estado limpio
    python pruebas/u3/ejecutar.py --run RUN01 --sistema ..\\linea-base   sistema en otra carpeta (línea base)
    python pruebas/u3/ejecutar.py --run X --ensayo --solo P01,P02       ensayo (no entra al expediente)

Cada prueba termina `aprobada`, `fallida`, `bloqueada` o `no_ejecutada`; una excepción inesperada es `fallida`.
Si no se cumplen las precondiciones, TODAS las pruebas quedan `no_ejecutada` con el motivo: nunca se aprueba por omisión.
"""

import argparse
import importlib
import json
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[2]
if str(RAIZ_REPO) not in sys.path:  # permite `python pruebas/u3/ejecutar.py`
    sys.path.insert(0, str(RAIZ_REPO))

from pruebas.u3 import entorno  # noqa: E402
from pruebas.u3.evidencias import Almacen, escanear_carpeta  # noqa: E402
from pruebas.u3.fichas import FICHAS  # noqa: E402
from pruebas.u3.nucleo import Bloqueada, Ficha  # noqa: E402

EJECUTOR = "Kevin Muñoz"
MODULOS_PRUEBAS = ("j1_compra", "j2_consulta", "j3_cocina", "j4_aislamiento")
DESPUES_DE_CERRAR_SESIONES = ("P10", "P16")


class SecretosEnEvidencias(Exception):
    """Alguna evidencia contiene cookies, cabeceras de autenticación, tokens o contraseñas: la corrida no es entregable."""


def _ahora() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def ejecutar_prueba(ficha: Ficha, funcion, ctx) -> dict:
    inicio = _ahora()
    try:
        obs = funcion(ctx)
        base = {"estado": obs.estado, "observado": obs.observado, "evidencias": list(obs.evidencias), "motivo": obs.motivo}
    except Bloqueada as e:
        base = {"estado": "bloqueada", "observado": "", "evidencias": [], "motivo": str(e)}
    except Exception as e:  # noqa: BLE001  (cualquier otra excepción es una prueba fallida, no un aprobado ni un bloqueo)
        base = {"estado": "fallida", "observado": f"{e.__class__.__name__}: {e}", "evidencias": [], "motivo": "excepción inesperada durante la prueba"}
    almacen = getattr(ctx, "almacen", None)
    if almacen is not None:  # se conservan las evidencias reunidas aunque la prueba haya fallado
        guardadas = [e["id"] for e in almacen.indice() if e["p"] == ficha.id]
        base["evidencias"] = sorted(set(base["evidencias"]) | set(guardadas))
    return {"p": ficha.id, "titulo": ficha.titulo, **base, "esperado": ficha.esperado, "inicio": inicio, "fin": _ahora(), "viewport": ficha.viewport}


def info_entorno() -> dict:
    def _v(*cmd):
        try:
            return subprocess.run(list(cmd), capture_output=True, text=True, timeout=20).stdout.strip() or "no disponible"
        except Exception:  # noqa: BLE001
            return "no disponible"

    try:
        from importlib.metadata import version

        pw = version("playwright")
    except Exception:  # noqa: BLE001
        pw = "no disponible"
    return {"so": platform.platform(), "python": platform.python_version(), "playwright": pw,
            "docker": _v("docker", "version", "--format", "{{.Server.Version}}")}


def _md_controles(controles: list[dict]) -> str:
    if not controles:
        return ""
    filas = "\n".join(f"| {c['c']} | {c['origen']} | {c['titulo']} | {c['estado']} | {str(c['detalle']).replace('|', '/')[:140]} |" for c in controles)
    return (
        "\n## Controles de regresión\n\n| Control | Origen | Título | Estado | Detalle |\n|---|---|---|---|---|\n"
        + filas
        + "\n"
    )


def _md(registro: dict) -> str:
    v = registro["version"]
    filas = "\n".join(
        f"| {p['p']} | {p['titulo']} | {p['viewport']} | {p['estado']} | {(p['observado'] or p['motivo']).replace('|', '/')[:160]} | {', '.join(p['evidencias'])} |"
        for p in registro["pruebas"]
    )
    adv = "\n".join(f"- {a}" for a in registro["entorno"].get("advertencias", [])) or "- ninguna"
    return f"""# {registro['run']}

- **Versión:** commit `{v['commit_corto']}` en la rama `{v['rama']}`{' (con cambios sin confirmar)' if v['sucio'] else ''}{', etiqueta ' + v['etiqueta'] if v.get('etiqueta') else ''}
- **Inicio:** {registro['inicio']}  **Fin:** {registro['fin']}
- **Ejecutor:** {registro['ejecutor']}
- **Navegador:** {registro['navegador']['nombre']} {registro['navegador']['version']}
- **Entorno:** {json.dumps({k: x for k, x in registro['entorno'].items() if k != 'advertencias'}, ensure_ascii=False)}

**Advertencias del entorno**
{adv}

| Prueba | Título | Viewport | Estado | Observado o motivo | Evidencias |
|---|---|---|---|---|---|
{filas}
{_md_controles(registro['controles'])}"""


def ejecutar_corrida(sistema, run, raiz, fichas, funciones, *, precondiciones_fn, version_fn, crear_contexto,
                     reiniciar_fn=None, restablecer_fn=None, entorno_fn=lambda: {}, advertencias_fn=lambda: [], regresion_fn=None, imagenes_fn=lambda s: {}) -> dict:
    sistema = Path(sistema)
    almacen = Almacen(Path(raiz), run)
    inicio = _ahora()
    version = version_fn(sistema)
    problemas: list[str] = []
    acciones_previas: list[str] = []  # lo que se restauró antes de empezar (se declara en las advertencias)
    if reiniciar_fn:
        try:
            reiniciar_fn(sistema)
        except Exception as e:  # noqa: BLE001
            problemas.append(f"no se pudo dejar el entorno en su estado inicial: {e}")
    elif restablecer_fn:
        try:
            acciones_previas.extend(restablecer_fn(sistema) or [])
        except Exception as e:  # noqa: BLE001
            problemas.append(f"no se pudo restablecer el entorno: {e}")
    if not problemas:
        problemas = list(precondiciones_fn(sistema))

    pruebas: list[dict] = []
    navegador = {"nombre": "chromium", "version": "no usado"}
    if problemas:
        motivo = "precondiciones no cumplidas: " + "; ".join(problemas)
        for pid in sorted(fichas):
            pruebas.append({"p": pid, "titulo": fichas[pid].titulo, "estado": "no_ejecutada", "observado": "", "evidencias": [], "motivo": motivo,
                            "esperado": fichas[pid].esperado, "inicio": _ahora(), "fin": _ahora(), "viewport": fichas[pid].viewport})
    else:
        ctx = crear_contexto(sistema, run, almacen)
        try:
            for pid in sorted(fichas):
                funcion = funciones.get(pid)
                if funcion is None:
                    pruebas.append({"p": pid, "titulo": fichas[pid].titulo, "estado": "no_ejecutada", "observado": "", "evidencias": [],
                                    "motivo": "sin implementación de la prueba en el arnés", "esperado": fichas[pid].esperado,
                                    "inicio": _ahora(), "fin": _ahora(), "viewport": fichas[pid].viewport})
                    continue
                pruebas.append(ejecutar_prueba(fichas[pid], funcion, ctx))
                if pid in DESPUES_DE_CERRAR_SESIONES and hasattr(ctx, "olvidar_sesiones"):
                    ctx.olvidar_sesiones()
            navegador = ctx.navegador_info()
        finally:
            ctx.cerrar()

    controles: list[dict] = []
    if regresion_fn and not problemas:  # al final: el caso 7.11 bloquea la cuenta del dueño unos minutos
        try:
            controles = list(regresion_fn(sistema, almacen))
        except Exception as e:  # noqa: BLE001  (si la regresión no corre, queda bloqueada: nunca se da por aprobada)
            controles = [{"c": "C01", "origen": "regresión", "titulo": "Controles de regresión", "estado": "bloqueada", "detalle": f"{e.__class__.__name__}: {e}", "evidencias": []}]

    entorno_datos = dict(entorno_fn())
    entorno_datos["imagenes"] = imagenes_fn(sistema)  # qué imágenes corrían de verdad (id corto por servicio)
    entorno_datos["advertencias"] = list(advertencias_fn()) + acciones_previas + list(getattr(locals().get("ctx"), "advertencias", []) or [])
    registro = {"run": run, "version": version, "inicio": inicio, "fin": _ahora(), "ejecutor": EJECUTOR, "entorno": entorno_datos,
                "navegador": navegador, "pruebas": pruebas, "evidencias": almacen.indice(), "controles": controles}
    (almacen.carpeta / "registro.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    (almacen.carpeta / "registro.md").write_text(_md(registro), encoding="utf-8")
    hallados = escanear_carpeta(almacen.carpeta)
    if hallados:
        raise SecretosEnEvidencias("; ".join(f"{p.name}: {patron}" for p, patron in hallados))
    return registro


def cargar_funciones() -> dict:
    funciones: dict = {}
    for modulo in MODULOS_PRUEBAS:
        try:
            m = importlib.import_module(f"pruebas.u3.{modulo}")
        except ModuleNotFoundError as e:
            if e.name != f"pruebas.u3.{modulo}":
                raise
            continue
        for nombre, valor in vars(m).items():
            if nombre.startswith("FUNCIONES_") and isinstance(valor, dict):
                funciones.update(valor)
    return funciones


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Ejecuta una corrida del expediente de la Unidad 3")
    ap.add_argument("--run", required=True, help="ID de la corrida (por ejemplo RUN01)")
    ap.add_argument("--sistema", default=str(RAIZ_REPO), help="carpeta del sistema bajo prueba (por defecto, este repositorio)")
    ap.add_argument("--solo", help="pruebas a ejecutar, separadas por comas (por ejemplo P01,P02)")
    ap.add_argument("--sin-reiniciar", action="store_true", help="no reiniciar el entorno (usa el que está levantado)")
    ap.add_argument("--regresion", action="store_true", help="al final, ejecuta los controles de regresión (suites y casos de la Unidad 2)")
    ap.add_argument("--ensayo", action="store_true", help="ensayo: escribe en .ensayo/ y no cuenta para el expediente")
    args = ap.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):  # la consola de Windows (cp1252) no codifica flechas ni algunas tildes
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")

    sistema = Path(args.sistema).resolve()
    raiz = RAIZ_REPO / ".ensayo" if args.ensayo else RAIZ_REPO / "docs" / "unidad3" / "evidencias"
    ids = [x.strip() for x in args.solo.split(",")] if args.solo else sorted(FICHAS)
    desconocidas = [i for i in ids if i not in FICHAS]
    if desconocidas:
        print(f"Pruebas desconocidas: {', '.join(desconocidas)}. Existen: {', '.join(sorted(FICHAS))}", file=sys.stderr)
        return 2

    from pruebas.u3.contexto import Contexto
    from pruebas.u3.regresion import correr_regresion

    try:
        registro = ejecutar_corrida(
            sistema, args.run, raiz, {i: FICHAS[i] for i in ids}, cargar_funciones(),
            precondiciones_fn=entorno.precondiciones, version_fn=entorno.info_version,
            crear_contexto=lambda s, r, a: Contexto(s, r, a, entorno.exportar_ca(s)),
            reiniciar_fn=None if args.sin_reiniciar else entorno.reiniciar,
            restablecer_fn=entorno.restablecer_fallos_pendientes if args.sin_reiniciar else None,
            entorno_fn=info_entorno, advertencias_fn=entorno.advertencias,
            regresion_fn=correr_regresion if args.regresion else None, imagenes_fn=entorno.imagenes,
        )
    except SecretosEnEvidencias as e:
        print(f"CORRIDA NO ENTREGABLE: hay secretos en las evidencias ({e})", file=sys.stderr)
        return 3
    for p in registro["pruebas"]:
        print(f"{p['p']:4} {p['estado']:13} {p['titulo']}  {(p['observado'] or p['motivo'])[:110]}")
    print(f"\nRegistro: {raiz / args.run / 'registro.md'}")
    return 2 if all(p["estado"] == "no_ejecutada" for p in registro["pruebas"]) else 0


if __name__ == "__main__":
    sys.exit(main())
