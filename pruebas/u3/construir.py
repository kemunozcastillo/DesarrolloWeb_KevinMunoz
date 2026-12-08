"""Construye los documentos del expediente (docs/unidad3) a partir de los registros de las corridas.

    python -m pruebas.u3.construir                      usa RUN00-base como línea base y el resto de RUNxx como versión final
    python -m pruebas.u3.construir --base RUN00-base --desde ce243f3

Genera: registro-ejecuciones.md, indice-evidencias.md, trazabilidad.csv, bitacora.md e informe.md (desde `informe.plantilla.md`,
sustituyendo los marcadores `{{...}}` por tablas calculadas). Si no hay corridas, falla: no inventa resultados.
"""

import json
import re
import sys
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[2]
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from pruebas.u3.fichas import ALCANCE, CONTROLES, FICHAS, FLUJOS, FLUJOS_POR_PRUEBA, REQUISITOS  # noqa: E402
from pruebas.u3.informes import (  # noqa: E402
    bitacora_md,
    consolidado_de,
    indice_evidencias_md,
    indicadores_de,
    registro_consolidado_md,
    requisitos_demostrados,
    tabla_indicadores_md,
    trazabilidad_csv,
)

DOCS = RAIZ_REPO / "docs" / "unidad3"
NL = "\n"
CABECERA_CRITERIOS = "| Criterio | Prueba | Recorrido | Escenario | Viewport | Requisitos | Criterio de aceptación |\n|---|---|---|---|---|---|---|\n"
CABECERA_ENTORNO = "| Elemento | Valor |\n|---|---|\n"
ORDEN_RESULTADO = {"no demostrada": 0, "parcialmente demostrada": 1, "demostrada": 2}

