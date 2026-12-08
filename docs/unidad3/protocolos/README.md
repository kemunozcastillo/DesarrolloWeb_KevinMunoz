# Protocolo de pruebas (versión 3)

Estas fichas se escribieron **antes de ejecutar** las corridas oficiales de la Unidad 3 (P17 y P18 antes de la serie final). Son la fuente (`pruebas/u3/fichas.py`) y su copia legible, regenerada con `python -m pruebas.u3.construir --protocolos`. Los criterios de aceptación no se modifican para convertir un fallo en aprobación; si un criterio tenía un error, el cambio se registra aquí con su motivo.

| Prueba | Título | Flujo | Tipo | Viewport | Requisitos |
|---|---|---|---|---|---|
| [P01](P01.md) | Compra completa en escritorio | J1 Compra completa | exito | escritorio | R02, R04, R07, R08, R16 |
| [P02](P02.md) | Compra completa en móvil | J1 Compra completa | exito | movil | R02, R04, R07, R08, R19 |
| [P03](P03.md) | Precio, monto y notificación alterados | J1 Compra completa | rechazo | n/a | R08, R15, R16 |
| [P04](P04.md) | Pedido sin stock suficiente | J1 Compra completa | rechazo | escritorio | R15, R16 |
| [P05](P05.md) | Doble envío y notificación repetida | J1 Compra completa | limite | n/a | R08, R16 |
| [P06](P06.md) | Anular un pedido pagado | J1 Compra completa | recuperacion | n/a | R11, R16 |
| [P07](P07.md) | Consultar un pedido propio | J2 Consultar un pedido | exito | escritorio | R14, R15, R18 |
| [P08](P08.md) | Consultar el pedido de otra persona | J2 Consultar un pedido | rechazo | n/a | R15 |
| [P09](P09.md) | Consultar sin sesión | J2 Consultar un pedido | rechazo | escritorio | R15 |
| [P10](P10.md) | Sesión expirada | J2 Consultar un pedido | rechazo | escritorio | R15 |
| [P11](P11.md) | Consulta GraphQL que excede el límite | J2 Consultar un pedido | limite | n/a | R18 |
| [P12](P12.md) | Pagos caído durante la consulta | J2 Consultar un pedido | recuperacion | escritorio | R17, R18 |
| [P13](P13.md) | Consultar un pedido en móvil | J2 Consultar un pedido | exito | movil | R14, R19 |
| [P14](P14.md) | Cocina y despacho con los roles correctos | J3 Cocina y despacho | exito | escritorio | R06, R09, R10 |
| [P15](P15.md) | Roles sin permiso | J3 Cocina y despacho | rechazo | n/a | R06, R15 |
| [P16](P16.md) | Vault inaccesible y recuperación | J3 Cocina y despacho | recuperacion | escritorio | R17 |
| [P17](P17.md) | Despacho gratis solo dentro de 3 km | J1 Compra completa | limite | escritorio | R07 |
| [P18](P18.md) | Mínimo privilegio en montajes y broker | J4 Aislamiento de secretos y mensajería | rechazo | n/a | R20 |

## Cambios respecto de la versión 1

La versión 1 quedó confirmada en git (`U3: protocolo v1`). Los cambios de CA14 y CA15 se hicieron al preparar los ensayos, antes de cualquier corrida oficial; el de CA08 se hizo tras la revisión final, antes de repetir las corridas oficiales (la serie 1, hecha con el texto anterior, se conserva en `evidencias/serie1/` y no entra a los indicadores). Ninguna corrida oficial se hizo con la versión 1.

| Criterio | Qué cambió y por qué | Cuándo |
|---|---|---|
| Versión 3: P17, P18 y R20 | Se agregan, antes de ejecutar la serie final, las pruebas P17 (despacho por distancia) y P18 (mínimo privilegio en montajes y broker) y el requisito R20, porque la versión final incorpora las mejoras C5 y C8 de la recuperación de la Evaluación 2 y deben tener criterios y pruebas propios. Es una ampliación: no cambia ningún criterio anterior. | Antes de ejecutar la serie final |
| CA15 (P15) | La versión 1 esperaba 403 también cuando un cliente pide `GET /pedidos?cola=cocina`. El servicio de pedidos filtra por dueña (el cliente recibe 200 con solo sus propios pedidos): la protección que exige R15 se cumple y el 403 era un error del criterio, no del sistema. La versión 2 exige 403 para despacho y cocina, y que el cliente reciba solo sus pedidos y ninguno ajeno. | Antes de toda ejecución oficial |
| CA14 (P14) | Se precisó que el historial guarda al actor como «Nombre (Rol)» (por ejemplo «Francisca Lagos (Cocina)»), no solo el rol, y que se exige el chofer asignado. La aclaración del actor no cambia lo que se exige; el chofer lo hace algo más estricto. | Antes de toda ejecución oficial |
| CA08 (P08) | La versión 1 decía que el log del backend «deja constancia del permiso». La revisión final observó que la línea `PERMISO` del log también aparece en operaciones permitidas, así que no distingue la denegación por propiedad. La versión 2 exige la verificación de identidad **y** la respuesta 404 de ese pedido en el log del backend. | Tras la revisión final; la serie 1 de corridas se hizo con el texto anterior |
