import csv
import io
import os
import subprocess

from pruebas.u3.fichas import FICHAS, FLUJOS
from pruebas.u3.informes import (
    bitacora_md,
    consolidado_de,
    indice_evidencias_md,
    registro_consolidado_md,
    requisitos_demostrados,
    tabla_indicadores_md,
    trazabilidad_csv,
)

VERSION = {"commit_corto": "abc1234", "rama": "unidad-3", "sucio": False, "etiqueta": None}


def run(nombre, estados, evidencias=None, controles=None):
    pruebas = [{"p": p, "titulo": FICHAS[p].titulo, "estado": e, "observado": f"obs {p}", "motivo": "", "evidencias": [x["id"] for x in (evidencias or []) if x["p"] == p],
                "viewport": FICHAS[p].viewport, "inicio": "2026-11-28T10:00:00-03:00", "fin": "2026-11-28T10:01:00-03:00"} for p, e in estados.items()]
    return {"run": nombre, "version": VERSION, "inicio": "2026-11-28T10:00:00-03:00", "fin": "2026-11-28T10:05:00-03:00", "ejecutor": "Kevin Muñoz",
            "entorno": {}, "navegador": {"nombre": "chromium", "version": "1"}, "pruebas": pruebas, "evidencias": evidencias or [], "controles": controles or []}


def ev(eid, p, ruta):
    return {"id": eid, "p": p, "tipo": "captura", "ruta": ruta, "rid": "rid-" + eid, "descripcion": "desc " + eid}


def test_trazabilidad_tiene_una_fila_por_requisito_y_prueba():
    runs = [run("RUN01", {p: "aprobada" for p in FICHAS}), run("RUN02", {p: "aprobada" for p in FICHAS})]
    filas = list(csv.DictReader(io.StringIO(trazabilidad_csv(FICHAS, FLUJOS, consolidado_de(runs), runs))))
    pares = {(f["requisito"], f["prueba"]) for f in filas if f["prueba"] != "—"}
    esperado = {(r, p) for p, f in FICHAS.items() for r in f.requisitos}
    assert pares == esperado
    assert len([f for f in filas if f["prueba"] != "—"]) == len(esperado)  # sin duplicados
    assert list(filas[0].keys()) == ["requisito", "flujo", "pantalla", "rol", "servicio o integración", "criterio", "prueba", "ejecución", "evidencia", "conclusión"]


def test_trazabilidad_incluye_requisitos_cubiertos_solo_por_controles():
    runs = [run("RUN01", {p: "aprobada" for p in FICHAS}, controles=[{"c": "C01", "origen": "pytest servicios", "estado": "aprobada", "evidencias": ["E900"]}])]
    filas = list(csv.DictReader(io.StringIO(trazabilidad_csv(FICHAS, FLUJOS, consolidado_de(runs), runs))))
    r05 = [f for f in filas if f["requisito"] == "R05"]
    assert r05 and r05[0]["prueba"] == "—" and "C01" in r05[0]["ejecución"] and "control de regresión" in r05[0]["conclusión"]


def test_la_conclusion_sale_del_estado_consolidado_y_no_es_fija():
    runs = [run("RUN01", {"P03": "aprobada"}), run("RUN02", {"P03": "fallida"})]
    filas = [f for f in csv.DictReader(io.StringIO(trazabilidad_csv({"P03": FICHAS["P03"]}, FLUJOS, consolidado_de(runs), runs))) if f["prueba"] == "P03"]
    assert len(filas) == 3 and all("intermitente" in f["conclusión"].lower() for f in filas)
    assert all("RUN01 aprobada" in f["ejecución"] and "RUN02 fallida" in f["ejecución"] for f in filas)


def test_indice_lista_todas_las_evidencias_con_ruta_relativa():
    evs1 = [ev("E001", "P01", "RUN01/E001-P01-captura-a.png"), ev("E002", "P01", "RUN01/E002-P01-mongo-b.json")]
    evs2 = [ev("E001", "P01", "RUN02/E001-P01-captura-a.png")]
    md = indice_evidencias_md([run("RUN01", {"P01": "aprobada"}, evs1), run("RUN02", {"P01": "aprobada"}, evs2)])
    for ruta in ("evidencias/RUN01/E001-P01-captura-a.png", "evidencias/RUN01/E002-P01-mongo-b.json", "evidencias/RUN02/E001-P01-captura-a.png"):
        assert ruta in md
    assert "RUN01/E001" in md and "RUN02/E001" in md  # el ID de evidencia se repite entre corridas: se califica con la corrida
    assert "rid-E002" in md


