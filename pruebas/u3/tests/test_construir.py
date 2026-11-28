import pytest

from pruebas.u3.construir import CONCLUSIONES, derivar_resultado, sustituir
from pruebas.u3.fichas import FICHAS


def conclusion(pruebas, techo="demostrada", controles=False):
    return {"id": "KX", "pruebas": pruebas, "techo": techo, "controles": controles}


def test_resultado_demostrada_solo_si_todas_las_pruebas_estan_aprobadas():
    todas = {"P01": "aprobada", "P02": "aprobada"}
    assert derivar_resultado(conclusion(["P01", "P02"]), todas) == "demostrada"
    assert derivar_resultado(conclusion(["P01", "P02"]), {"P01": "aprobada", "P02": "fallida"}) == "parcialmente demostrada"
    assert derivar_resultado(conclusion(["P01", "P02"]), {"P01": "intermitente", "P02": "bloqueada"}) == "no demostrada"
    assert derivar_resultado(conclusion(["P01"]), {}) == "no demostrada"  # sin ejecución no hay logro


def test_el_techo_limita_aunque_todo_haya_aprobado():
    assert derivar_resultado(conclusion(["P02"], techo="parcialmente demostrada"), {"P02": "aprobada"}) == "parcialmente demostrada"


def test_conclusion_sostenida_solo_por_controles_nunca_pasa_de_parcial():
    k = conclusion([], techo="parcialmente demostrada", controles=True)
    assert derivar_resultado(k, {}, controles_aprobados=True) == "parcialmente demostrada"
    assert derivar_resultado(k, {}, controles_aprobados=False) == "no demostrada"


def test_toda_conclusion_apunta_a_pruebas_y_requisitos_que_existen():
    for k in CONCLUSIONES:
        assert all(p in FICHAS for p in k["pruebas"]), k["id"]
        assert k["afirmacion"] and k["limite"] and k["riesgo"] and k["accion"], k["id"]
        assert k["pruebas"] or k.get("controles") or k.get("sin_evidencia"), f"{k['id']} no tiene ni pruebas ni controles ni declara no tener evidencia"


def test_sustituir_reemplaza_marcadores_y_falla_si_falta_alguno():
    assert sustituir("a {{X}} b {{Y}}", {"X": "1", "Y": "2"}) == "a 1 b 2"
    with pytest.raises(KeyError, match="Z"):
        sustituir("a {{X}} {{Z}}", {"X": "1"})


def test_una_conclusion_sin_pruebas_ni_controles_es_no_demostrada():
    k = {"id": "KX", "pruebas": [], "techo": "no demostrada", "sin_evidencia": True}
    assert derivar_resultado(k, {"P01": "aprobada"}) == "no demostrada"


def test_requisitos_limitados_por_una_conclusion_parcial_no_cuentan_como_logro():
    from pruebas.u3.construir import requisitos_no_demostrados_por_conclusion

    consolidado = {p: "aprobada" for p in FICHAS}
    excluidos = requisitos_no_demostrados_por_conclusion(consolidado, controles_aprobados=True)
    assert "R19" in excluidos  # K11: solo emulación móvil, techo parcial
    assert "R08" not in excluidos  # K01, K02, K04: demostradas
