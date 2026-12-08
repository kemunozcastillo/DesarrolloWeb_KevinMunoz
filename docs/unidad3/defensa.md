# Guion de la defensa y cadena probatoria

Todos los comandos se ejecutan desde la carpeta del proyecto, con el sistema levantado (`docker compose up -d`, todo en `ok` en `https://localhost:8080/api/salud`). Los cambios que se hagan durante la defensa se consideran una **versión nueva** y no alteran los resultados entregados.

## 1. Identificar la versión y el entorno (1 minuto)

```powershell
git describe --tags --always
git log -1 --format="%H %aI %s"
docker compose ps
curl.exe -sk https://localhost:8080/api/salud
```

Qué decir: la entrega es la etiqueta `u3-final-2` (en `main`, con las mejoras de la recuperación de la Evaluación 2); las corridas oficiales son RUN01 y RUN02 (más RUN00-base, la línea base `ce243f3`); cada una tiene su `registro.md` en `docs/unidad3/evidencias/<corrida>/` con commit, fecha y zona horaria, ejecutor, navegador y viewport. La ficha del entorno está en la sección 2 del informe. Aclarar la advertencia del entorno: en este equipo `localhost` resuelve a IPv6 y otro programa ocupa `127.0.0.1:8080`.

## 2. Ejecutar un flujo crítico elegido por el docente

Los seis flujos críticos son F06 confirmar pedido, F07 pago, F08 seguimiento, F11 anular, F12 cocina y F13 despacho. Qué prueba y qué evidencias respaldan cada flujo crítico (IDs de `RUN02`; los de `RUN01` tienen la misma numeración):

| Flujo | Pruebas | Evidencias (RUN02) | Qué mostrar |
|---|---|---|---|
| F06 Confirmar pedido | P01, P03, P04, P05, P17 | E001 a E015 (P01), E031 a E037 (P03), E130 a E143 (P17) | Pantalla de checkout, solicitud `POST /pedidos`, log por `X-Request-Id`, pedido en MongoDB |
| F07 Pago en la pasarela | P01, P03, P05 | E008, E032 a E037; ver `indice-evidencias.md` para P05 | Pasarela, notificación firmada, pago único en MongoDB |
| F08 Seguimiento | P07, P08, P09, P10, P11, P12, P13 | E070 a E077 (P07), E094 a E098 (P12) | Pantalla del pedido, REST, GraphQL y MongoDB coinciden |
| F11 Anular pedido | P06 | E059 a E069 | Pedido ANULADO, pago DEVUELTO, stock restituido |
| F12 y F13 Cocina y despacho | P14, P15 | E106 a E117 (P14) | Historial con actores «Nombre (Rol)», chofer y estado final |

Cómo hacerlo y mostrar sus evidencias en servicios y datos:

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

### K14. «El despacho gratis se decide por la distancia real a 3 km, no por la comuna» (parcialmente demostrada)

| Eslabón | Dónde está |
|---|---|
| Requisito y criterio | R07; CA17 (`protocolos/P17.md`) |
| Prueba | P17 (`pruebas/u3/j1_compra.py`, función `p17`) |
| Ejecución | `RUN00-base` **fallida** (despacho concedido a 5,3 km), `RUN01` y `RUN02` aprobada |
| Evidencias (RUN02) | E131 y E132: pedido con despacho de Las Condes rechazado con 400 `FUERA_DE_RADIO` («a 5,3 km»); E135: Vitacura aceptado (201); E139: dirección inventada, `DIRECCION_NO_UBICABLE`; E133, E137 y E141: MongoDB sin pedidos de los rechazados; E142 y E143: el aviso del formulario con los km |
| Límite | El geocodificador es un doble de prueba declarado (11 calles aproximadas): por eso la conclusión es «parcialmente demostrada» |

### K15. «Cada componente ve solo lo suyo y el broker exige identidad» (demostrada)

