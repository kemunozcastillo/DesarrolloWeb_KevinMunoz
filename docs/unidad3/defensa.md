# Guion de la defensa y cadena probatoria

Todos los comandos se ejecutan desde la carpeta del proyecto, con el sistema levantado (`docker compose up -d`, todo en `ok` en `https://localhost:8080/api/salud`). Los cambios que se hagan durante la defensa se consideran una **versión nueva** y no alteran los resultados entregados.

## 1. Identificar la versión y el entorno (1 minuto)

```powershell
git describe --tags --always
git log -1 --format="%H %aI %s"
docker compose ps
curl.exe -sk https://localhost:8080/api/salud
```

Qué decir: la entrega es la etiqueta `u3-final`; las corridas oficiales son RUN01 y RUN02 (más RUN00-base, la línea base `ce243f3`); cada una tiene su `registro.md` en `docs/unidad3/evidencias/<corrida>/` con commit, fecha y zona horaria, ejecutor, navegador y viewport. La ficha del entorno está en la sección 2 del informe. Aclarar la advertencia del entorno: en este equipo `localhost` resuelve a IPv6 y otro programa ocupa `127.0.0.1:8080`.

## 2. Ejecutar un flujo crítico elegido por el docente

Los seis flujos críticos son F06 confirmar pedido, F07 pago, F08 seguimiento, F11 anular, F12 cocina y F13 despacho. Cómo hacerlo y mostrar sus evidencias en servicios y datos:

1. Hacer el flujo a mano en `https://localhost:8080` con la cuenta de demostración que el docente pida.
2. En el navegador (Inspeccionar > Red) tomar el `x-request-id` de la petición que interese.
3. Mostrar el recorrido por los contenedores (gateway, Auth Service, backend, MongoDB):

```powershell
python pruebas/demo/seguir_peticion.py <X-Request-Id>
```

4. Mostrar el dato directamente en MongoDB, sin pasar por la aplicación:

```powershell
docker compose exec -T mongo sh -c 'mongosh --quiet --tls --tlsCAFile /run/tls/ca.pem --host localhost -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin pf_pedidos --eval "db.pedidos.find({}, {estado:1,total:1,modoEntrega:1,historial:1}).sort({creadoEn:-1}).limit(1).forEach(printjson)"'
```

Si prefiere el arnés: `python pruebas/u3/ejecutar.py --run DEFENSA --ensayo --sin-reiniciar --solo P01` (o la prueba del flujo pedido) deja las mismas evidencias en `.ensayo/DEFENSA/`, que no entra al expediente.

## 3. Ejecutar un rechazo o un fallo controlado

Dos opciones rápidas (cada una con su recuperación):

- **Rechazo por precio o firma alterados (P03).** `python pruebas/u3/ejecutar.py --run DEFENSA --ensayo --sin-reiniciar --solo P03`. Se ve que un precio y un monto falsos se ignoran, que la notificación sin firma responde 401 y que el pedido queda en `PENDIENTE_PAGO`.
- **Dependencia caída (P12).** Mostrar la pantalla de un pedido, detener el servicio y recargar, y recuperarlo:

```powershell
docker compose stop pagos
# recargar la pantalla del pedido: "No pudimos consultar los pagos en este momento."
docker compose start pagos
```

## 4. Reconstruir la cadena de una conclusión

Plantilla: **conclusión → requisito → criterio → prueba → ejecución → evidencia**. Tres cadenas listas, con las evidencias de RUN02 (las de RUN01 tienen la misma numeración y están en su carpeta):

### K02. «El servidor calcula el total y el monto; un precio o una notificación falsa se rechazan»

| Eslabón | Dónde está |
|---|---|
| Requisitos | R08, R15, R16 (`protocolos/P03.md`) |
| Criterio | CA03 (`protocolos/P03.md`, sección «Resultado esperado») |
| Prueba | P03 «Precio, monto y notificación alterados» (`pruebas/u3/j1_compra.py`, función `p03`) |
| Ejecución | RUN01 y RUN02 aprobada (`evidencias/RUN02/registro.md`, fila P03) |
| Evidencias (RUN02) | E031 pedido creado con precio falso (la respuesta trae el total del servidor); E032 pago con monto falso (el monto cobrado es el del pedido); E033 y E034 notificación sin firma y con firma falsa (401); E035 línea de log del gateway de la notificación; E036 y E037 consulta directa a MongoDB: pedido `PENDIENTE_PAGO` y ningún pago aprobado |
| Cómo mostrarlo | Abrir `evidencias/RUN02/E031-…json` y `E036-…json` y comparar el total que la prueba envió (1, ver `pruebas/u3/j1_compra.py`; la evidencia guarda la respuesta, no el cuerpo enviado) con el que devolvió el servidor (6.990) y con lo que hay en la base |
| Límite | Solo las alteraciones probadas; no es una prueba de penetración |

### K06. «La pantalla del pedido, REST, GraphQL y MongoDB muestran los mismos datos»