# Conclusiones que el informe sostiene. El resultado NO se escribe aquí: se deriva de las pruebas (todas aprobadas => demostrada;
# algunas => parcialmente demostrada; ninguna => no demostrada) y `techo` lo limita cuando la evidencia no puede llegar más lejos.
CONCLUSIONES: list[dict] = [
    {"id": "K01", "afirmacion": "Un cliente completa una compra desde la interfaz (armar, confirmar, pagar, ver el pedido pagado) y el pedido, el pago, la venta, la reserva y el stock quedan consistentes en MongoDB.",
     "requisitos": ["R02", "R04", "R07", "R08", "R16"], "pruebas": ["P01", "P02"], "techo": "demostrada",
     "limite": "Un bowl de una receta, retiro en local, cuenta de demostración; pasarela simulada (el resultado vale para el contrato simulado, no para el proveedor real); móvil emulado.",
     "riesgo": "Promociones, despacho a domicilio y otros medios de pago no tienen prueba profunda.", "accion": "Agregar una prueba profunda de promoción y de despacho a domicilio."},
    {"id": "K02", "afirmacion": "El servidor calcula el total y el monto cobrado: un precio o monto alterado por el cliente se ignora, y una notificación de pago sin firma o con firma falsa se rechaza sin cambiar el pedido.",
     "requisitos": ["R08", "R15", "R16"], "pruebas": ["P03"], "techo": "demostrada",
     "limite": "Solo las alteraciones probadas (precio y total del pedido, monto del pago, firma ausente y firma falsa); no es una prueba de penetración.",
     "riesgo": "Otras manipulaciones del cuerpo de la solicitud no se probaron.", "accion": "Ampliar con una prueba por campo manipulable."},
    {"id": "K03", "afirmacion": "Cuando no alcanza el stock, el pedido se rechaza con un mensaje comprensible y no queda ningún pedido ni reserva.",
     "requisitos": ["R15", "R16"], "pruebas": ["P04"], "techo": "demostrada",
     "limite": "Un producto con stock 1 y un pedido de 2 unidades; una sola cuenta.", "riesgo": "La competencia entre dos compras simultáneas por la última unidad no se probó.", "accion": "Prueba concurrente de la última unidad."},
    {"id": "K04", "afirmacion": "Repetir la misma solicitud (mismas claves de idempotencia) o la misma notificación de pago no duplica el pedido, el pago, la venta ni el cambio de estado.",
     "requisitos": ["R08", "R16"], "pruebas": ["P05"], "techo": "demostrada",
     "limite": "Repeticiones secuenciales, no simultáneas.", "riesgo": "Repeticiones en paralelo no se probaron.", "accion": "Prueba con solicitudes simultáneas."},
    {"id": "K05", "afirmacion": "Anular un pedido pagado lo deja ANULADO, anula la venta, devuelve el pago y libera la reserva y el stock.",
     "requisitos": ["R11", "R16"], "pruebas": ["P06"], "techo": "demostrada",
     "limite": "Anulación hecha por la dueña del pedido, con pago aprobado en la pasarela simulada; la devolución vale para el contrato simulado.", "riesgo": "Anulación por el administrador y pedidos en preparación no tienen prueba profunda.", "accion": "Agregar esos dos escenarios."},
    {"id": "K06", "afirmacion": "La pantalla del pedido, la API REST, la consulta GraphQL (pedidos, pagos e inventario) y MongoDB muestran los mismos datos, y el pedido persiste en una sesión nueva.",
     "requisitos": ["R14", "R18"], "pruebas": ["P07", "P13"], "techo": "demostrada",
     "limite": "Pedido pagado de un bowl; el viewport móvil es una emulación.", "riesgo": "Pedidos con varias líneas o con promoción no se compararon campo a campo.", "accion": "Comparar un pedido con varias líneas."},
    {"id": "K07", "afirmacion": "El acceso a un pedido está protegido: otra clienta recibe 404 sin datos (REST) y null (GraphQL) sin alterar el pedido, quien no tiene sesión recibe 401 y la interfaz lo lleva a ingresar, y una sesión perdida vuelve a ingresar con un aviso.",
     "requisitos": ["R15"], "pruebas": ["P08", "P09", "P10"], "techo": "demostrada",
     "limite": "Dos cuentas de demostración; la sesión se pierde reiniciando el servicio de autenticación (no por vencimiento de tiempo).", "riesgo": "Vencimiento por inactividad no se probó con espera real.", "accion": "Probar el vencimiento por inactividad con un tiempo corto configurado."},
    {"id": "K08", "afirmacion": "GraphQL rechaza una consulta que supera el costo permitido y una página de más de 50 elementos, sin devolver datos.",
     "requisitos": ["R18"], "pruebas": ["P11"], "techo": "demostrada",
     "limite": "Una consulta costosa y una página de 51.", "riesgo": "Otras formas de consulta abusiva (alias repetidos, profundidad) no se probaron.", "accion": "Ampliar los casos de abuso."},
    {"id": "K09", "afirmacion": "Si una dependencia cae, el sistema responde de forma controlada y se recupera: con pagos detenido la pantalla del pedido avisa sin inventar pagos, y con Vault desconectado el catálogo responde 503 y vuelve a 200 al reconectar.",
     "requisitos": ["R17"], "pruebas": ["P12", "P16"], "techo": "demostrada",
     "limite": "Caída total y breve de un servicio a la vez; no se probaron lentitud, cortes parciales ni caídas simultáneas.", "riesgo": "Otras dependencias (Mongo, ActiveMQ) no se probaron.", "accion": "Pruebas de caída de Mongo y de ActiveMQ."},
    {"id": "K10", "afirmacion": "Cocina y despacho solo pueden hacer lo suyo: el flujo completo funciona con los roles correctos y deja al actor en el historial, y los roles cruzados reciben 403 sin cambiar el pedido.",
     "requisitos": ["R06", "R09", "R10", "R15"], "pruebas": ["P14", "P15"], "techo": "demostrada",
     "limite": "Un pedido con despacho a domicilio y los roles de demostración.", "riesgo": "Retiro en local y el rol administrador en estas pantallas no tienen prueba profunda.", "accion": "Agregar el flujo de retiro."},
    {"id": "K11", "afirmacion": "Las pantallas del recorrido de compra y de consulta no se desbordan horizontalmente en un móvil emulado y completan las mismas acciones que en escritorio.",
     "requisitos": ["R19"], "pruebas": ["P02", "P13"], "techo": "parcialmente demostrada",
     "limite": "Emulación de Chromium (390×812): no es un teléfono real ni otro motor de navegador; el protocolo manual (`responsive-manual.md`) queda pendiente de ejecutar.", "riesgo": "Comportamiento en dispositivos y navegadores reales.", "accion": "Ejecutar el protocolo manual en un teléfono real."},
    {"id": "K12", "afirmacion": "Los requisitos de catálogo, registro, mantenedores y reportes siguen cumpliéndose tras la integración, según los controles de regresión de la Unidad 2.",
     "requisitos": ["R01", "R05", "R12", "R13"], "pruebas": [], "controles": True, "techo": "parcialmente demostrada",
     "limite": "Son controles ya existentes (suites y casos de punta a punta), no pruebas diseñadas para esta evaluación; verifican contratos de API y reglas, no la pantalla completa. La descarga de CSV se arma en el navegador y no tiene control automático.", "riesgo": "Las pantallas de administración y de registro no tienen recorrido propio.", "accion": "Agregar recorridos profundos de administración y de registro."},
    {"id": "K14", "afirmacion": "El despacho gratis se concede según la distancia real de la dirección al local (3 km) y no según la comuna: se rechaza, con los kilómetros, a quien queda más lejos; se acepta a quien queda dentro aunque su comuna no figurara en la lista anterior; una dirección que no se puede ubicar no recibe despacho; y el formulario de registro lo avisa con la distancia.",
     "requisitos": ["R07"], "pruebas": ["P17"], "techo": "parcialmente demostrada",
     "limite": "La ubicación la hace un geocodificador de demostración (11 calles con coordenadas aproximadas), un doble de prueba declarado: quedan probadas la regla y el servicio, no la precisión de un proveedor real de mapas; distancia en línea recta.", "riesgo": "Las direcciones fuera de esas calles no reciben despacho, y no se midió la cobertura con direcciones reales.", "accion": "Conectar un proveedor de geocodificación real detrás de la misma interfaz y repetir P17 con direcciones reales."},
    {"id": "K15", "afirmacion": "Cada componente accede solo a sus propios certificados, claves y tokens, y el broker ActiveMQ exige identidad y permisos por cola sin romper la compra: ningún contenedor ve archivos de otro, la lectura cruzada se deniega, el broker rechaza la conexión anónima y al notificador cuando intenta publicar, y el notificador sigue consumiendo los avisos de los pedidos pagados.",
     "requisitos": ["R20"], "pruebas": ["P18"], "techo": "demostrada",
     "limite": "Docker Compose local con volúmenes y subpath; dentro de cada carpeta los archivos son legibles (644) porque cada imagen corre con otro usuario; la clave del almacén de ActiveMQ no pasa por Vault; no se probó un orquestador real.", "riesgo": "Un componente comprometido sigue pudiendo leer sus propios secretos (es lo esperable), y no se prueban Docker secrets ni Kubernetes.", "accion": "Pasar la clave del almacén del broker por Vault y repetir P18 en un orquestador con secretos montados por servicio."},
    {"id": "K13", "afirmacion": "Las promociones armables (combo con bebida, dúo de bowls) funcionan integradas con el backend.",
     "requisitos": ["R03"], "pruebas": [], "sin_evidencia": True, "techo": "no demostrada",
     "limite": "No hay prueba ni control automático de promociones: solo el análisis estático de contratos (`contratos.md`) comprueba que las rutas que usa la pantalla existen en el gateway.", "riesgo": "Una promoción mal calculada o que no se pueda agregar al carrito no se detectaría.", "accion": "Agregar una prueba profunda de promoción (armar, agregar, confirmar y pagar)."},
]


