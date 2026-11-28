"""Generadores de los documentos del expediente a partir de los registros de las corridas (`registro.json`).

Nada de lo que sale de aquí se escribe a mano: el registro consolidado, el índice de evidencias, la matriz de trazabilidad,
la bitácora y la tabla de indicadores se calculan de los datos de las corridas y del repositorio, de modo que regenerarlos
tras una nueva corrida mantiene todo coherente.
"""

import csv
import io
import re
import subprocess
from datetime import datetime
from pathlib import Path

from pruebas.u3 import fichas as modulo_fichas
from pruebas.u3.indicadores import calcular, consolidar

COLUMNAS_TRAZABILIDAD = ["requisito", "flujo", "pantalla", "rol", "servicio o integración", "criterio", "prueba", "ejecución", "evidencia", "conclusión"]
NOMBRES_INDICADORES = {
    "cobertura_diseno": ("Cobertura del diseño", "requisitos en alcance con al menos una prueba / requisitos en alcance"),
    "ejecucion_plan": ("Ejecución del plan", "pruebas ejecutadas / pruebas planificadas"),
    "aprobacion_observada": ("Aprobación observada", "pruebas aprobadas / pruebas ejecutadas"),
    "logro_demostrado": ("Logro demostrado", "requisitos en alcance con todas sus pruebas aprobadas y conclusión plena / requisitos en alcance"),
}


def _md_celda(texto: object) -> str:
    return str(texto).replace("|", "/").replace("\n", " ").strip()


def consolidado_de(runs: list[dict]) -> dict[str, str]:
    return consolidar([{p["p"]: p["estado"] for p in r["pruebas"]} for r in runs])


def requisitos_con_prueba(fichas: dict) -> set[str]:
    return {r for f in fichas.values() for r in f.requisitos}


def requisitos_demostrados(fichas: dict, consolidado: dict[str, str], excluir=frozenset()) -> set[str]:
    """Un requisito está demostrado si tiene pruebas y todas quedaron `aprobada` en el consolidado, y ninguna conclusión que lo
    cubre quedó limitada a parcial (`excluir`): un requisito parcial no cuenta."""
    demostrados = set()
    for r in requisitos_con_prueba(fichas):
        pruebas = [p for p, f in fichas.items() if r in f.requisitos]
        if r not in excluir and pruebas and all(consolidado.get(p) == "aprobada" for p in pruebas):
            demostrados.add(r)
    return demostrados


def indicadores_de(runs: list[dict], fichas: dict, alcance: list[str], excluir=frozenset()) -> dict[str, dict]:
    consolidado = consolidado_de(runs)
    return calcular(sorted(fichas), consolidado, alcance, requisitos_con_prueba(fichas), requisitos_demostrados(fichas, consolidado, excluir))


# ---------------------------------------------------------------------------------------------- tablas
def _fecha(iso: str) -> str:
    return iso[:16].replace("T", " ") if iso else ""


def registro_consolidado_md(runs: list[dict], consolidar_solo: list[str] | None = None) -> str:
    """`consolidar_solo`: nombres de las corridas que entran al consolidado (la línea base se muestra pero no se mezcla)."""
    consolidado = consolidado_de([r for r in runs if consolidar_solo is None or r["run"] in consolidar_solo])
    cabecera = "\n".join(
        f"- **{r['run']}**: commit `{r['version']['commit_corto']}` en `{r['version']['rama']}`"
        f"{' (con cambios sin confirmar)' if r['version'].get('sucio') else ''}{', etiqueta ' + r['version']['etiqueta'] if r['version'].get('etiqueta') else ''}; "
        f"{_fecha(r['inicio'])} a {_fecha(r['fin'])}; ejecutor {r['ejecutor']}; {r['navegador']['nombre']} {r['navegador']['version']}"
        for r in runs
    )
    ids = sorted({p["p"] for r in runs for p in r["pruebas"]})
    estado = lambda r, p: next((x["estado"] for x in r["pruebas"] if x["p"] == p), "—")  # noqa: E731
    titulo = lambda p: next((x["titulo"] for r in runs for x in r["pruebas"] if x["p"] == p), "")  # noqa: E731
    filas = "\n".join(f"| {p} | {_md_celda(titulo(p))} | " + " | ".join(estado(r, p) for r in runs) + f" | {consolidado.get(p, '—')} |" for p in ids)
    columnas = " | ".join(r["run"] for r in runs)
    md = f"""# Registro de ejecuciones

Regla de consolidación (fijada antes de ejecutar): una prueba es `aprobada` si lo fue en todas las corridas; aprobada en una y fallida en
otra es `intermitente` y cuenta como no aprobada; si falló en alguna es `fallida`; si no falló pero alguna corrida la dejó `bloqueada` o
`no_ejecutada`, se informa así y no cuenta como aprobada.

{cabecera}

| Prueba | Título | {columnas} | Consolidado (versión final) |
|---|---|{'---|' * len(runs)}---|
{filas}
"""
    controles: dict[str, dict] = {}
    for r in runs:
        for c in r.get("controles", []):
            controles.setdefault(c["c"], {"origen": c["origen"], "titulo": c.get("titulo", ""), "estados": {}})["estados"][r["run"]] = c["estado"]
    if controles:
        filas_c = "\n".join(f"| {c} | {_md_celda(d['origen'])} | " + " | ".join(d["estados"].get(r["run"], "—") for r in runs) + " |" for c, d in controles.items())
        md += f"\n## Controles de regresión\n\n| Control | Origen | {columnas} |\n|---|---|{'---|' * len(runs)}\n{filas_c}\n"
    return md


