"""Radio de despacho por distancia (C8): la regla es «a 3 km del local», no «de ciertas comunas»."""

import math

import pytest

from clientes.geografia import LOCAL, RADIO_KM, GeocodificadorLocal, distancia_km, evaluar_despacho


class PuntoFijo:
    """Geocodificador de prueba: devuelve un punto elegido a una distancia exacta al norte del local."""

    def __init__(self, km: float | None):
        self.km = km

    def ubicar(self, direccion, comuna):
        if self.km is None:
            return None
        return (LOCAL[0] + math.degrees(self.km / 6371.0088), LOCAL[1])  # arco de meridiano: km / radio de la Tierra


def test_distancia_haversine_de_un_grado_de_latitud():
    assert distancia_km((0.0, 0.0), (1.0, 0.0)) == pytest.approx(111.19, abs=0.05)
    assert distancia_km(LOCAL, LOCAL) == 0


def test_el_limite_es_de_3_km_incluido_y_no_se_redondea_antes_de_decidir():
    assert RADIO_KM == 3.0
    assert evaluar_despacho("x", "x", PuntoFijo(2.99))["tieneDespacho"] is True
    assert evaluar_despacho("x", "x", PuntoFijo(3.0))["tieneDespacho"] is True
    justo_fuera = evaluar_despacho("x", "x", PuntoFijo(3.004))  # se muestra «3.0 km» pero está fuera: gana la distancia exacta
    assert justo_fuera["tieneDespacho"] is False and justo_fuera["distanciaKm"] == 3.0
    assert evaluar_despacho("x", "x", PuntoFijo(3.01))["tieneDespacho"] is False


def test_direccion_que_no_se_ubica_no_recibe_despacho():
    r = evaluar_despacho("Calle Inventada 99", "Providencia")
    assert r == {"ubicable": False, "distanciaKm": None, "tieneDespacho": False}


@pytest.mark.parametrize(
    "direccion,comuna,dentro",
    [
        ("Av. Providencia 2133, depto 504", "Providencia", True),
        ("Av. Vitacura 1000", "Vitacura", True),  # comuna que la aproximación antigua excluía, pero está a 2,5 km
        ("Av. Recoleta 850", "Recoleta", True),
        ("Av. Apoquindo 4500", "Las Condes", False),  # comuna que la aproximación antigua aceptaba, pero está a 5,3 km
        ("San Diego 1020", "Santiago", False),
        ("Irarrázaval 3450", "Ñuñoa", False),
        ("Av. Pajaritos 3200", "Maipú", False),
    ],
)
def test_la_comuna_no_decide_decide_la_distancia(direccion, comuna, dentro):
    assert evaluar_despacho(direccion, comuna)["tieneDespacho"] is dentro


def test_la_misma_calle_en_otra_comuna_o_con_numero_fuera_de_rango_no_se_ubica():
    g = GeocodificadorLocal()
    assert g.ubicar("Av. Providencia 2133", "Maipú") is None
    assert g.ubicar("Av. Providencia 99999", "Providencia") is None
    assert g.ubicar("Av. Providencia sin número", "Providencia") is None
    assert g.ubicar("", "Providencia") is None


def test_el_prefijo_y_las_tildes_no_cambian_la_ubicacion():
    g = GeocodificadorLocal()
    assert g.ubicar("Avenida Irarrázaval 3450", "Ñuñoa") == g.ubicar("irarrazaval 3450", "Ñuñoa")