CAMBIOS_DE_PROTOCOLO = [
    ("Versión 3: P17, P18 y R20", "Se agregan, antes de ejecutar la serie final, las pruebas P17 (despacho por distancia) y P18 (mínimo privilegio en montajes y broker) y el requisito R20, porque la versión final incorpora las mejoras C5 y C8 de la recuperación de la Evaluación 2 y deben tener criterios y pruebas propios. Es una ampliación: no cambia ningún criterio anterior.", "Antes de ejecutar la serie final"),
    ("CA15 (P15)", "La versión 1 esperaba 403 también cuando un cliente pide `GET /pedidos?cola=cocina`. El servicio de pedidos filtra por dueña (el cliente recibe 200 con solo sus propios pedidos): la protección que exige R15 se cumple y el 403 era un error del criterio, no del sistema. La versión 2 exige 403 para despacho y cocina, y que el cliente reciba solo sus pedidos y ninguno ajeno.", "Antes de toda ejecución oficial"),
    ("CA14 (P14)", "Se precisó que el historial guarda al actor como «Nombre (Rol)» (por ejemplo «Francisca Lagos (Cocina)»), no solo el rol, y que se exige el chofer asignado. La aclaración del actor no cambia lo que se exige; el chofer lo hace algo más estricto.", "Antes de toda ejecución oficial"),
    ("CA08 (P08)", "La versión 1 decía que el log del backend «deja constancia del permiso». La revisión final observó que la línea `PERMISO` del log también aparece en operaciones permitidas, así que no distingue la denegación por propiedad. La versión 2 exige la verificación de identidad **y** la respuesta 404 de ese pedido en el log del backend.", "Tras la revisión final; la serie 1 de corridas se hizo con el texto anterior"),
]


