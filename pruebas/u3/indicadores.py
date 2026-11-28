"""Consolidación de repeticiones y los cuatro indicadores de la Etapa 6.

Regla de consolidación (fijada antes de ejecutar): una prueba distinta es `aprobada` si lo fue en todas las
corridas; si fue aprobada en una y fallida en otra es `intermitente` y cuenta como no aprobada en los
indicadores. Una prueba fallida en alguna corrida es `fallida`; si no hubo fallos pero alguna corrida la dejó
`bloqueada` o `no_ejecutada`, se informa así y no cuenta como aprobada.
"""

from pruebas.u3.nucleo import Estado

EJECUTADAS = {"aprobada", "fallida", "intermitente"}


def consolidar(corridas: list[dict[str, Estado]]) -> dict[str, str]:
    por_prueba: dict[str, set[str]] = {}
    for corrida in corridas:
        for p, estado in corrida.items():
            por_prueba.setdefault(p, set()).add(estado)
    consolidado: dict[str, str] = {}
    for p, estados in por_prueba.items():
        if "fallida" in estados and "aprobada" in estados:
            consolidado[p] = "intermitente"
        elif "fallida" in estados:
            consolidado[p] = "fallida"
        elif "bloqueada" in estados:
            consolidado[p] = "bloqueada"
        elif "no_ejecutada" in estados:
            consolidado[p] = "no_ejecutada"
        else:
            consolidado[p] = "aprobada"
    return consolidado


def _cociente(numerador: int, denominador: int, razon: str) -> dict:
    if denominador == 0:
        return {"numerador": numerador, "denominador": 0, "porcentaje": None, "nota": f"no calculable: {razon}"}
    return {"numerador": numerador, "denominador": denominador, "porcentaje": round(numerador / denominador * 100, 1), "nota": ""}


def calcular(
    planificadas: list[str],
    consolidado: dict[str, str],
    requisitos_en_alcance: list[str],
    requisitos_con_prueba: set[str],
    requisitos_demostrados: set[str],
) -> dict[str, dict]:
    estado = lambda p: consolidado.get(p, "no_ejecutada")  # noqa: E731
    ejecutadas = [p for p in planificadas if estado(p) in EJECUTADAS]
    aprobadas = [p for p in ejecutadas if estado(p) == "aprobada"]
    en_alcance = set(requisitos_en_alcance)
    return {
        "cobertura_diseno": _cociente(len(en_alcance & requisitos_con_prueba), len(en_alcance), "no hay requisitos en alcance"),
        "ejecucion_plan": _cociente(len(ejecutadas), len(planificadas), "no hay pruebas planificadas"),
        "aprobacion_observada": _cociente(len(aprobadas), len(ejecutadas), "no se ejecutó ninguna prueba"),
        "logro_demostrado": _cociente(len(en_alcance & requisitos_demostrados), len(en_alcance), "no hay requisitos en alcance"),
    }
