import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from pruebas.u3.contexto import LimitadorLogin
from pruebas.u3.ejecutar import SecretosEnEvidencias, ejecutar_corrida, ejecutar_prueba
from pruebas.u3.fichas import FICHAS
from pruebas.u3.nucleo import Bloqueada, Observacion

VERSION = {"commit": "a" * 40, "commit_corto": "aaaaaaa", "rama": "unidad-3", "sucio": False, "etiqueta": None, "fecha": "2026-11-28T10:00:00-03:00"}


def ctx_falso(tmp_path):
    from pruebas.u3.evidencias import Almacen
    return SimpleNamespace(almacen=Almacen(tmp_path / "ev", "RUN01"), navegador_info=lambda: {"nombre": "chromium", "version": "9.9"},
                           cerrar=lambda: None, advertencias=[])


def test_excepcion_inesperada_es_fallida():
    def p01(ctx):
        raise ValueError("boom inesperado")

    r = ejecutar_prueba(FICHAS["P01"], p01, SimpleNamespace())
    assert r["estado"] == "fallida" and "boom inesperado" in r["observado"]
    assert r["inicio"] != r["fin"] or r["inicio"]  # trae fechas


def test_bloqueada_conserva_motivo():
    def p04(ctx):
        raise Bloqueada("no se pudo fijar el stock del producto")

    r = ejecutar_prueba(FICHAS["P04"], p04, SimpleNamespace())
    assert r["estado"] == "bloqueada" and "stock" in r["motivo"]


def test_observacion_normal_se_registra():
    r = ejecutar_prueba(FICHAS["P01"], lambda ctx: Observacion("pedido PF-1 PAGADO", "aprobada", ["E001"]), SimpleNamespace())
    assert r["estado"] == "aprobada" and r["evidencias"] == ["E001"] and r["observado"] == "pedido PF-1 PAGADO"
    assert r["esperado"] == FICHAS["P01"].esperado and r["viewport"] == "escritorio"


def test_precondicion_fallida_marca_no_ejecutadas(tmp_path):
    reg = ejecutar_corrida(tmp_path, "RUN01", tmp_path / "ev", {k: FICHAS[k] for k in ("P01", "P02")},
                           {"P01": lambda c: Observacion("x", "aprobada"), "P02": lambda c: Observacion("x", "aprobada")},
                           precondiciones_fn=lambda s: ["Docker apagado"], version_fn=lambda s: VERSION,
                           crear_contexto=lambda *a: ctx_falso(tmp_path), reiniciar_fn=None)
    assert [p["estado"] for p in reg["pruebas"]] == ["no_ejecutada", "no_ejecutada"]
    assert all("Docker apagado" in p["motivo"] for p in reg["pruebas"])
    assert (tmp_path / "ev" / "RUN01" / "registro.json").exists()


def test_registro_json_incluye_version_y_zona_horaria(tmp_path):
    reg = ejecutar_corrida(tmp_path, "RUN01", tmp_path / "ev", {"P01": FICHAS["P01"]},
                           {"P01": lambda c: Observacion("ok", "aprobada")},
                           precondiciones_fn=lambda s: [], version_fn=lambda s: VERSION,
                           crear_contexto=lambda *a: ctx_falso(tmp_path), reiniciar_fn=None)
    escrito = json.loads((tmp_path / "ev" / "RUN01" / "registro.json").read_text(encoding="utf-8"))
    assert escrito["version"]["commit_corto"] == "aaaaaaa" and escrito["ejecutor"] == "Kevin Muñoz"
    assert escrito["inicio"][-6] in "+-" and escrito["fin"][-6] in "+-"  # zona horaria, p. ej. -03:00
    assert escrito["navegador"] == {"nombre": "chromium", "version": "9.9"}
    assert (tmp_path / "ev" / "RUN01" / "registro.md").read_text(encoding="utf-8").startswith("# RUN01")


def test_prueba_sin_implementacion_es_no_ejecutada(tmp_path):
    reg = ejecutar_corrida(tmp_path, "RUN01", tmp_path / "ev", {"P01": FICHAS["P01"]}, {},
                           precondiciones_fn=lambda s: [], version_fn=lambda s: VERSION,
                           crear_contexto=lambda *a: ctx_falso(tmp_path), reiniciar_fn=None)
    assert reg["pruebas"][0]["estado"] == "no_ejecutada" and "implementación" in reg["pruebas"][0]["motivo"]