def escribir_protocolos(destino: Path = DOCS) -> None:
    from pruebas.u3.fichas import ficha_md

    carpeta = destino / "protocolos"
    carpeta.mkdir(parents=True, exist_ok=True)
    for p, f in FICHAS.items():
        (carpeta / f"{p}.md").write_text(ficha_md(f), encoding="utf-8")
    filas = NL.join(f"| [{p}]({p}.md) | {f.titulo} | {f.flujo} | {f.tipo} | {f.viewport} | {', '.join(f.requisitos)} |" for p, f in sorted(FICHAS.items()))
    cambios = NL.join(f"| {c} | {m} | {cuando} |" for c, m, cuando in CAMBIOS_DE_PROTOCOLO)
    (carpeta / "README.md").write_text(
        "# Protocolo de pruebas (versión 3)" + NL + NL
        + "Estas fichas se escribieron **antes de ejecutar** las corridas oficiales de la Unidad 3 (P17 y P18 antes de la serie final). Son la fuente (`pruebas/u3/fichas.py`) y su copia legible, regenerada con `python -m pruebas.u3.construir --protocolos`. "
        + "Los criterios de aceptación no se modifican para convertir un fallo en aprobación; si un criterio tenía un error, el cambio se registra aquí con su motivo." + NL + NL
        + "| Prueba | Título | Flujo | Tipo | Viewport | Requisitos |" + NL + "|---|---|---|---|---|---|" + NL + filas + NL + NL
        + "## Cambios respecto de la versión 1" + NL + NL
        + "La versión 1 quedó confirmada en git (`U3: protocolo v1`). Los cambios de CA14 y CA15 se hicieron al preparar los ensayos, antes de cualquier corrida oficial; el de CA08 se hizo tras la revisión final, antes de repetir las corridas oficiales (la serie 1, hecha con el texto anterior, se conserva en `evidencias/serie1/` y no entra a los indicadores). Ninguna corrida oficial se hizo con la versión 1." + NL + NL
        + "| Criterio | Qué cambió y por qué | Cuándo |" + NL + "|---|---|---|" + NL + cambios + NL,
        encoding="utf-8",
    )


def cargar_corridas(carpeta_evidencias: Path) -> list[dict]:
    corridas = []
    for registro in sorted(carpeta_evidencias.glob("RUN*/registro.json")):
        corridas.append(json.loads(registro.read_text(encoding="utf-8")))
    return corridas


