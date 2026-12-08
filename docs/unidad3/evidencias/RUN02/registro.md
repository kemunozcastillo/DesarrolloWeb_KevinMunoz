# RUN02

- **Versión:** commit `6956cb5` en la rama `u3-entrega`
- **Inicio:** 2026-12-08T01:03:45-03:00  **Fin:** 2026-12-08T01:09:34-03:00
- **Ejecutor:** Kevin Muñoz
- **Navegador:** chromium 156.0.8078.4
- **Entorno:** {"so": "Windows-11-10.0.26300-SP0", "python": "3.14.4", "playwright": "1.64.1", "docker": "29.9.2", "imagenes": {"hashicorp/vault": "750bb37c1638", "mongo": "8bb4442761a6", "poke-fresh-vault-init": "38e7f0dd3722", "poke-fresh-servicios": "8829c3d4f767", "poke-fresh-tls-init": "07616303eb1a", "poke-fresh-graphql": "2154d5435af3", "apache/activemq-classic": "61f0d3695e0e", "poke-fresh-auth": "af2cccd62087", "poke-fresh-gateway": "4b0a4a510cf3"}}

**Advertencias del entorno**
- 127.0.0.1:8080 (IPv4) sin respuesta (ConnectError): otro programa puede ocupar ese puerto; las pruebas usan localhost, que resuelve a IPv6