def test_registro_consolidado_muestra_cada_corrida_y_el_consolidado():
    md = registro_consolidado_md([run("RUN01", {"P01": "aprobada", "P02": "aprobada"}), run("RUN02", {"P01": "aprobada", "P02": "fallida"})])
    fila_p02 = next(l for l in md.splitlines() if l.startswith("| P02"))
    assert "aprobada" in fila_p02 and "fallida" in fila_p02 and "intermitente" in fila_p02
    assert "abc1234" in md and "RUN02" in md


def test_requisitos_demostrados_exige_que_todas_sus_pruebas_esten_aprobadas():
    consolidado = {p: "aprobada" for p in FICHAS}
    consolidado["P03"] = "fallida"  # R08, R15 y R16 dependen de P03
    demostrados = requisitos_demostrados(FICHAS, consolidado)
    assert "R08" not in demostrados and "R16" not in demostrados and "R15" not in demostrados
    assert "R06" in demostrados or "R17" in demostrados  # sin pruebas fallidas


def test_tabla_de_indicadores_muestra_no_calculable():
    md = tabla_indicadores_md({"cobertura_diseno": {"numerador": 14, "denominador": 19, "porcentaje": 73.7, "nota": ""},
                               "ejecucion_plan": {"numerador": 0, "denominador": 0, "porcentaje": None, "nota": "no calculable: no hay pruebas planificadas"},
                               "aprobacion_observada": {"numerador": 16, "denominador": 16, "porcentaje": 100.0, "nota": ""},
                               "logro_demostrado": {"numerador": 14, "denominador": 19, "porcentaje": 73.7, "nota": ""}})
    assert "73,7 %" in md and "no calculable" in md and "14 / 19" in md


def _git(cwd, *args, fecha):
    env = {**os.environ, "GIT_AUTHOR_DATE": fecha, "GIT_COMMITTER_DATE": fecha, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@t"}
    subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True)


def test_bitacora_ordena_por_fecha(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "gateway").mkdir()
    (tmp_path / "gateway" / "a.js").write_text("a")
    (tmp_path / "frontend").mkdir()
    (tmp_path / "frontend" / "b.js").write_text("b")
    _git(tmp_path, "add", "gateway/a.js", fecha="2026-11-20T10:00:00-03:00")
    _git(tmp_path, "commit", "-q", "-m", "primero: gateway", fecha="2026-11-20T10:00:00-03:00")
    _git(tmp_path, "add", "frontend/b.js", fecha="2026-11-22T10:00:00-03:00")
    _git(tmp_path, "commit", "-q", "-m", "segundo: frontend", fecha="2026-11-22T10:00:00-03:00")
    md = bitacora_md(tmp_path, "2026-11-01")
    assert md.index("primero: gateway") < md.index("segundo: frontend")
    assert "2026-11-20" in md and "gateway" in md and "frontend" in md
    assert "Diferencia de contrato" in md and "Siguiente acción" in md


def test_un_requisito_excluido_por_su_conclusion_no_cuenta_como_demostrado():
    consolidado = {p: "aprobada" for p in FICHAS}
    assert "R19" in requisitos_demostrados(FICHAS, consolidado)
    assert "R19" not in requisitos_demostrados(FICHAS, consolidado, excluir={"R19"})


def test_el_registro_consolidado_no_mezcla_la_linea_base_en_el_consolidado():
    base = run("RUN00-base", {"P01": "fallida"})
    final = run("RUN01", {"P01": "aprobada"})
    md = registro_consolidado_md([base, final], consolidar_solo=["RUN01"])
    fila = next(l for l in md.splitlines() if l.startswith("| P01"))
    assert fila.rstrip().endswith("| aprobada |") and "fallida" in fila
