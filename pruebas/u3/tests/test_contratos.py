from pruebas.u3.contratos import comparar, llamadas_en_js, normalizar, verificar_respuestas


def test_extrae_llamadas_de_un_fragmento_js():
    js = '''
      const pago = await api.post("/pagos", { pedidoId }, { cabeceras: {} });
      await PF.api.eliminar(`/catalogo/items/${encodeURIComponent(id)}`);
      const anular = (id, motivo) => api.post(ruta(id, "anular"), { motivo });
      const uno = await api.get(ruta(id));
      const cola = () => api.get("/pedidos", { cola: "cocina" });
      const { datos } = await api.graphql(consulta, { id });
      const r = await api.put(propia ? "/clientes/yo" : `/clientes/${encodeURIComponent(id)}`, datos);
    '''
    llamadas = llamadas_en_js(js)
    assert ("POST", "/pagos") in llamadas
    assert ("DELETE", "/catalogo/items/:id") in llamadas
    assert ("POST", "/pedidos/:id/anular") in llamadas  # plantilla del helper ruta(id, "anular")
    assert ("GET", "/pedidos/:id") in llamadas
    assert ("GET", "/pedidos") in llamadas
    assert ("POST", "/graphql") in llamadas
    assert ("PUT", "/clientes/yo") in llamadas and ("PUT", "/clientes/:id") in llamadas  # ambas ramas del ternario


def test_normalizar_reemplaza_parametros_y_quita_la_consulta():
    assert normalizar("/pedidos/${id}/anular") == "/pedidos/:id/anular"
    assert normalizar("/clientes/${encodeURIComponent(id)}/estado") == "/clientes/:id/estado"
    assert normalizar("/pedidos/boleta/:numero?x=1") == "/pedidos/boleta/:numero"


def test_comparar_detecta_ruta_inexistente():
    front = {("GET", "/pedidos/:id"), ("POST", "/pagos/reembolsar"), ("GET", "/catalogo/items/:id")}
    gateway = {("GET", "/pedidos/:id"), ("GET", "/catalogo/items/:id"), ("POST", "/clientes")}
    r = comparar(front, gateway)
    assert r["faltan_en_gateway"] == [("POST", "/pagos/reembolsar")]
    assert r["sin_uso_en_frontend"] == [("POST", "/clientes")]
    assert r["coinciden"] == [("GET", "/catalogo/items/:id"), ("GET", "/pedidos/:id")]


def test_los_parametros_del_front_y_del_gateway_se_igualan_aunque_se_llamen_distinto():
    r = comparar({("GET", "/pedidos/boleta/:id")}, {("GET", "/pedidos/boleta/:numero")})
    assert r["faltan_en_gateway"] == [] and len(r["coinciden"]) == 1


def test_verificar_respuestas_marca_5xx_en_rutas_conocidas_pero_no_los_4xx_esperados():
    eventos = [
        {"metodo": "GET", "url": "https://localhost:8080/api/v1/pedidos/PF-1", "estado": 200},
        {"metodo": "GET", "url": "https://localhost:8080/api/v1/pedidos/PF-1", "estado": 500},
        {"metodo": "GET", "url": "https://localhost:8080/api/v1/ruta/que/no/existe", "estado": 404},
        {"metodo": "GET", "url": "https://localhost:8080/api/v1/pedidos", "estado": 401},
    ]
    problemas = verificar_respuestas(eventos, {("GET", "/pedidos/:id"), ("GET", "/pedidos")})
    assert len(problemas) == 1 and "500" in problemas[0] and "/pedidos/PF-1" in problemas[0]