| Prueba | Título | Viewport | Estado | Observado o motivo | Evidencias |
|---|---|---|---|---|---|
| P01 | Compra completa en escritorio | escritorio | aprobada | pedido PF-00081, estado en MongoDB PAGADO, total 6990, venta 78, boleta 78, pagos ['APROBADO'], stock {'base_quinoa': 60, 'pro_salmon': 80, 'sal_goma': None, 't | E001, E002, E003, E004, E005, E006, E007, E008, E009, E010, E011, E012, E013, E014, E015 |
| P02 | Compra completa en móvil | movil | aprobada | pedido PF-00082, estado en MongoDB PAGADO, total 6990, venta 79, boleta 79, pagos ['APROBADO'], stock {'base_quinoa': 59, 'pro_salmon': 79, 'sal_goma': None, 't | E016, E017, E018, E019, E020, E021, E022, E023, E024, E025, E026, E027, E028, E029, E030 |
| P03 | Precio, monto y notificación alterados | n/a | aprobada | pedido PF-00083: total 6990, monto cobrado 6990, notificaciones 401/401, estado en MongoDB PENDIENTE_PAGO. Comprobaciones: 8/8 cumplidas | E031, E032, E033, E034, E035, E036, E037 |
| P04 | Pedido sin stock suficiente | escritorio | aprobada | API 409, pedidos 83->83, reservas 3->3, stock de top_mango en MongoDB 1. Comprobaciones: 7/7 cumplidas | E038, E039, E040, E041, E042, E043, E044, E045, E046, E047, E048 |
| P05 | Doble envío y notificación repetida | n/a | aprobada | pedido PF-00084; pagos en MongoDB ['APROBADO']; historial ['PENDIENTE_PAGO', 'PAGADO']; notificación repetida HTTP 200. Comprobaciones: 8/8 cumplidas | E049, E050, E051, E052, E053, E054, E055, E056, E057, E058 |
| P06 | Anular un pedido pagado | n/a | aprobada | pedido PF-00085: estado ANULADO, venta anulada True, pago ['DEVUELTO'], reserva ['LIBERADA'], stock {'base_quinoa': 56, 'pro_salmon': 76, 'sal_goma': None, 'top | E059, E060, E061, E062, E063, E064, E065, E066, E067, E068, E069 |
| P07 | Consultar un pedido propio | escritorio | aprobada | pedido PF-00086: pantalla, REST, GraphQL y MongoDB (PAGADO, pagos ['APROBADO']); categorías en GraphQL ['BASE', 'PROTEINA', 'SALSA', 'TOPPING']. Comprobaciones: | E070, E071, E072, E073, E074, E075, E076, E077 |
| P08 | Consultar el pedido de otra persona | n/a | aprobada | pedido PF-00087 de cliente@: REST de otra clienta 404, GraphQL resumenPedido None; huella antes 69284bee81a5, después 69284bee81a5. Comprobaciones: 5/5 cumplida | E078, E079, E080, E081, E082 |
| P09 | Consultar sin sesión | escritorio | aprobada | REST 401 SIN_SESION, GraphQL 401, la interfaz terminó en /ingresar?volver=%2Forden%2FPF-00088; líneas del gateway: 3. Comprobaciones: 5/5 cumplidas | E083, E084, E085, E086 |
| P10 | Sesión expirada | escritorio | aprobada | tras reiniciar auth: API 401 SESION_EXPIRADA; la interfaz terminó en /ingresar?volver=%2Fmis-pedidos con el mensaje de sesión cerrada. Comprobaciones: 4/4 cumpl | E087, E088, E089, E090 |
| P11 | Consulta GraphQL que excede el límite | n/a | aprobada | costo: «La consulta cuesta 11102 y el máximo permitido es 1000.»; página de 51: BAD_USER_INPUT. Comprobaciones: 5/5 cumplidas | E091, E092, E093 |
| P12 | Pagos caído durante la consulta | escritorio | aprobada | pedido PF-00089: con pagos detenido, pagos=None y 1 error(es) parcial(es); tras restaurar, pagos ['APROBADO']. Comprobaciones: 7/7 cumplidas | E094, E095, E096, E097, E098 |
| P13 | Consultar un pedido en móvil | movil | aprobada | pedido PF-00090: pantalla, REST, GraphQL y MongoDB (PAGADO, pagos ['APROBADO']); categorías en GraphQL ['BASE', 'PROTEINA', 'SALSA', 'TOPPING']; desborde horizo | E099, E100, E101, E102, E103, E104, E105 |
| P14 | Cocina y despacho con los roles correctos | escritorio | aprobada | pedido PF-00091: historial [('PENDIENTE_PAGO', 'Cliente'), ('PAGADO', 'Cajero virtual'), ('EN_PREPARACION', 'Francisca Lagos (Cocina)'), ('LISTO_DESPACHO', 'Fra | E106, E107, E108, E109, E110, E111, E112, E113, E114, E115, E116, E117 |
| P15 | Roles sin permiso | n/a | aprobada | pedido PF-00092: despacho→aceptar 403, cocina→despachar 403, cliente→cola 200 (8 pedidos, todos suyos: True); estado antes PAGADO, después PAGADO. Comprobacione | E118, E119, E120, E121, E122, E123, E124, E125 |
| P16 | Vault inaccesible y recuperación | escritorio | aprobada | con Vault desconectado: catálogo 503 SECRETOS_NO_DISPONIBLES; tras reconectar: 200. Comprobaciones: 5/5 cumplidas | E126, E127, E128, E129 |
| P17 | Despacho gratis solo dentro de 3 km | escritorio | aprobada | Las Condes: 400 FUERA_DE_RADIO «Tu dirección está a 5,3 km del local y el despacho gratis llega hasta »; Vitacura: 201; dirección inventada: 400 DIRECCION_NO_UB | E130, E131, E132, E133, E134, E135, E136, E137, E138, E139, E140, E141, E142, E143 |
| P18 | Mínimo privilegio en montajes y broker | n/a | aprobada | archivos de TLS ajenos visibles 0, tokens ajenos 0; lectura cruzada DENEGADO; pagos sin credenciales: RECHAZADO en la conexion; pedidos: ACEPTADO; notificador p | E144, E145, E146, E147 |

## Controles de regresión

| Control | Origen | Título | Estado | Detalle |
|---|---|---|---|---|
| C01 | pytest servicios | Suite pytest servicios | aprobada | 59 passed in 2.17s |
| C02 | npm test gateway | Suite npm test gateway | aprobada | tests 18, pass 18, fail 0 |
| C03 | npm test auth-service | Suite npm test auth-service | aprobada | tests 20, pass 20, fail 0 |
| C04 | npm test graphql-gateway | Suite npm test graphql-gateway | aprobada | tests 11, pass 11, fail 0 |
| C05 | caso 7.1 | Acceso anónimo al catálogo | aprobada | 200, 29 productos, ninguno trae stock |
| C06 | caso 7.2 | Operación protegida sin sesión | aprobada | 401 SIN_SESION |
| C07 | caso 7.3 | Administración desde un rol sin permiso | aprobada | cocina DELETE 403, dueño DELETE 403, cliente /clientes 403, cocina reportes 403 |
| C08 | caso 7.4 | Cabeceras de identidad falsificadas | aprobada | 403: la identidad la pone el gateway, no el navegador |
| C09 | caso 10.1 | Compra completa: pedido con precio calculado en el servidor | aprobada | 201 PF-00096, total 7890 (el 1 enviado se ignoró) |
| C10 | caso 7.5 | Consulta de un pedido ajeno (REST y GraphQL) | aprobada | REST 404 sin datos; GraphQL resumenPedido = null; la dueña sí lo ve (200) |
| C11 | caso 7.6 | Pago con datos alterados desde el frontend | aprobada | monto cobrado 7890 (no 1); notificación sin firma 401, firma falsa 401; pedido sigue PENDIENTE_PAGO |
| C12 | caso 10.2 | Pago duplicado (doble clic) | aprobada | mismo pago PAG-BDDA088E8B7D |
| C13 | caso 10.3 | Pago aprobado en la pasarela y notificación firmada | aprobada | PAGADO, venta N° 89, boleta N° 89, ref. SVP-20923844; un solo paso PAGADO |
| C14 | caso 10.4 | Flujo de cocina y despacho con permisos | aprobada | despacho→aceptar 403, cocina→despachar 403; pasos [200, 409, 200, 200, 200]; cocina ve solo nombre y teléfono; final ENTREGADO |
| C15 | caso 8.1 | Agregación GraphQL desde la pantalla del pedido | aprobada | pedido + pago APROBADO + 4 categorías de productos; campo cliente negado al cliente (PROHIBIDO) |
| C16 | caso 8.2 | Límites GraphQL | aprobada | costo: «La consulta cuesta 11102 y el máximo permitido es 1000.»; página >50: BAD_USER_INPUT |
| C17 | caso 8.3 | Reporte con agregación (admin/dueño) | aprobada | dueño: 34 ventas, 5 categorías, 34 pagos aprobados; cocina: PROHIBIDO |
| C18 | caso 10.5 | Reserva y recuperación de stock | aprobada | pedido de 2: 409 SIN_STOCK; pedido de 1: stock 0 y el catálogo lo muestra agotado; anulación: stock vuelve a 1 |
| C19 | caso 10.6 | Anular un pedido pagado devuelve el pago | aprobada | PF-00098: ANULADO, venta anulada, pago DEVUELTO |
| C20 | caso 6.1 | Ruta interna no publicada | aprobada | 404 RUTA_INEXISTENTE |
| C21 | caso 7.7 | CSRF: petición desde otro sitio | aprobada | 403 ORIGEN_NO_PERMITIDO |
| C22 | caso 7.8 | Cookie de sesión protegida | aprobada | HttpOnly; Secure; SameSite=Lax; Path=/api; el token no viaja en el cuerpo; tras logout el mismo token responde 401 |
| C23 | caso 7.12 | Transporte cifrado en el borde | aprobada | HTTP en claro: sin respuesta en claro; HTTPS 200 con Strict-Transport-Security; certificado verificado con la CA de prueba |
| C24 | caso 7.9 | Acceso directo a los servicios privados | aprobada | pedidos 403, inventario 403, GraphQL 403, Auth Service 401 |
| C25 | caso 7.10 | Un servicio no puede leer secretos ajenos en Vault | aprobada | propia 200; credencial de pagos 403; pepper 403 |
| C26 | caso 10.7 | Indisponibilidad de Vault | aprobada | catálogo 503 SECRETOS_NO_DISPONIBLES; login 503; al reconectar, catálogo 200 |
| C27 | caso 7.11 | Límite de intentos de login | aprobada | 401 en los primeros 5; 429 desde el intento 6 |