def derivar_resultado(conclusion: dict, consolidado: dict[str, str], controles_aprobados: bool | None = None) -> str:
    pruebas = conclusion["pruebas"]
    if pruebas:
        aprobadas = [p for p in pruebas if consolidado.get(p) == "aprobada"]
        derivado = "demostrada" if len(aprobadas) == len(pruebas) else "parcialmente demostrada" if aprobadas else "no demostrada"
    else:
        derivado = "parcialmente demostrada" if controles_aprobados else "no demostrada"
    techo = conclusion.get("techo", "demostrada")
    return derivado if ORDEN_RESULTADO[derivado] <= ORDEN_RESULTADO[techo] else techo


def _evidencias_de(runs: list[dict], pruebas: list[str]) -> str:
    partes = []
    for r in runs:
        ids = sorted(e["id"] for e in r["evidencias"] if e["p"] in pruebas)
        if ids:
            partes.append(f"{r['run']}: {ids[0]}–{ids[-1]} ({len(ids)})")
    return "; ".join(partes)


def requisitos_no_demostrados_por_conclusion(consolidado: dict[str, str], controles_aprobados: bool | None = None) -> set[str]:
    """Requisitos cubiertos por pruebas cuya conclusión quedó por debajo de «demostrada» (techo o pruebas sin aprobar)."""
    return {r for k in CONCLUSIONES if k["pruebas"] and derivar_resultado(k, consolidado, controles_aprobados) != "demostrada" for r in k["requisitos"]}


