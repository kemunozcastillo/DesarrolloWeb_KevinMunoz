# Matriz de mejoras: recuperación de la Evaluación 2

**Equipo:** Kevin Muñoz Castillo. **Caso:** 24, Poke Fresh. **Nota original:** 6,6 (93,75 / 100). **Docente:** Ernesto Vivanco.
**Versión evaluada:** rama `mejora-backend` (commit indicado en la entrega). **Punto de partida:** etiqueta `u3-final` (el sistema tal como se entregó, más el expediente de la Unidad 3).

## Diagnóstico y priorización

La retroalimentación de la Evaluación 2 dejó dos brechas, que son las únicas que se intervienen porque son las que tienen puntaje pendiente (6,25 de 100) y las que la propia retroalimentación pide corregir:

| Criterio | Brecha según la retroalimentación | Por qué se prioriza |
|---|---|---|
| C5 (2,50 pts) | Tokens y claves privadas en volúmenes compartidos; fortalecer el aislamiento y la autenticación del broker | Es una brecha de seguridad real: cualquier servicio comprometido podía leer las claves y los tokens de todos los demás, y cualquier contenedor de la red privada podía publicar en las colas de pedidos |
| C8 (3,75 pts) | El radio de reparto se aproxima por comunas, no por distancia geográfica | La regla del caso es «despacho gratis a 3 km»: la aproximación aceptaba direcciones a más de 5 km y rechazaba otras a menos de 3 km |

No se tocan C1 a C4, C6, C7 ni C9 salvo para ampliar sus pruebas, porque ya estaban logrados.

## Matriz

La columna «Minuto» sigue el guion de `guion-video.md`; se ajusta con los minutos reales tras grabar.

| Criterio | Brecha original | Mejora | Evidencia | Resultado | Minuto |
|---|---|---|---|---|---|
| C5 | Cada contenedor montaba el volumen `tls` completo: veía las claves privadas de los demás (209 archivos de TLS ajenos sumando los 9 contenedores) | `tls-init` crea una carpeta por componente y cada contenedor monta solo la suya (`subpath`) | `verificar.py` C5.1; `docker compose exec gateway ls /run/tls` | 209 → 0 archivos ajenos visibles | 06:00 |
| C5 | Cada contenedor montaba el volumen `tokens` completo (73 tokens de Vault ajenos visibles) | `vault-init` escribe `/tokens/<servicio>/<servicio>.token`; cada contenedor monta solo su carpeta | `verificar.py` C5.2; `ls /run/vault` en el gateway | 73 → 0 tokens ajenos visibles | 06:45 |
| C5 | Desde el gateway se podía leer la clave privada y el token de pagos | Mínimo privilegio por montaje | `verificar.py` C5.3 (resultado de `test -r`, sin imprimir el valor) | LEIBLE → DENEGADO | 07:15 |
| C5 | ActiveMQ aceptaba conexiones anónimas desde cualquier contenedor de la red privada | `simpleAuthenticationPlugin` con `anonymousAccessAllowed="false"`; usuarios generados por `vault-init`, guardados en Vault para pedidos y el notificador | `verificar.py` C5.4 y C5.4b (control positivo); log del broker «User name [null] or password is invalid» | ACEPTADO → RECHAZADO; pedidos autenticado sí publica | 07:45 |
| C5 | Quien se conectaba podía publicar y consumir en cualquier cola | Permisos por cola: pedidos (`productores`) solo publica, el notificador (`consumidores`) solo consume | `verificar.py` C5.5; log del broker «User notificador is not authorized to write to: queue://cocina» | ACEPTADO → RECHAZADO al publicar | 08:15 |
| C5 / C8 | Hay que probar que nada se rompió | Se repite el flujo de compra completo con el arnés de la Unidad 3 | Pruebas P01, P02, P03, P05, P06, P07, P14 y P15 aprobadas; el notificador registra la boleta y el aviso a cocina de cada pedido pagado | 8 de 8 aprobadas; eventos consumidos con credenciales de Vault | 10:45 |
| C8 | La comuna decidía el despacho: Las Condes «Av. Apoquindo 4500» (5,3 km) tenía despacho | `servicios/clientes/geografia.py`: distancia en línea recta (haversine) desde la dirección hasta el local; regla de 3 km | `verificar.py` C8.3; pedido con despacho | 201 → 400 `FUERA_DE_RADIO` («está a 5,3 km del local») | 09:00 |
| C8 | Santiago «San Diego 1020» (3,7 km) y Ñuñoa «Irarrázaval 3450» (3,2 km) tenían despacho | Igual | `verificar.py` C8.4 y C8.5 | 201 → 400 `FUERA_DE_RADIO` | 09:20 |
| C8 | Vitacura «Av. Vitacura 1000» (2,5 km) no tenía despacho por no estar en la lista de comunas | Igual | `verificar.py` C8.2 | 400 → 201 | 09:40 |
| C8 | Una dirección inventada recibía despacho si la comuna estaba en la lista | Sin ubicación no hay despacho; error propio `DIRECCION_NO_UBICABLE` con la opción de retirar | `verificar.py` C8.6 | 201 → 400 `DIRECCION_NO_UBICABLE` | 10:00 |
| C8 / C1 | El formulario de registro avisaba por comuna | `POST /clientes/despacho` (público, sin datos de clientes) y el aviso con los kilómetros | Registro de un cliente en la pantalla («Tu dirección está a 5,3 km del local…») | Aviso por distancia | 05:15 |
| C9 | 86 pruebas unitarias y 23 casos e2e | 22 pruebas nuevas (12 de geografía, 3 de despacho en pedidos, 7 de credenciales del broker) y una verificación antes/después de 12 comprobaciones | `pytest` (59 en servicios), `npm test` (20, 18 y 11), `casos.py --docker` (23 de 23), `verificar.py` | 108 pruebas unitarias; 23 de 23 casos; 12 de 12 comprobaciones | 11:30 |