def indice_evidencias_md(runs: list[dict]) -> str:
    filas = []
    for r in runs:
        for e in r["evidencias"]:
            filas.append(f"| {r['run']}/{e['id']} | {e['p']} | {e['tipo']} | [{Path(e['ruta']).name}](evidencias/{e['ruta']}) | `evidencias/{e['ruta']}` | {e.get('rid') or ''} | {_md_celda(e.get('descripcion', ''))} |")
    return "# Índice de evidencias\n\nEl ID de evidencia se repite entre corridas (E001 existe en cada una), por eso se califica con la corrida: `RUN01/E001`.\n\n" \
           "| ID | Prueba | Tipo | Archivo | Ruta | X-Request-Id | Descripción |\n|---|---|---|---|---|---|---|\n" + "\n".join(filas) + "\n"


# ---------------------------------------------------------------------------------------------- trazabilidad
def _rangos(ids: list[str]) -> str:
    numeros = sorted(int(re.sub(r"\D", "", i)) for i in ids)
    partes, inicio, anterior = [], None, None
    for n in numeros:
        if inicio is None:
            inicio = anterior = n
        elif n == anterior + 1:
            anterior = n
        else:
            partes.append((inicio, anterior))
            inicio = anterior = n
    if inicio is not None:
        partes.append((inicio, anterior))
    return ", ".join(f"E{a:03d}" if a == b else f"E{a:03d}–E{b:03d}" for a, b in partes)


def _unicos(valores) -> str:
    vistos: list[str] = []
    for v in valores:
        if v and v not in vistos:
            vistos.append(v)
    return "; ".join(vistos)


def _conclusion(estado: str | None, criterio: str, corridas: int) -> str:
    if estado is None:
        return "Sin ejecución: no hay resultado para esta prueba."
    return {
        "aprobada": f"Cumple: {criterio} se comprobó y quedó aprobada en las {corridas} ejecución(es).",
        "fallida": "No cumple: la prueba falló en al menos una ejecución (ver registro de ejecuciones e incidencias).",
        "intermitente": "Intermitente: aprobada en unas ejecuciones y fallida en otras; no cuenta como aprobada.",
        "bloqueada": "Bloqueada: no se pudo ejecutar; el requisito no queda demostrado.",
        "no_ejecutada": "No ejecutada: sin resultado; el requisito no queda demostrado.",
    }[estado]