| Eslabón | Dónde está |
|---|---|
| Requisitos | R14, R18 |
| Criterio | CA07 y CA13 |
| Prueba | P07 (escritorio) y P13 (móvil emulado), `pruebas/u3/j2_consulta.py`, función `_consulta_pedido` |
| Ejecución | RUN01 y RUN02 aprobadas |
| Evidencias (RUN02) | E070 captura de la pantalla del pedido; E071 solicitud GraphQL que hizo la pantalla y E072 sus logs en los contenedores (mismo `X-Request-Id`); E073 respuesta REST; E074 respuesta GraphQL; E075 y E076 MongoDB (pedido y pagos); E077 el mismo pedido en una sesión nueva |
| Cómo mostrarlo | Abrir E070 junto a E075: el estado y el total de la pantalla son los de la base; y E072, que muestra el pedido, los pagos y el inventario atendidos por tres servicios con el mismo identificador |
| Límite | Pedido pagado de un bowl; el viewport móvil es una emulación |

### K09. «Si pagos cae, la pantalla avisa sin inventar pagos, y al recuperarse vuelve a mostrarlos»

| Eslabón | Dónde está |
|---|---|
| Requisitos | R17 |
| Criterio | CA12 |
| Prueba | P12 (`pruebas/u3/j2_consulta.py`, función `p12`) |
| Ejecución | RUN01 y RUN02 aprobada; el servicio `pagos` se detiene y se vuelve a levantar dentro de la prueba |
| Evidencias (RUN02) | E094 respuesta GraphQL con `pagos: null` y un error parcial; E095 logs de esa petición (pedidos e inventario atendieron; pagos no registra ninguna línea); E096 captura de la pantalla con el aviso «No pudimos consultar los pagos en este momento.»; E097 consulta directa a MongoDB: el pago existe y está aprobado; E098 la misma consulta GraphQL tras restaurar `pagos`, ahora con el pago aprobado |
| Cómo mostrarlo | Abrir E096 y luego E098, y recorrer E095 para ver cómo la caída aparece en el log del gateway |
| Límite | Caída total y breve de un solo servicio; no se probaron lentitud ni cortes parciales |

Otras cadenas disponibles con el mismo formato: K07 (acceso protegido, P08 a P10: desde E078), K01 (compra completa, P01 y P02: E001 a E015) y K10 (cocina y despacho, P14 y P15). La matriz completa está en `trazabilidad.csv`; cada fila trae sus evidencias por corrida.

## 5. Explicar una corrección con su validación posterior

La corrección explicable de punta a punta es **INC-02** (`incidencias.md`): el aviso de «producto agregado» no ofrecía ir al carrito, así que el flujo de compra se cortaba en el primer paso. Se corrigió en `ce243f3` (agregando el enlace «Ir al carrito» al aviso). La validación posterior son P01 y P02, que hacen clic en ese enlace para continuar: si faltara, la prueba fallaría. Aprobaron en RUN00-base, RUN01 y RUN02.

Si el docente pregunta por qué las corridas no muestran fallos: las corridas oficiales aprobaron todo; los errores que sí aparecieron fueron de las propias pruebas durante los ensayos (hallazgos HE-01 a HE-06) y de un criterio mal escrito (CC-01, CA15), y eso es lo que muestra que el arnés compara con lo observado. También hay que poder explicar la revisión final: encontró debilidades del propio expediente (RV-01 a RV-07, entre ellas que el indicador contaba un requisito parcial) y por eso las corridas se repitieron; la serie 1 está archivada. Los controles de regresión (27 por corrida) son lo que busca verificar que lo ya corregido siga funcionando.

## 6. Aportes

El trabajo lo realizó Kevin Muñoz Castillo: diseño del plan de pruebas, arnés, recorridos, ejecución, análisis y documentos. El historial de git (`bitacora.md`) es el registro de cada cambio, con fecha y commit; la sección 16 del informe resume los aportes.

## Preguntas que conviene tener claras

- **¿Qué se prueba de verdad y qué es simulado?** La pasarela de pago y el correo son dobles de prueba: lo que se prueba con ellos vale para el contrato simulado. El móvil es una emulación de Chromium. Todo lo demás (gateway, servicios, MongoDB, Vault, ActiveMQ) es real y local.
- **¿Qué no se puede afirmar?** Que el sistema sea «seguro» o «sin errores»: las conclusiones son por escenario, con su límite de validez (sección 11 del informe).
- **¿Por qué el logro demostrado es 13 de 19 y la cobertura del diseño 14 de 19?** Porque R19 tiene pruebas pero su conclusión es parcial (emulación móvil), y porque R01, R05, R12 y R13 se cubren solo con controles de regresión (verifican la API y sus reglas, no la pantalla completa) y su conclusión es «parcialmente demostrada», y R03 (promociones) no tiene ni prueba ni control automático y queda «no demostrada».
- **¿Qué haría con más tiempo?** Pruebas de concurrencia (dos compras por la última unidad), recorridos profundos de administración, ejecutar el protocolo manual responsivo en un teléfono real y probar la caída de Mongo y ActiveMQ.
