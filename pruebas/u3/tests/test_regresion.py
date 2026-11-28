import json

from pruebas.u3.regresion import asignar_ids, estado_de_suite, parsear_casos


def test_parsear_casos_convierte_ok_en_aprobada_y_ko_en_fallida(tmp_path):
    ruta = tmp_path / "e2e-resultados.json"
    ruta.write_text(json.dumps({"fecha": "x", "gateway": "g", "resultados": [
        {"caso": "7.1", "nombre": "Acceso anónimo al catálogo", "obtenido": "200", "ok": True},
        {"caso": "7.2", "nombre": "Operación protegida sin sesión", "obtenido": "200 inesperado", "ok": False},
    ]}), encoding="utf-8")
    controles = parsear_casos(ruta)
    assert [(c["origen"], c["estado"]) for c in controles] == [("caso 7.1", "aprobada"), ("caso 7.2", "fallida")]
    assert controles[1]["detalle"] == "200 inesperado" and controles[0]["titulo"] == "Acceso anónimo al catálogo"


def test_ids_de_control_son_estables_y_consecutivos():
    controles = [{"origen": "pytest servicios"}, {"origen": "caso 7.1"}, {"origen": "caso 7.2"}]
    con_ids = asignar_ids(controles)
    assert [c["c"] for c in con_ids] == ["C01", "C02", "C03"]
    assert [c["c"] for c in asignar_ids(controles)] == ["C01", "C02", "C03"]  # mismo orden, mismos IDs
    assert "c" not in controles[0]  # no modifica la entrada


def test_una_suite_sin_resultado_legible_queda_bloqueada_y_no_aprobada():
    assert estado_de_suite(0, "5 passed in 1s") == "aprobada"
    assert estado_de_suite(1, "1 failed, 4 passed") == "fallida"
    assert estado_de_suite(None, "") == "bloqueada"  # no se pudo ejecutar (sin herramienta, sin tiempo)


def test_resumen_de_node_test_junta_pruebas_aprobadas_y_fallidas():
    from pruebas.u3.regresion import _resumen

    salida = "ℹ tests 24\nℹ suites 3\nℹ pass 23\nℹ fail 1\nℹ cancelled 0\n"
    assert _resumen(salida) == "tests 24, pass 23, fail 1"
    assert _resumen("....\n37 passed in 1.86s\n") == "37 passed in 1.86s"