def trazabilidad_csv(fichas: dict, flujos: dict, resultados_consolidados: dict[str, str], runs: list[dict],
                     flujos_por_prueba: dict | None = None, controles_por_requisito: dict | None = None) -> str:
    flujos_por_prueba = modulo_fichas.FLUJOS_POR_PRUEBA if flujos_por_prueba is None else flujos_por_prueba
    controles_por_requisito = modulo_fichas.CONTROLES if controles_por_requisito is None else controles_por_requisito
    salida = io.StringIO()
    w = csv.DictWriter(salida, fieldnames=COLUMNAS_TRAZABILIDAD, lineterminator="\n")
    w.writeheader()

    for p in sorted(fichas):
        f = fichas[p]
        fl = [flujos[x] for x in flujos_por_prueba.get(p, []) if x in flujos]
        ejecucion = "; ".join(f"{r['run']} {x['estado']}" for r in runs for x in r["pruebas"] if x["p"] == p)
        evidencia = "; ".join(f"{r['run']}: {_rangos(x['evidencias'])}" for r in runs for x in r["pruebas"] if x["p"] == p and x["evidencias"])
        ca = f.criterio.split(":")[0]
        conclusion = _conclusion(resultados_consolidados.get(p), ca, sum(1 for r in runs if any(x["p"] == p for x in r["pruebas"])))
        for requisito in f.requisitos:
            w.writerow({
                "requisito": requisito,
                "flujo": _unicos(f"{k} {flujos[k]['nombre']}" for k in flujos_por_prueba.get(p, []) if k in flujos),
                "pantalla": _unicos(x["pantalla"] for x in fl), "rol": _unicos(x["rol"] for x in fl), "servicio o integración": _unicos(x["servicios"] for x in fl),
                "criterio": ca, "prueba": p, "ejecución": ejecucion or "sin ejecución", "evidencia": evidencia, "conclusión": conclusion,
            })

    en_pruebas = requisitos_con_prueba(fichas)
    for requisito, origenes in sorted(controles_por_requisito.items()):
        if requisito in en_pruebas:
            continue
        ejecutados, sin_control = [], []
        for origen in origenes:
            encontrados = [(r["run"], c) for r in runs for c in r.get("controles", []) if c["origen"] in origen]
            (ejecutados if encontrados else sin_control).extend(encontrados or [origen])
        ejecucion = "; ".join(f"{run} {c['c']} {c['estado']}" for run, c in ejecutados) or "sin control ejecutado en las corridas"
        evidencia = "; ".join(f"{run}: {_rangos(c['evidencias'])}" for run, c in ejecutados if c.get("evidencias"))
        if ejecutados and all(c["estado"] == "aprobada" for _, c in ejecutados):
            conclusion = "Cubierto por control de regresión (no por una prueba profunda de integración): controles aprobados."
        elif any(c["estado"] != "aprobada" for _, c in ejecutados):
            conclusion = "No cumple: un control de regresión no quedó aprobado."
        else:
            conclusion = "No demostrado: ni prueba ni control automático ejecutado."
        if sin_control:
            conclusion += " Orígenes declarados sin ejecución automática en la corrida: " + "; ".join(sin_control) + "."
        w.writerow({"requisito": requisito, "flujo": "—", "pantalla": "—", "rol": "—", "servicio o integración": "—", "criterio": "—", "prueba": "—",
                    "ejecución": ejecucion, "evidencia": evidencia, "conclusión": conclusion})
    return salida.getvalue()


# ---------------------------------------------------------------------------------------------- bitácora
def _componente(ruta: str) -> str:
    partes = ruta.split("/")
    if len(partes) == 1:
        return "raíz"
    if partes[0] == "servicios" and len(partes) > 2:
        return f"servicios/{partes[1]}"
    return partes[0]


def bitacora_md(sistema: Path, desde: str) -> str:
    """Commits desde una fecha (`2026-11-01`) o desde un commit/etiqueta, en orden cronológico, con los archivos por componente."""
    rango = [f"{desde}..HEAD"] if re.fullmatch(r"[0-9a-f]{7,40}", desde) else [f"--since={desde}"]
    texto = subprocess.run(["git", "log", "--format=%x1e%H%x1f%aI%x1f%s", "--name-only", *rango], cwd=sistema, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
    commits = []
    for bloque in texto.split("\x1e")[1:]:
        cabecera, *archivos = bloque.strip("\n").split("\n")
        sha, fecha, mensaje = cabecera.split("\x1f")
        commits.append((datetime.fromisoformat(fecha), sha[:7], mensaje, [a for a in archivos if a.strip()]))
    commits.sort(key=lambda c: c[0])
    filas = []
    for fecha, sha, mensaje, archivos in commits:
        por_componente: dict[str, list[str]] = {}
        for a in archivos:
            por_componente.setdefault(_componente(a), []).append(Path(a).name)
        detalle = "<br>".join(f"**{c}**: {', '.join(n[:4])}{f' (+{len(n) - 4} más)' if len(n) > 4 else ''}" for c, n in por_componente.items())
        filas.append(f"| {fecha.isoformat(timespec='minutes')} | `{sha}` | {_md_celda(mensaje)} | {detalle} |  |  |")
    return ("# Bitácora de cambios\n\nGenerada del historial de git (`pruebas/u3/informes.py`). Las dos últimas columnas se completan a mano cuando el cambio altera un contrato.\n\n"
            "| Fecha | Commit | Mensaje | Componentes y archivos | Diferencia de contrato | Siguiente acción |\n|---|---|---|---|---|---|\n" + "\n".join(filas) + "\n")


# ---------------------------------------------------------------------------------------------- indicadores
def tabla_indicadores_md(ind: dict[str, dict]) -> str:
    filas = []
    for clave, (nombre, formula) in NOMBRES_INDICADORES.items():
        d = ind[clave]
        valor = f"{d['numerador']} / {d['denominador']}"
        pct = f"{d['porcentaje']:.1f} %".replace(".", ",") if d["porcentaje"] is not None else "—"
        filas.append(f"| {nombre} | {formula} | {valor} | {pct} | {d['nota']} |")
    return "| Indicador | Fórmula | Valor | Porcentaje | Nota |\n|---|---|---|---|---|\n" + "\n".join(filas) + "\n"
