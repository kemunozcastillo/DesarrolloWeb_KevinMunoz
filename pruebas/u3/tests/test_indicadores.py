from pruebas.u3.indicadores import calcular, consolidar


def test_aprobada_en_todas_las_corridas():
    r = consolidar([{"P01": "aprobada", "P02": "fallida"}, {"P01": "aprobada", "P02": "fallida"}])
    assert r == {"P01": "aprobada", "P02": "fallida"}


def test_intermitente_cuenta_como_fallida_en_indicadores():
    consolidado = consolidar([{"P01": "aprobada", "P02": "aprobada"}, {"P01": "fallida", "P02": "aprobada"}])
    assert consolidado["P01"] == "intermitente"
    ind = calcular(["P01", "P02"], consolidado, ["R01"], {"R01"}, {"R01"})
    # P02 aprobada, P01 intermitente (cuenta como no aprobada): 1 de 2 ejecutadas
    assert ind["aprobacion_observada"]["numerador"] == 1
    assert ind["aprobacion_observada"]["denominador"] == 2
    assert ind["aprobacion_observada"]["porcentaje"] == 50.0


def test_denominador_cero_no_calculable():
    ind = calcular([], {}, [], set(), set())
    for clave in ("cobertura_diseno", "ejecucion_plan", "aprobacion_observada", "logro_demostrado"):
        assert ind[clave]["porcentaje"] is None
        assert "no calculable" in ind[clave]["nota"]


def test_bloqueadas_no_salen_del_denominador_del_plan():
    consolidado = {"P01": "bloqueada", "P02": "no_ejecutada", "P03": "aprobada", "P04": "fallida"}
    ind = calcular(["P01", "P02", "P03", "P04"], consolidado, ["R01"], {"R01"}, set())
    assert ind["ejecucion_plan"]["numerador"] == 2
    assert ind["ejecucion_plan"]["denominador"] == 4
    assert ind["ejecucion_plan"]["porcentaje"] == 50.0
    # sobre las ejecutadas (2), solo una aprobada
    assert ind["aprobacion_observada"]["porcentaje"] == 50.0


def test_logro_parcial_no_cuenta():
    ind = calcular(["P01"], {"P01": "aprobada"}, ["R01", "R02", "R03", "R04"], {"R01", "R02", "R03"}, {"R01", "R99"})
    # R02 está probado pero no demostrado por completo; R99 no está en alcance
    assert ind["logro_demostrado"]["numerador"] == 1
    assert ind["logro_demostrado"]["porcentaje"] == 25.0
    assert ind["cobertura_diseno"]["porcentaje"] == 75.0
