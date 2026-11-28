# Protocolo de pruebas (versión 1)

Estas fichas se escribieron **antes de ejecutar** ninguna prueba de la Unidad 3. Son la fuente (`pruebas/u3/fichas.py`) y su copia legible. Los criterios de aceptación no se modifican para convertir un fallo en aprobación; si un criterio tenía un error, el cambio se registra en la bitácora con su motivo y se repiten las pruebas afectadas.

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