def matriz_conclusiones_md(runs: list[dict], consolidado: dict[str, str]) -> str:
    controles_ok = all(c["estado"] == "aprobada" for r in runs for c in r.get("controles", [])) and any(r.get("controles") for r in runs)
    filas = []
    for k in CONCLUSIONES:
        resultado = derivar_resultado(k, consolidado, controles_ok if k.get("controles") else None)
        ejecuciones = "; ".join(f"{p}: " + " / ".join(x["estado"] for r in runs for x in r["pruebas"] if x["p"] == p) for p in k["pruebas"]) or ("sin prueba ni control" if k.get("sin_evidencia") else "controles de regresión")
        evidencias = _evidencias_de(runs, k["pruebas"]) or ("—" if k.get("sin_evidencia") else "ver registro de controles")
        filas.append(f"| {k['id']} | {k['afirmacion']} | {', '.join(k['requisitos'])} | {', '.join(FICHAS[p].criterio.split(':')[0] for p in k['pruebas']) or '—'} | "
                     f"{', '.join(k['pruebas']) or '—'} ({ejecuciones}) | {evidencias} | **{resultado}** | {k['limite']} | {k['riesgo']} | {k['accion']} |")
    return ("| ID | Afirmación | Requisitos | Criterios | Pruebas y resultados por corrida | Evidencias | Resultado | Límite de validez | Riesgo pendiente | Próxima acción |\n"
            "|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(filas) + "\n")


def tabla_flujos_md() -> str:
    usados = {}
    for p, fs in FLUJOS_POR_PRUEBA.items():
        for f in fs:
            usados.setdefault(f, []).append(p)
    filas = []
    for k, v in FLUJOS.items():
        prioridad = "Alta" if v["critico"] else ("Media" if v["riesgo"] in ("alto", "medio") else "Baja")
        cobertura = ", ".join(usados.get(k, [])) or "controles de regresión y pantallas"
        filas.append(f"| {k} | {v['nombre']} | {v['pantalla']} | {v['rol']} | {v['servicios']} | {v['riesgo']} | {prioridad} | {v['justificacion']} | {v['estado_inicial']} | {cobertura} |")
    return ("| ID | Flujo | Pantalla | Rol | Servicios | Riesgo | Prioridad | Por qué | Estado inicial | Pruebas que lo recorren |\n|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(filas) + "\n")


def tabla_resultados_md(runs: list[dict], consolidado: dict[str, str]) -> str:
    cab = " | ".join(r["run"] for r in runs)
    filas = []
    for p in sorted(FICHAS):
        estados = " | ".join(next((x["estado"] for x in r["pruebas"] if x["p"] == p), "—") for r in runs)
        filas.append(f"| {p} | {FICHAS[p].titulo} | {FICHAS[p].tipo} | {FICHAS[p].viewport} | {estados} | {consolidado.get(p, '—')} |")
    return f"| Prueba | Título | Tipo | Viewport | {cab} | Consolidado |\n|---|---|---|---|{'---|' * len(runs)}---|\n" + "\n".join(filas) + "\n"


def tabla_requisitos_md(fichas: dict, consolidado: dict[str, str], runs: list[dict] | None = None, excluidos=frozenset()) -> str:
    demostrados = requisitos_demostrados(fichas, consolidado, excluidos)
    filas = []
    for r in ALCANCE:
        pruebas = [p for p, f in fichas.items() if r in f.requisitos]
        ejecutados = any(c["origen"] in origen for run in (runs or []) for c in run.get("controles", []) for origen in CONTROLES.get(r, []))
        estado = "demostrado por pruebas" if r in demostrados else ("con pruebas, solo parcialmente demostrado" if pruebas and r in excluidos else "con pruebas, no demostrado" if pruebas else "solo controles de regresión" if ejecutados else "sin prueba ni control automático")
        filas.append(f"| {r} | {REQUISITOS[r]} | {', '.join(pruebas) or '—'} | {estado} |")
    return "| Requisito | Descripción | Pruebas | Estado |\n|---|---|---|---|\n" + "\n".join(filas) + "\n"


def tabla_criterios_md() -> str:
    filas = []
    for p in sorted(FICHAS):
        f = FICHAS[p]
        ca, _, texto = f.criterio.partition(": ")
        filas.append(f"| {ca} | {p} | {f.flujo} | {f.tipo} | {f.viewport} | {', '.join(f.requisitos)} | {texto.replace('|', '/')} |")
    return CABECERA_CRITERIOS + NL.join(filas) + NL


def ficha_entorno_md(r: dict) -> str:
    e, v = r["entorno"], r["version"]
    filas = [("Sistema operativo", e.get("so", "no disponible")), ("Python", e.get("python", "no disponible")), ("Playwright", e.get("playwright", "no disponible")),
             ("Navegador", f"{r['navegador']['nombre']} {r['navegador']['version']}"), ("Docker (servidor)", e.get("docker", "no disponible")),
             ("Commit de la última corrida (RUN02)", f"`{v['commit']}` ({v['rama']})"), ("Zona horaria de los registros", r["inicio"][19:] or "no disponible"),
             ("Imágenes de los contenedores (id corto)", ", ".join(f"{k.removeprefix('poke-fresh-')}: {v}" for k, v in sorted(e.get("imagenes", {}).items())) or "no registradas")]
    adv = list(e.get("advertencias", []))
    tabla = CABECERA_ENTORNO + NL.join(f"| {k} | {_c(x)} |" for k, x in filas) + NL
    return tabla + (NL + "Advertencias del entorno registradas en la corrida:" + NL + NL + NL.join(f"- {a}" for a in adv) + NL if adv else "")


def _c(x: object) -> str:
    return str(x).replace("|", "/")


def sustituir(plantilla: str, valores: dict[str, str]) -> str:
    """Reemplaza `{{CLAVE}}`; una clave sin valor es un error (no se deja un marcador a medias en el informe)."""
    faltan = sorted(set(re.findall(r"\{\{([A-Z_]+)\}\}", plantilla)) - set(valores))
    if faltan:
        raise KeyError(f"la plantilla usa marcadores sin valor: {', '.join(faltan)}")
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: valores[m.group(1)], plantilla)


def _parte(destino: Path, nombre: str) -> str:
    """Texto escrito a mano tras ver los resultados (análisis y narrativa); vive en docs/unidad3/partes/."""
    ruta = destino / "partes" / nombre
    if not ruta.exists():
        raise SystemExit(f"Falta {ruta}: el análisis de los resultados lo escribe una persona después de ver las corridas.")
    return ruta.read_text(encoding="utf-8").strip() + "\n"


def info_corrida(r: dict) -> str:
    v = r["version"]
    return (f"| {r['run']} | `{v['commit_corto']}` | {'worktree de ce243f3 (HEAD desprendido; origen: logs-de-seguridad)' if v['rama'] == 'HEAD' else v['rama']}{' (con cambios sin confirmar)' if v.get('sucio') else ''} | {r['inicio'][:19].replace('T', ' ')} ({r['inicio'][19:]}) | "
            f"{r['navegador']['nombre']} {r['navegador']['version']} | {sum(1 for p in r['pruebas'] if p['estado'] == 'aprobada')}/{len(r['pruebas'])} | "
            f"{sum(1 for c in r.get('controles', []) if c['estado'] == 'aprobada')}/{len(r.get('controles', []))} |")


def construir(base: str = "RUN00-base", desde: str = "ce243f3", destino: Path = DOCS) -> None:
    evidencias = destino / "evidencias"
    todas = cargar_corridas(evidencias)
    if not todas:
        raise SystemExit("No hay corridas en docs/unidad3/evidencias: no se genera el expediente sin resultados reales.")
    finales = [r for r in todas if r["run"] != base]
    linea_base = [r for r in todas if r["run"] == base]
    consolidado = consolidado_de(finales)
    excluidos = requisitos_no_demostrados_por_conclusion(consolidado)
    ind = indicadores_de(finales, FICHAS, ALCANCE, excluidos)

    (destino / "registro-ejecuciones.md").write_text(registro_consolidado_md(todas, [r['run'] for r in finales]), encoding="utf-8")
    (destino / "indice-evidencias.md").write_text(indice_evidencias_md(todas), encoding="utf-8")
    (destino / "trazabilidad.csv").write_text(trazabilidad_csv(FICHAS, FLUJOS, consolidado, finales), encoding="utf-8")
    (destino / "bitacora.md").write_text(bitacora_md(RAIZ_REPO, desde), encoding="utf-8")

    plantilla = destino / "informe.plantilla.md"
    if plantilla.exists():
        repeticiones = len(finales)
        valores = {
            "TABLA_FLUJOS": tabla_flujos_md(),
            "TABLA_CORRIDAS": "| Corrida | Commit | Rama | Inicio | Navegador | Pruebas aprobadas | Controles aprobados |\n|---|---|---|---|---|---|---|\n" + "\n".join(info_corrida(r) for r in todas) + "\n",
            "TABLA_RESULTADOS": tabla_resultados_md(todas, {**consolidado_de(linea_base), **consolidado} if linea_base else consolidado),
            "TABLA_REQUISITOS": tabla_requisitos_md(FICHAS, consolidado, finales, excluidos),
            "TABLA_CRITERIOS": tabla_criterios_md(),
            "FICHA_ENTORNO": ficha_entorno_md(finales[-1]),
            "TABLA_INDICADORES": tabla_indicadores_md(ind),
            "MATRIZ_CONCLUSIONES": matriz_conclusiones_md(finales, consolidado),
            "NARRATIVA_RESULTADOS": _parte(destino, "resultados.md"),
            "NARRATIVA_INCIDENCIAS": _parte(destino, "incidencias.md"),
            "PRUEBAS_DISTINTAS": str(len(FICHAS)),
            "REPETICIONES": str(repeticiones),
            "EJECUCIONES_TOTALES": str(sum(len(r["pruebas"]) for r in finales)),
            "CONTROLES_TOTALES": str(len(finales[0].get("controles", [])) if finales else 0),
        }
        (destino / "informe.md").write_text(sustituir(plantilla.read_text(encoding="utf-8"), valores), encoding="utf-8")
    print(f"Expediente generado desde {len(todas)} corrida(s): {', '.join(r['run'] for r in todas)}")


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="RUN00-base")
    ap.add_argument("--desde", default="ce243f3")
    ap.add_argument("--protocolos", action="store_true", help="solo regenera las fichas de protocolo (docs/unidad3/protocolos)")
    a = ap.parse_args()
    if a.protocolos:
        escribir_protocolos()
    else:
        construir(a.base, a.desde)
