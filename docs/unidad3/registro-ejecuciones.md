# Registro de ejecuciones

Regla de consolidación (fijada antes de ejecutar): una prueba es `aprobada` si lo fue en todas las corridas; aprobada en una y fallida en
otra es `intermitente` y cuenta como no aprobada; si falló en alguna es `fallida`; si no falló pero alguna corrida la dejó `bloqueada` o
`no_ejecutada`, se informa así y no cuenta como aprobada.

- **RUN00-base**: commit `ce243f3` en `HEAD`; 2026-12-08 00:51 a 2026-12-08 00:57; ejecutor Kevin Muñoz; chromium 156.0.8078.4
- **RUN01**: commit `e9b22b8` en `u3-entrega`; 2026-12-08 00:57 a 2026-12-08 01:03; ejecutor Kevin Muñoz; chromium 156.0.8078.4
- **RUN02**: commit `6956cb5` en `u3-entrega`; 2026-12-08 01:03 a 2026-12-08 01:09; ejecutor Kevin Muñoz; chromium 156.0.8078.4

| Prueba | Título | RUN00-base | RUN01 | RUN02 | Consolidado (versión final) |
|---|---|---|---|---|---|
| P01 | Compra completa en escritorio | aprobada | aprobada | aprobada | aprobada |
| P02 | Compra completa en móvil | aprobada | aprobada | aprobada | aprobada |
| P03 | Precio, monto y notificación alterados | aprobada | aprobada | aprobada | aprobada |
| P04 | Pedido sin stock suficiente | aprobada | aprobada | aprobada | aprobada |
| P05 | Doble envío y notificación repetida | aprobada | aprobada | aprobada | aprobada |
| P06 | Anular un pedido pagado | aprobada | aprobada | aprobada | aprobada |
| P07 | Consultar un pedido propio | aprobada | aprobada | aprobada | aprobada |
| P08 | Consultar el pedido de otra persona | aprobada | aprobada | aprobada | aprobada |
| P09 | Consultar sin sesión | aprobada | aprobada | aprobada | aprobada |
| P10 | Sesión expirada | aprobada | aprobada | aprobada | aprobada |
| P11 | Consulta GraphQL que excede el límite | aprobada | aprobada | aprobada | aprobada |
| P12 | Pagos caído durante la consulta | aprobada | aprobada | aprobada | aprobada |
| P13 | Consultar un pedido en móvil | aprobada | aprobada | aprobada | aprobada |
| P14 | Cocina y despacho con los roles correctos | aprobada | aprobada | aprobada | aprobada |
| P15 | Roles sin permiso | aprobada | aprobada | aprobada | aprobada |
| P16 | Vault inaccesible y recuperación | aprobada | aprobada | aprobada | aprobada |
| P17 | Despacho gratis solo dentro de 3 km | fallida | aprobada | aprobada | aprobada |
| P18 | Mínimo privilegio en montajes y broker | fallida | aprobada | aprobada | aprobada |

## Controles de regresión

| Control | Origen | RUN00-base | RUN01 | RUN02 |
|---|---|---|---|---|
| C01 | pytest servicios | aprobada | aprobada | aprobada |
| C02 | npm test gateway | aprobada | aprobada | aprobada |
| C03 | npm test auth-service | aprobada | aprobada | aprobada |
| C04 | npm test graphql-gateway | aprobada | aprobada | aprobada |
| C05 | caso 7.1 | aprobada | aprobada | aprobada |
| C06 | caso 7.2 | aprobada | aprobada | aprobada |
| C07 | caso 7.3 | aprobada | aprobada | aprobada |
| C08 | caso 7.4 | aprobada | aprobada | aprobada |
| C09 | caso 10.1 | aprobada | aprobada | aprobada |
| C10 | caso 7.5 | aprobada | aprobada | aprobada |
| C11 | caso 7.6 | aprobada | aprobada | aprobada |
| C12 | caso 10.2 | aprobada | aprobada | aprobada |
| C13 | caso 10.3 | aprobada | aprobada | aprobada |
| C14 | caso 10.4 | aprobada | aprobada | aprobada |
| C15 | caso 8.1 | aprobada | aprobada | aprobada |
| C16 | caso 8.2 | aprobada | aprobada | aprobada |
| C17 | caso 8.3 | aprobada | aprobada | aprobada |
| C18 | caso 10.5 | aprobada | aprobada | aprobada |
| C19 | caso 10.6 | aprobada | aprobada | aprobada |
| C20 | caso 6.1 | aprobada | aprobada | aprobada |
| C21 | caso 7.7 | aprobada | aprobada | aprobada |
| C22 | caso 7.8 | aprobada | aprobada | aprobada |
| C23 | caso 7.12 | aprobada | aprobada | aprobada |
| C24 | caso 7.9 | aprobada | aprobada | aprobada |
| C25 | caso 7.10 | aprobada | aprobada | aprobada |
| C26 | caso 10.7 | aprobada | aprobada | aprobada |
| C27 | caso 7.11 | aprobada | aprobada | aprobada |