| Eslabón | Dónde está |
|---|---|
| Requisito y criterio | R20; CA18 (`protocolos/P18.md`) |
| Prueba | P18 (`pruebas/u3/j4_aislamiento.py`) |
| Ejecución | `RUN00-base` **fallida** (209 archivos de TLS y 73 tokens ajenos visibles), `RUN01` y `RUN02` aprobada |
| Evidencias (RUN02) | E144: nombres de archivo visibles por contenedor (solo nombres); E145: resultados de cada intento (lectura cruzada DENEGADO, anónimo RECHAZADO, pedidos ACEPTADO, notificador RECHAZADO al publicar); E146: el notificador consume el aviso de la compra; E147: rechazos registrados por ActiveMQ |
| Cómo mostrarlo en vivo | `docker compose exec gateway ls /run/tls /run/vault` (solo ve lo suyo) y `python pruebas/mejora/verificar.py --etiqueta despues --solo c5` |

Otras cadenas disponibles con el mismo formato: K07 (acceso protegido, P08 a P10: desde E078), K01 (compra completa, P01 y P02: E001 a E015) y K10 (cocina y despacho, P14 y P15). La matriz completa está en `trazabilidad.csv`; cada fila trae sus evidencias por corrida.

## 5. Explicar una corrección con su validación posterior

Las correcciones más sólidas para explicar son **INC-04** y **INC-05** (`incidencias.md`), porque la línea base las demuestra con datos:

- **INC-04 (mínimo privilegio).** Síntoma: en `RUN00-base`, P18 falla con 209 archivos de TLS ajenos y 73 tokens ajenos visibles, lectura cruzada del gateway posible y un broker abierto. Causa: cada contenedor montaba los volúmenes `tls` y `tokens` completos y ActiveMQ no tenía autenticación ni permisos. Cambio: commit `30d3471` (una carpeta por componente con `subpath`, usuarios del broker en Vault, permisos por cola). Validación posterior: P18 aprobada en `RUN01` y `RUN02` más los 27 controles de regresión.
- **INC-05 (despacho por distancia).** Síntoma: en `RUN00-base`, P17 falla: Las Condes a 5,3 km tenía despacho y Vitacura a 2,5 km no. Causa: la regla usaba una lista de comunas. Cambio: commit `1fd92fc` (geocodificador, haversine, regla de 3 km). Validación posterior: P17 aprobada en `RUN01` y `RUN02` más la regresión.
- **INC-02 (aviso sin enlace al carrito).** La validan P01 y P02, que hacen clic en ese enlace.

Si el docente pregunta por qué las corridas finales no muestran fallos: la línea base sí los muestra (P17 y P18), las corridas finales aprobaron todo después de corregir, y los errores de las propias pruebas durante los ensayos (HE-01 a HE-06) y de la serie 1 (RV-01 a RV-07) muestran que el arnés compara con lo observado. También hay que poder explicar la revisión final: encontró debilidades del propio expediente y por eso las corridas se repitieron; las series 1 y 2 están archivadas. Los controles de regresión (27 por corrida) buscan verificar que lo ya corregido siga funcionando.

## 6. Aportes

El trabajo lo realizó Kevin Muñoz Castillo: diseño del plan de pruebas, arnés, recorridos, ejecución, análisis y documentos. El historial de git (`bitacora.md`) es el registro de cada cambio, con fecha y commit; la sección 16 del informe resume los aportes.

## Preguntas que conviene tener claras

- **¿Qué se prueba de verdad y qué es simulado?** La pasarela de pago y el correo son dobles de prueba: lo que se prueba con ellos vale para el contrato simulado. El móvil es una emulación de Chromium. Todo lo demás (gateway, servicios, MongoDB, Vault, ActiveMQ) es real y local.
- **¿Qué no se puede afirmar?** Que el sistema sea «seguro» o «sin errores»: las conclusiones son por escenario, con su límite de validez (sección 11 del informe).
- **¿Por qué el logro demostrado es 13 de 20 y la cobertura del diseño 15 de 20?** Porque R19 (emulación móvil) y R07 (geocodificador de demostración) tienen pruebas pero su conclusión es parcial, y porque R01, R05, R12 y R13 se cubren solo con controles de regresión (verifican la API y sus reglas, no la pantalla completa) y su conclusión es «parcialmente demostrada», y R03 (promociones) no tiene ni prueba ni control automático y queda «no demostrada».
- **¿Qué haría con más tiempo?** Pruebas de concurrencia (dos compras por la última unidad), recorridos profundos de administración, ejecutar el protocolo manual responsivo en un teléfono real y probar la caída de Mongo y ActiveMQ.
