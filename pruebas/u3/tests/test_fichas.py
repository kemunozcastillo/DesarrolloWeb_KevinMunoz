import pytest

from pruebas.u3 import fichas
from pruebas.u3.fichas import ALCANCE, FICHAS, FLUJOS, REQUISITOS, ficha_md


def test_todas_las_fichas_tienen_los_campos():
    assert sorted(FICHAS) == [f"P{n:02d}" for n in range(1, 17)]
    for f in FICHAS.values():
        for campo in ("titulo", "flujo", "criterio", "esperado", "restauracion"):
            assert getattr(f, campo).strip(), (f.id, campo)
        for campo in ("requisitos", "precondiciones", "procedimiento", "verificacion"):
            assert getattr(f, campo), (f.id, campo)
        assert f.criterio.startswith("CA"), f.id


def test_cada_ficha_enlaza_requisitos_existentes():
    for f in FICHAS.values():
        assert set(f.requisitos) <= set(REQUISITOS), (f.id, f.requisitos)
    assert ALCANCE == [f"R{n:02d}" for n in range(1, 20)]


def test_tres_flujos_criticos_cubren_exito_rechazo_y_limite():
    for flujo in ("J1", "J2", "J3"):
        tipos = {f.tipo for f in FICHAS.values() if f.flujo.startswith(flujo)}
        assert "exito" in tipos and "rechazo" in tipos, flujo
        assert tipos & {"limite", "recuperacion"}, flujo
    assert sum(1 for f in FLUJOS.values() if f["critico"]) >= 3
    assert sorted(FLUJOS) == [f"F{n:02d}" for n in range(1, 19)]


@pytest.mark.xfail(reason="CONTROLES (requisito -> controles de regresión) se define en la Tarea 8", strict=True)
def test_todo_requisito_en_alcance_tiene_ficha_o_control():
    cubiertos = {r for f in FICHAS.values() for r in f.requisitos} | set(getattr(fichas, "CONTROLES", {}))
    assert set(ALCANCE) <= cubiertos


def test_ficha_md_incluye_todas_las_secciones():
    md = ficha_md(FICHAS["P01"])
    for titulo in ("Identificación", "Precondiciones", "Procedimiento", "Resultado esperado", "Verificación", "Restauración"):
        assert titulo in md
    assert "CA01" in md and "P01" in md