## Comparación antes y después (misma verificación)

La verificación `pruebas/mejora/verificar.py` se ejecutó sobre el sistema original (`docs/mejora/evidencias/antes.md`) y sobre el mejorado (`docs/mejora/evidencias/despues.md`):

- **Antes:** 1 de 11 comprobaciones cumplía (solo el caso de una dirección cercana en comuna aceptada).
- **Después:** 12 de 12 cumplen. La comprobación C5.4b (control positivo del broker) se agregó después de capturar el «antes», porque el rechazo anónimo solo significa algo si se prueba que el broker funciona con credenciales válidas; en el sistema original esa comprobación habría dado ACEPTADO.

## Limitaciones declaradas

- **Geocodificador de demostración.** Las calles y sus coordenadas son un conjunto pequeño y aproximado (11 ejes de calle); no es un mapa real. Es un doble de prueba declarado detrás de la interfaz `Geocodificador`: en producción se reemplaza por un proveedor de geocodificación sin cambiar la regla. Las direcciones fuera de ese conjunto no reciben despacho.
- **Distancia en línea recta**, como dice el caso («a 3 km»), no por ruta de calles.
- **Permisos de archivo.** Cada contenedor monta solo su carpeta, pero dentro de ella los archivos son legibles (644) porque cada imagen corre con otro usuario; el aislamiento lo da el montaje, no el propietario del archivo.
- **Clave del almacén de ActiveMQ.** El broker la lee de su carpeta al arrancar y queda en su línea de comandos de Java; es un secreto de ese contenedor y no se comparte con otro, pero no pasa por Vault.
- **Orquestación.** `subpath` de volúmenes funciona en Docker Compose; en producción lo reemplazarían Docker secrets o Kubernetes.
- **El expediente de la Unidad 3 no cambia:** sus corridas y su informe corresponden a la etiqueta `u3-final`.