def test_secretos_en_las_evidencias_hacen_fallar_la_corrida(tmp_path):
    def p01(ctx):
        (ctx.almacen.carpeta / "volcado.txt").write_text("Cookie: pf_sesion=abc", encoding="utf-8")
        return Observacion("ok", "aprobada")

    with pytest.raises(SecretosEnEvidencias):
        ejecutar_corrida(tmp_path, "RUN01", tmp_path / "ev", {"P01": FICHAS["P01"]}, {"P01": p01},
                         precondiciones_fn=lambda s: [], version_fn=lambda s: VERSION,
                         crear_contexto=lambda *a: ctx_falso(tmp_path), reiniciar_fn=None)


def test_limitador_de_login_espera_si_supera_el_cupo():
    t = [0.0]
    dormidas = []
    lim = LimitadorLogin(maximo=3, ventana=60.0, reloj=lambda: t[0], dormir=lambda s: (dormidas.append(s), t.__setitem__(0, t[0] + s)))
    for _ in range(3):
        lim.esperar()
    assert dormidas == []
    lim.esperar()  # el cuarto dentro de la ventana debe esperar
    assert len(dormidas) == 1 and dormidas[0] > 0


def test_cargar_funciones_une_los_diccionarios_de_los_modulos(monkeypatch):
    from pruebas.u3 import ejecutar

    def importar(nombre):
        if nombre == "pruebas.u3.j1_compra":
            return SimpleNamespace(FUNCIONES_J1={"P01": "f1"}, otra_cosa=1)
        if nombre == "pruebas.u3.j2_consulta":
            return SimpleNamespace(FUNCIONES_J2={"P07": "f7"})
        raise ModuleNotFoundError(f"No module named '{nombre}'", name=nombre)  # j3 aún no existe

    monkeypatch.setattr(ejecutar.importlib, "import_module", importar)
    assert ejecutar.cargar_funciones() == {"P01": "f1", "P07": "f7"}


def test_la_regresion_se_registra_en_controles_y_una_falla_de_la_regresion_no_tumba_la_corrida(tmp_path):
    def regresion_ok(sistema, almacen):
        return [{"c": "C01", "origen": "pytest servicios", "titulo": "Suite", "estado": "aprobada", "detalle": "5 passed", "evidencias": []}]

    reg = ejecutar_corrida(tmp_path, "RUN01", tmp_path / "ev", {"P01": FICHAS["P01"]}, {"P01": lambda c: Observacion("ok", "aprobada")},
                           precondiciones_fn=lambda s: [], version_fn=lambda s: VERSION, crear_contexto=lambda *a: ctx_falso(tmp_path),
                           reiniciar_fn=None, regresion_fn=regresion_ok)
    assert reg["controles"][0]["c"] == "C01"
    assert "C01" in (tmp_path / "ev" / "RUN01" / "registro.md").read_text(encoding="utf-8")

    def regresion_rota(sistema, almacen):
        raise RuntimeError("npm no responde")

    reg2 = ejecutar_corrida(tmp_path, "RUN02", tmp_path / "ev", {"P01": FICHAS["P01"]}, {"P01": lambda c: Observacion("ok", "aprobada")},
                            precondiciones_fn=lambda s: [], version_fn=lambda s: VERSION, crear_contexto=lambda *a: ctx_falso(tmp_path),
                            reiniciar_fn=None, regresion_fn=regresion_rota)
    assert reg2["pruebas"][0]["estado"] == "aprobada"
    assert reg2["controles"][0]["estado"] == "bloqueada" and "npm no responde" in reg2["controles"][0]["detalle"]


def test_si_restablecer_falla_todas_quedan_no_ejecutadas_y_las_acciones_se_declaran(tmp_path):
    def rota(sistema):
        raise RuntimeError("docker no responde")

    reg = ejecutar_corrida(tmp_path, "RUN01", tmp_path / "ev", {"P01": FICHAS["P01"]}, {"P01": lambda c: Observacion("ok", "aprobada")},
                           precondiciones_fn=lambda s: [], version_fn=lambda s: VERSION, crear_contexto=lambda *a: ctx_falso(tmp_path),
                           restablecer_fn=rota)
    assert reg["pruebas"][0]["estado"] == "no_ejecutada" and "docker no responde" in reg["pruebas"][0]["motivo"]

    reg2 = ejecutar_corrida(tmp_path, "RUN02", tmp_path / "ev", {"P01": FICHAS["P01"]}, {"P01": lambda c: Observacion("ok", "aprobada")},
                            precondiciones_fn=lambda s: [], version_fn=lambda s: VERSION, crear_contexto=lambda *a: ctx_falso(tmp_path),
                            restablecer_fn=lambda s: ["Vault estaba fuera de la red privada: se reconectó"])
    assert any("Vault" in a for a in reg2["entorno"]["advertencias"])
