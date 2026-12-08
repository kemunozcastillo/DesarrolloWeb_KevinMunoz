# Poke Fresh: integración frontend–backend y validación basada en evidencias

**Evaluación 3, Desarrollo Web, UNAB. Caso 24: Poke Fresh.**
Estudiante: Kevin Muñoz Castillo. Docente: Ernesto Vivanco.

> Este informe se genera con `python -m pruebas.u3.construir` desde `informe.plantilla.md` y los registros reales de las corridas (`evidencias/RUN*/registro.json`). Las tablas de resultados, indicadores y conclusiones no se escriben a mano: si se agrega una corrida, se regeneran. Las rutas y los IDs de evidencia apuntan al paquete de evidencias de esta misma carpeta (`indice-evidencias.md`).

## Índice

1. Caso, alcance y cadena de evidencia
2. Línea base y versión final
3. Inventario de flujos
4. Recorrido de las solicitudes
5. Componentes reales, sandbox y dobles de prueba
6. Criterios y protocolos
7. Estrategia de integración y bitácora
8. Ejecución y resultados
9. Incidencias y correcciones
10. Indicadores
11. Matriz de conclusiones
12. Amenazas a la validez
13. Decisiones sobre analítica y gRPC
14. Limitaciones
15. Reproducción, restauración y defensa
16. Contribuciones

---

## 1. Caso, alcance y cadena de evidencia

Poke Fresh es una tienda web de poke bowls (caso 24 de la asignatura). En la Unidad 2 se diseñó e implementó un backend con autenticación, autorización por rol y gestión de secretos (API Gateway, Auth Service, GraphQL Gateway, cuatro servicios de negocio, MongoDB, Vault, ActiveMQ y una pasarela de pago simulada, todo con TLS) y un frontend responsivo que ya consume esa API real. Esta evaluación pide **demostrar con evidencias** que ambas partes funcionan integradas.

Toda afirmación de este informe sigue la misma cadena: **requisito → criterio de aceptación → prueba → ejecución → evidencia → conclusión**. La matriz `trazabilidad.csv` (sección 11 y anexo) recorre esa cadena fila por fila.

**Alcance.** Los 20 requisitos en alcance son los 14 del caso (R01 a R14, de la Unidad 2) y seis transversales que esta evaluación agrega porque la integración los hace comprobables: R15 acceso protegido y propiedad del recurso, R16 integridad de precios y pagos, R17 comportamiento ante dependencia caída, R18 agregación GraphQL con permisos y límites, R19 interfaz responsiva y R20 mínimo privilegio en secretos y mensajería (proviene de la mejora C5 de la recuperación de la Evaluación 2).

| Requisito | Descripción | Pruebas | Estado |
|---|---|---|---|
| R01 | Catálogo por categorías, con dos tamaños y reglas de armado (recargos por extra e ingredientes premium) [R1 de la Unidad 2] | — | solo controles de regresión |
| R02 | Armar un bowl personalizado y ver su precio [R2] | P01, P02 | demostrado por pruebas |
| R03 | Promociones armables (combo con bebida, dúo de bowls) [R3] | — | sin prueba ni control automático |
| R04 | Carrito de compra [R4] | P01, P02 | demostrado por pruebas |
| R05 | Registro de clientes con verificación del correo [R5] | — | solo controles de regresión |
| R06 | Ingreso de clientes y de usuarios internos con perfiles: administrador, dueño, cocina y encargado de despacho [R6] | P14, P15 | demostrado por pruebas |
| R07 | Venta solo a clientes registrados; retiro en local o despacho gratis dentro de 3 km [R7] | P01, P02, P17 | con pruebas, solo parcialmente demostrado |
| R08 | Pago en línea en Servipag; con el pago confirmado se registra la venta y se emite la boleta [R8] | P01, P02, P03, P05 | demostrado por pruebas |
| R09 | Cocina recibe los pedidos pagados en orden de llegada, los acepta y los marca listos [R9] | P14 | demostrado por pruebas |
| R10 | Despacho asigna chofer y registra la entrega; los retiros quedan listos en el local [R10] | P14 | demostrado por pruebas |
| R11 | Anulación con motivo mientras cocina no acepte; si estaba pagado, se devuelve el pago [R11] | P06 | demostrado por pruebas |
| R12 | Mantenedores: productos (precio, disponibilidad, stock), clientes y usuarios internos [R12] | — | solo controles de regresión |
| R13 | Caja web del día y reporte de ventas por período, descargable en CSV [R13] | — | solo controles de regresión |
| R14 | Seguimiento del pedido, boleta e historial del cliente [R14] | P07, P13 | demostrado por pruebas |
| R15 | Acceso protegido: sin sesión o con sesión expirada, rol sin permiso y recurso ajeno no entregan ni modifican datos | P03, P04, P07, P08, P09, P10, P15 | demostrado por pruebas |
| R16 | Integridad: el servidor decide los precios, los totales y el estado de un pago; una repetición no duplica efectos | P01, P03, P04, P05, P06 | demostrado por pruebas |
| R17 | Una dependencia privada caída o lenta produce una respuesta controlada y comprensible, y el sistema se recupera | P12, P16 | demostrado por pruebas |
| R18 | Agregación GraphQL de varios subsistemas con permisos por campo y recurso, y límites de costo y paginación | P07, P11, P12 | demostrado por pruebas |
| R19 | Interfaz responsiva: las acciones, validaciones y mensajes funcionan en escritorio y móvil contra el mismo backend | P02, P13 | con pruebas, solo parcialmente demostrado |
| R20 | Mínimo privilegio en secretos y mensajería: cada componente accede solo a sus propios certificados, claves y tokens, y el broker exige identidad y permisos por cola [mejora C5 de la recuperación de la Evaluación 2] | P18 | demostrado por pruebas |


**Fuera de alcance.** Rendimiento y carga (la prueba de carga de la Unidad 2 se cita solo como contexto y no sostiene ninguna conclusión de este informe), dispositivos físicos, y el proveedor de pago real.

## 2. Línea base y versión final

Dos versiones del sistema participan en la evaluación:

- **Línea base:** el commit `ce243f3` (rama `logs-de-seguridad`), el estado exacto al comenzar la Unidad 3. Se ejecuta desde un `git worktree` aparte, con el mismo arnés de pruebas.
- **Versión final:** la etiqueta `u3-final-2`, que apunta al commit de entrega en `main`. Incluye las mejoras de la recuperación de la Evaluación 2 (C5: mínimo privilegio en montajes y broker autenticado; C8: despacho por distancia real), que la línea base no tiene. Las corridas RUN01 y RUN02 se hicieron sobre commits cuyo código (sistema y arnés) es idéntico al de la entrega; solo difieren documentos y evidencias (sección 8). Es la versión sobre la que se calculan los indicadores y se sostienen las conclusiones.

| Corrida | Commit | Rama | Inicio | Navegador | Pruebas aprobadas | Controles aprobados |
|---|---|---|---|---|---|---|
| RUN00-base | `ce243f3` | worktree de ce243f3 (HEAD desprendido; origen: logs-de-seguridad) | 2026-12-08 00:51:39 (-03:00) | chromium 156.0.8078.4 | 16/18 | 27/27 |
| RUN01 | `e9b22b8` | u3-entrega | 2026-12-08 00:57:43 (-03:00) | chromium 156.0.8078.4 | 18/18 | 27/27 |
| RUN02 | `6956cb5` | u3-entrega | 2026-12-08 01:03:45 (-03:00) | chromium 156.0.8078.4 | 18/18 | 27/27 |


Las corridas de la línea base y de la versión final **no se mezclan**: los indicadores y las conclusiones usan solo las corridas de la versión final, y la línea base se muestra aparte para compararla (entre ambas hay cambios reales de producto, las mejoras C5 y C8, y la sección 8 muestra su efecto prueba por prueba).

### Ficha del entorno de la versión final

| Elemento | Valor |
|---|---|
| Sistema operativo | Windows-11-10.0.26300-SP0 |
| Python | 3.14.4 |
| Playwright | 1.64.1 |
| Navegador | chromium 156.0.8078.4 |
| Docker (servidor) | 29.9.2 |
| Commit de la última corrida (RUN02) | `6956cb56a008c3fe67b6f2822685ff615304042b` (u3-entrega) |
| Zona horaria de los registros | -03:00 |
| Imágenes de los contenedores (id corto) | apache/activemq-classic: 61f0d3695e0e, hashicorp/vault: 750bb37c1638, mongo: 8bb4442761a6, auth: af2cccd62087, gateway: 4b0a4a510cf3, graphql: 2154d5435af3, servicios: 8829c3d4f767, tls-init: 07616303eb1a, vault-init: 38e7f0dd3722 |

Advertencias del entorno registradas en la corrida:

- 127.0.0.1:8080 (IPv4) sin respuesta (ConnectError): otro programa puede ocupar ese puerto; las pruebas usan localhost, que resuelve a IPv6


El sistema corre en un solo equipo (Windows 11, Docker Desktop). El navegador de las corridas es Chromium dirigido por Playwright; el viewport móvil es una **emulación** (390×812, escala 2, táctil) declarada en el registro de cada corrida. Cada corrida empieza con `docker compose down -v` y `docker compose up -d` (estado inicial controlado, con la semilla de datos de demostración) y registra el commit, la fecha con zona horaria, el ejecutor, el navegador y el viewport.

## 3. Inventario de flujos

Los 18 flujos salen de las pantallas del frontend. Se profundizó en los seis de mayor riesgo (los que cambian dinero, datos o permisos); el resto se cubre con los controles de regresión y con el protocolo manual de pantallas. La prioridad es **Alta** para los flujos críticos (los que se recorren con pruebas profundas), **Media** para riesgo alto o medio sin prueba profunda y **Baja** para el resto.

| ID | Flujo | Pantalla | Rol | Servicios | Riesgo | Prioridad | Por qué | Estado inicial | Pruebas que lo recorren |
|---|---|---|---|---|---|---|---|---|---|
| F01 | Consultar catálogo | #/menu | visitante | S01, S03 | bajo | Baja | Solo lectura de datos públicos | Integrado con la API real desde la Unidad 2 | P16 |
| F02 | Registro y verificación de correo | #/registro, #/verificar | visitante | S07, S38, S39 | medio | Media | Crea datos personales; el correo es simulado | Integrado con la API real desde la Unidad 2; correo simulado (doble de prueba) | P17 |
| F03 | Ingreso, sesión y salida | #/ingresar | todos | S33, S34, S35, S36 | alto | Media | Un fallo abre o bloquea el acceso a todo | Integrado con la API real desde la Unidad 2 | P01, P02, P09, P10 |
| F04 | Mis datos y cambio de clave | #/mi-cuenta | cliente | S08, S09, S37 | medio | Media | Datos personales del cliente | Integrado con la API real desde la Unidad 2 | controles de regresión y pantallas |
| F05 | Armar bowl y carrito | #/armar, #/promo, #/carrito | cliente | S01, S03 | medio | Media | Un precio mal calculado afecta el cobro | Integrado con la API real desde la Unidad 2. Incidencia previa corregida: el aviso al agregar no enlazaba al carrito | P01, P02, P04 |
| F06 | Confirmar pedido | #/checkout | cliente | S15 (pedidos, inventario, clientes) | alto | Alta | Cambia datos y reserva stock | Integrado con la API real desde la Unidad 2 | P01, P02, P03, P04, P05, P17, P18 |
| F07 | Pago en la pasarela | #/pago/:id | cliente | S27, S29 (pagos, pedidos, pasarela) | alto | Alta | Mueve dinero y cambia el estado del pedido | Integrado con la API real desde la Unidad 2; pasarela simulada (sandbox) | P01, P02, P03, P05 |
| F08 | Seguimiento del pedido | #/orden/:id | cliente | S30, S17 (GraphQL: pedidos, pagos, inventario) | alto | Alta | Datos personales y agregación entre subsistemas | Integrado con la API real desde la Unidad 2 | P01, P02, P07, P08, P09, P11, P12, P13 |
| F09 | Mis pedidos | #/mis-pedidos | cliente | S16 | medio | Media | Historial propio | Integrado con la API real desde la Unidad 2 | controles de regresión y pantallas |
| F10 | Boleta | #/boleta/:n | cliente | S18 | medio | Media | Documento de venta con datos personales | Integrado con la API real desde la Unidad 2 | controles de regresión y pantallas |
| F11 | Anular pedido | #/orden/:id | cliente, admin | S25 (pedidos, pagos, inventario) | alto | Alta | Devuelve dinero y stock | Integrado con la API real desde la Unidad 2 | P06 |
| F12 | Cocina: aceptar y dejar listo | #/admin/cocina | cocina | S16, S20, S21, S24 | alto | Alta | Cambios de estado con permisos por rol | Integrado con la API real desde la Unidad 2 | P14, P15, P18 |
| F13 | Despacho: chofer y entrega | #/admin/despacho | despacho | S16, S22, S23 | alto | Alta | Cambios de estado con permisos por rol | Integrado con la API real desde la Unidad 2 | P14, P15 |
| F14 | Caja y reportes | #/admin/caja, #/admin/reportes | admin, dueño | S26, S32 | medio | Media | Cifras de venta y agregación | Integrado con la API real desde la Unidad 2 | controles de regresión y pantallas |
| F15 | Productos y stock | #/admin | admin, dueño | S01, S02, S04, S05, S06 | medio | Media | Cambia precios y stock | Integrado con la API real desde la Unidad 2 | controles de regresión y pantallas |
| F16 | Clientes (panel) | #/admin/clientes | admin | S10, S11, S12, S13, S14 | medio | Media | Datos personales | Integrado con la API real desde la Unidad 2 | controles de regresión y pantallas |
| F17 | Usuarios internos | #/admin/usuarios | admin | S40, S41, S42, S43 | medio | Media | Cuentas con permisos | Integrado con la API real desde la Unidad 2 | controles de regresión y pantallas |
| F18 | Pedidos (panel) | #/admin/pedidos | admin | S16, S17, S25 | medio | Media | Consulta y anulación por el personal | Integrado con la API real desde la Unidad 2 | controles de regresión y pantallas |


Los flujos F02, F04, F09, F10 y F14 a F18 no tienen una prueba profunda propia: quedan cubiertos solo por controles de regresión (que verifican la API y sus reglas, no la pantalla) y por el protocolo manual. Es una limitación declarada (sección 14).

## 4. Recorrido de las solicitudes

Toda solicitud del navegador entra por el API Gateway (el único puerto publicado junto con la pasarela simulada). El gateway termina TLS, verifica el origen, limita la tasa, identifica la sesión consultando al Auth Service, aplica la matriz de rutas (el control grueso por rol) y reenvía al servicio dueño del dato con una credencial interna y la identidad como cabeceras que el navegador no puede falsificar. Cada servicio vuelve a comprobar la credencial y aplica la regla fina (por ejemplo, que un cliente solo vea sus pedidos). A cada solicitud se le asigna un `X-Request-Id` que viaja por todos los contenedores y queda en sus logs: es el hilo que une, en cada evidencia, la pantalla, la solicitud, los logs y MongoDB.

![Recorrido de una solicitud: navegador, API Gateway, servicios, MongoDB, Vault, pasarela y ActiveMQ](diagrama-solicitudes.svg)

Eventos de log que el sistema emite y que las evidencias citan (cada línea lleva el `X-Request-Id`):

| Evento | Quién lo emite | Qué registra |
|---|---|---|
| `AUTH` | gateway | Resultado de identificar la sesión |
| `RUTA` y `DESTINO` | gateway | Qué ruta resolvió y a qué servicio la envió |
| `DENEGADO` | gateway | Petición rechazada por la matriz de rutas, sin reenviarla |
| `PERMISO` | servicios | Identidad recibida y si la operación se permite o se impide |
| `SECRETO` y `VAULT` | gateway y servicios | Lectura de un secreto de Vault (nunca su valor) |
| `MONGO` | servicios | Operación sobre la base de datos del servicio |
| `CLIENTE`, `INTROSPECT`, `LOGIN` | Auth Service | Quién pide qué al servicio de identidad |

## 5. Componentes reales, sandbox y dobles de prueba

Una dependencia simulada **no acredita integración real**: lo que se valida con un doble solo vale para el contrato simulado.

| Componente | Naturaleza | Qué se afirma con él |
|---|---|---|
| Frontend (JavaScript sin framework) | Real, el que se entrega | Integración con la API real |
| API Gateway, Auth Service, GraphQL Gateway | Reales (código propio) | Autenticación, rutas, permisos, límites |
| inventario, clientes, pedidos, pagos | Reales (código propio) | Reglas de negocio y datos |
| MongoDB 7 | Real (contenedor) | Persistencia: las pruebas consultan la base directamente |
| Vault 1.18 | Real (contenedor, modo de desarrollo con TLS) | Entrega de secretos y comportamiento si cae |
| ActiveMQ + notificador | Reales (contenedor) | Mensajería; el correo final no sale a Internet |
| Pasarela de pago (Servipag) | **Sandbox: doble de prueba propio** | Solo el contrato de integración (crear transacción, notificar con firma HMAC, devolver); no acredita integración con un proveedor real |
| Geocodificador de direcciones | **Doble de prueba declarado** (11 calles con coordenadas aproximadas) | La regla de los 3 km y su integración con registro y pedidos; no la precisión de un proveedor real de mapas |
| Correo | **Doble de prueba** (el código se muestra en pantalla en modo demostración) | Solo que el sistema pide enviar el correo |
| Navegador móvil | **Emulación** de Chromium | Diseño y comportamiento a 390 px; no un teléfono real |
| Datos | Sintéticos (semilla de demostración) | Reglas, no volúmenes ni comportamiento de clientes reales |

## 6. Criterios y protocolos

Cada prueba tiene una **ficha escrita antes de ejecutarla** (`protocolos/P01.md` a `P18.md`, generadas desde `pruebas/u3/fichas.py`) con identificación, precondiciones, procedimiento, resultado esperado, verificación independiente y restauración. Hay cuatro recorridos con escenarios de éxito, rechazo y límite o recuperación (J1 a J3 son los críticos de la pauta; J4 incorpora la mejora de mínimo privilegio):

- **J1 Compra completa** (inventario, pedidos, clientes y pagos; cambia datos): P01 y P02 éxito en escritorio y móvil; P03 rechazo por precio o monto alterado y notificación sin firma; P04 rechazo por falta de stock; P05 límite (doble envío y notificación repetida); P06 recuperación (anular un pedido pagado); P17 límite (el despacho gratis se concede solo dentro de 3 km, medidos por distancia).
- **J2 Consultar un pedido** (lectura, acceso protegido y agregación GraphQL): P07 y P13 pedido propio en escritorio y móvil; P08 pedido ajeno; P09 sin sesión; P10 sesión perdida; P11 límite de costo y paginación; P12 pagos caído durante la consulta.
- **J3 Cocina y despacho** (permisos y estados): P14 flujo completo con los roles correctos; P15 roles sin permiso; P16 Vault inaccesible y recuperación.
- **J4 Aislamiento de secretos y mensajería** (mínimo privilegio): P18 cada contenedor ve solo lo suyo, el broker rechaza al anónimo y al notificador que intenta publicar, y la compra sigue funcionando.

| Criterio | Prueba | Recorrido | Escenario | Viewport | Requisitos | Criterio de aceptación |
|---|---|---|---|---|---|---|
| CA01 | P01 | J1 Compra completa | exito | escritorio | R02, R04, R07, R08, R16 | Tras armar un bowl regular de quinoa, salmón, salsa de goma, mango y edamame, confirmar y pagar en la pasarela, la pantalla muestra el pedido en 'Esperando cocina' con el pago 'Aprobado' y el total que calculó el servidor; MongoDB tiene el pedido en PAGADO con venta y boleta, un único pago APROBADO, la reserva ACTIVA y el stock de base_quinoa 1 unidad menor. |
| CA02 | P02 | J1 Compra completa | exito | movil | R02, R04, R07, R08, R19 | En un viewport móvil emulado de 390x812, el mismo recorrido de P01 termina con los mismos resultados en pantalla, API y MongoDB, y ninguna pantalla del recorrido tiene desborde horizontal. |
| CA03 | P03 | J1 Compra completa | rechazo | n/a | R08, R15, R16 | Un precio o total enviado por el navegador se ignora (el servidor calcula el total); un pago iniciado con monto 1 cobra el monto del pedido; una notificación de pago sin firma o con firma falsa se rechaza con 401; el pedido sigue en PENDIENTE_PAGO. |
| CA04 | P04 | J1 Compra completa | rechazo | escritorio | R15, R16 | Con el stock de un producto en 1, pedir 2 unidades responde 409 SIN_STOCK, la interfaz muestra un mensaje comprensible, no se crea reserva para ese pedido y el stock sigue en 1. |
| CA05 | P05 | J1 Compra completa | limite | n/a | R08, R16 | Dos creaciones de pedido con la misma clave de idempotencia devuelven el mismo pedido; dos inicios de pago con la misma clave devuelven el mismo pago; una notificación firmada repetida responde repetido=true; MongoDB tiene un solo pedido con esa idempotencia, un solo pago APROBADO y una sola venta. |
| CA06 | P06 | J1 Compra completa | recuperacion | n/a | R11, R16 | Anular un pedido pagado con motivo lo deja ANULADO, marca la venta como anulada, devuelve el pago y libera la reserva; el stock vuelve al valor anterior a la compra. |
| CA07 | P07 | J2 Consultar un pedido | exito | escritorio | R14, R15, R18 | La dueña de un pedido ve en #/orden/<id> el identificador, el estado, los pagos y los productos; la API y GraphQL (que combina pedidos, pagos e inventario) devuelven los mismos datos que MongoDB; en una sesión nueva el pedido sigue ahí. |
| CA08 | P08 | J2 Consultar un pedido | rechazo | n/a | R15 | Otra clienta que pide el pedido ajeno recibe 404 sin datos por REST y resumenPedido null por GraphQL; el documento del pedido en MongoDB no cambia; el log del backend deja constancia de la verificación de identidad y de la respuesta 404 para ese pedido. (Versión 2 del criterio: la versión 1 decía «constancia del permiso», que el log no distingue de una operación permitida.) |
| CA09 | P09 | J2 Consultar un pedido | rechazo | escritorio | R15 | Sin sesión, la operación responde 401 SIN_SESION, la interfaz lleva a la pantalla de ingreso y el log del gateway muestra la petición denegada sin reenviarla. |
| CA10 | P10 | J2 Consultar un pedido | rechazo | escritorio | R15 | Tras reiniciar el Auth Service (las sesiones están en memoria), la siguiente acción del cliente responde SESION_EXPIRADA y la interfaz vuelve a ingreso con un mensaje; no se muestran datos. |
| CA11 | P11 | J2 Consultar un pedido | limite | n/a | R18 | Una consulta cuyo costo supera 1.000 es rechazada con un mensaje de costo, y pedir más de 50 elementos por página se rechaza como entrada inválida; ninguna de las dos devuelve datos. |
| CA12 | P12 | J2 Consultar un pedido | recuperacion | escritorio | R17, R18 | Con el servicio pagos detenido, resumenPedido devuelve el pedido con pagos null y un error parcial, y la pantalla del pedido muestra 'No pudimos consultar los pagos en este momento.' sin inventar pagos; al reiniciar pagos, la consulta vuelve a mostrar los pagos. |
| CA13 | P13 | J2 Consultar un pedido | exito | movil | R14, R19 | En el viewport móvil emulado, la dueña ve el mismo pedido con los mismos datos que en P07 y sin desborde horizontal. |
| CA14 | P14 | J3 Cocina y despacho | exito | escritorio | R06, R09, R10 | Cocina acepta y marca listo un pedido de despacho y el encargado de despacho asigna chofer y registra la entrega desde la interfaz; MongoDB muestra el pedido ENTREGADO con los pasos en orden, el chofer asignado y los actores con nombre y rol ('… (Cocina)' y '… (Encargado de despacho)'). |
| CA15 | P15 | J3 Cocina y despacho | rechazo | n/a | R06, R15 | Despacho no puede aceptar (403) y cocina no puede despachar (403); un cliente que pide GET /pedidos?cola=cocina no obtiene la cola de cocina: el servicio filtra por dueña y solo recibe sus propios pedidos, sin el de otra clienta; el estado del pedido en MongoDB no cambia. (Versión 2 del criterio: la versión 1 esperaba 403 también para el cliente, lo que contradecía el diseño de la Unidad 2; ver el registro de cambios de criterio en incidencias.md.) |
| CA16 | P16 | J3 Cocina y despacho | recuperacion | escritorio | R17 | Con Vault desconectado de la red privada, tras 31 segundos el catálogo responde 503 SECRETOS_NO_DISPONIBLES y la interfaz muestra un mensaje comprensible; al reconectar Vault, el catálogo vuelve a responder 200. |
| CA17 | P17 | J1 Compra completa | limite | escritorio | R07 | El servidor decide el despacho por la distancia de la dirección al local (3 km), no por la comuna: «Av. Apoquindo 4500» (Las Condes) queda a más de 3 km y su pedido con despacho se rechaza con 400 FUERA_DE_RADIO indicando los kilómetros; «Av. Vitacura 1000» (Vitacura) queda a menos de 3 km y se acepta con 201; una dirección que no se puede ubicar se rechaza con 400 DIRECCION_NO_UBICABLE; el formulario de registro de la interfaz avisa la distancia y no solo la comuna; y en MongoDB no queda ningún pedido de los casos rechazados. |
| CA18 | P18 | J4 Aislamiento de secretos y mensajería | rechazo | n/a | R20 | Dentro de cada contenedor solo se ven los archivos de su propio componente en /run/tls y /run/vault (ningún certificado, clave o token ajeno); desde el gateway no se puede leer la clave privada ni el token de pagos; ActiveMQ rechaza una conexión sin credenciales; pedidos, con sus credenciales de Vault, sí puede publicar (control positivo); el notificador no puede publicar en /queue/cocina; y tras una compra pagada el notificador consume el aviso a cocina (el flujo sigue funcionando). |


**Cómo se evita que el arnés mienta.** Ningún estado está escrito de antemano: cada prueba compara lo observado con el esperado de su ficha y el arnés registra `aprobada`, `fallida`, `bloqueada` o `no_ejecutada`. Una excepción inesperada es `fallida`; si no se cumplen las precondiciones, todas las pruebas quedan `no_ejecutada` con el motivo. Las pruebas que cambian o dependen de datos (P01 a P08, P12, P14, P15 y P17) comprueban cada afirmación por **más de una fuente independiente**: la pantalla, la respuesta de la API y una consulta directa a MongoDB con `mongosh` dentro del contenedor. Las que no cambian datos (P09, P10, P11, P16 y P18) se comprueban con la API, la interfaz, los nombres de archivo dentro de los contenedores y los logs, sin consulta a la base. Las evidencias no deben contener cookies, cabeceras de autenticación, tokens ni contraseñas: solo se guardan cabeceras de una lista permitida, el token de pago se enmascara, y el arnés **escanea** el paquete con una lista de patrones conocidos y marca la corrida como no entregable si encuentra un secreto (el escaneo es una red de seguridad, no una garantía).

**Cambios de criterio.** Una vez escritos los criterios no se cambian para convertir un fallo en aprobación. Se corrigió uno durante los ensayos, antes de toda corrida oficial, porque el criterio contradecía el diseño: CA15 (ver `protocolos/README.md` y la sección 9).

## 7. Estrategia de integración y bitácora

El frontend ya consumía la API real desde la Unidad 2, de modo que esta evaluación no es una integración desde cero sino una **validación incremental** de lo integrado. El orden fue:

1. **Línea base y alcance:** fijar el commit de partida, el inventario de flujos y los requisitos.
2. **Protocolos antes de ejecutar:** criterios y fichas (versión 1, confirmada en git).
3. **Arnés mínimo y recorrido por recorrido:** primero el núcleo (estados, indicadores, evidencias, saneamiento), luego los recolectores (red, logs, MongoDB), el entorno y el ejecutor; después cada recorrido (J1, J2, J3), ejecutándolo en ensayo antes de pasar al siguiente.
4. **Contratos frontend–gateway:** un verificador estático compara las 38 llamadas distintas del JavaScript con las rutas del gateway (`contratos.md`): todas existen; tres rutas del gateway no las usa la interfaz.
5. **Regresión antes de continuar:** las suites existentes y los casos de punta a punta de la Unidad 2 se ejecutan como controles de regresión (C01…) dentro de cada corrida, y se informan aparte de las pruebas P.
6. **Corridas oficiales** desde un estado inicial limpio, con el repositorio sin cambios sin confirmar.

La bitácora (`bitacora.md`) se genera del historial de git: fecha, commit, mensaje y archivos agrupados por componente; las dos últimas columnas (diferencia de contrato, siguiente acción) se completan a mano cuando un cambio altera un contrato. Detalle de contratos: `contratos.md`.

## 8. Ejecución y resultados

| Prueba | Título | Tipo | Viewport | RUN00-base | RUN01 | RUN02 | Consolidado |
|---|---|---|---|---|---|---|---|
| P01 | Compra completa en escritorio | exito | escritorio | aprobada | aprobada | aprobada | aprobada |
| P02 | Compra completa en móvil | exito | movil | aprobada | aprobada | aprobada | aprobada |
| P03 | Precio, monto y notificación alterados | rechazo | n/a | aprobada | aprobada | aprobada | aprobada |
| P04 | Pedido sin stock suficiente | rechazo | escritorio | aprobada | aprobada | aprobada | aprobada |
| P05 | Doble envío y notificación repetida | limite | n/a | aprobada | aprobada | aprobada | aprobada |
| P06 | Anular un pedido pagado | recuperacion | n/a | aprobada | aprobada | aprobada | aprobada |
| P07 | Consultar un pedido propio | exito | escritorio | aprobada | aprobada | aprobada | aprobada |
| P08 | Consultar el pedido de otra persona | rechazo | n/a | aprobada | aprobada | aprobada | aprobada |
| P09 | Consultar sin sesión | rechazo | escritorio | aprobada | aprobada | aprobada | aprobada |
| P10 | Sesión expirada | rechazo | escritorio | aprobada | aprobada | aprobada | aprobada |
| P11 | Consulta GraphQL que excede el límite | limite | n/a | aprobada | aprobada | aprobada | aprobada |
| P12 | Pagos caído durante la consulta | recuperacion | escritorio | aprobada | aprobada | aprobada | aprobada |
| P13 | Consultar un pedido en móvil | exito | movil | aprobada | aprobada | aprobada | aprobada |
| P14 | Cocina y despacho con los roles correctos | exito | escritorio | aprobada | aprobada | aprobada | aprobada |
| P15 | Roles sin permiso | rechazo | n/a | aprobada | aprobada | aprobada | aprobada |
| P16 | Vault inaccesible y recuperación | recuperacion | escritorio | aprobada | aprobada | aprobada | aprobada |
| P17 | Despacho gratis solo dentro de 3 km | limite | escritorio | fallida | aprobada | aprobada | aprobada |
| P18 | Mínimo privilegio en montajes y broker | rechazo | n/a | fallida | aprobada | aprobada | aprobada |


### Lectura de los resultados

- **Evolución desde la línea base.** Es la lectura más importante de esta sección. La línea base (`RUN00-base`, commit `ce243f3`) aprobó 16 de las 18 pruebas y **falló P17 y P18**: P18 vio 209 archivos de TLS ajenos y 73 tokens de Vault ajenos dentro de los contenedores, una lectura cruzada del gateway posible y un broker que aceptaba conexiones anónimas y publicaciones del notificador; P17 concedió despacho a una dirección de Las Condes a 5,3 km del local y se lo negó a otra de Vitacura a 2,5 km, porque decidía por comuna. La versión final (`RUN01` y `RUN02`) aprobó las 18 y los 27 controles de regresión en las dos corridas. La diferencia entre ambas son las mejoras C5 y C8 de la recuperación de la Evaluación 2; los resultados de las dos versiones no se suman como si fueran una sola muestra.
- **Resultado de la versión final.** 18 de 18 pruebas distintas y 27 de 27 controles aprobados en `RUN01` y en `RUN02`, sin intermitencias, bloqueos ni pruebas no ejecutadas. Cada corrida parte de un estado limpio (`down -v` y `up -d --build`) con el repositorio sin cambios sin confirmar y deja 152 evidencias numeradas.
- **Qué falló y qué no se debe leer de ahí.** Los dos fallos de la línea base son brechas que ya conocía la retroalimentación de la Evaluación 2; el arnés las detecta y las mide, no las descubrió por casualidad. Que la versión final apruebe todo no prueba ausencia de defectos: significa que, en estos escenarios y con estos datos, el sistema se comportó como indican los criterios.
- **Por qué RUN01 y RUN02 tienen commits distintos.** El arnés exige partir con el repositorio limpio, y entre las dos corridas hubo que confirmar la evidencia de `RUN01`. Los dos commits difieren solo en documentos y evidencias: el código del sistema y el del arnés son idénticos entre ambos (comprobado con `git diff`).
- **Series anteriores, archivadas.** Antes de esta serie se hicieron otras dos, conservadas sin modificar: la serie 1 (`evidencias/serie1/`), con la primera versión del arnés, que una revisión independiente corrigió (hallazgos RV-01 a RV-07), y la serie 2 (`evidencias/serie2-sin-mejoras/`), con 16 pruebas sobre el sistema antes de incorporar las mejoras C5 y C8. Ambas dieron 16 de 16 y 27 de 27. No entran a los indicadores: esta serie repite todo sobre la versión que se entrega y agrega P17 y P18.
- **Qué muestran los escenarios de rechazo y de límite.** Las pruebas de rechazo, de límite y de recuperación aprobaron porque el sistema **rechazó o se recuperó como debía**, no porque nada pasara: por ejemplo, P03 envía un precio y un monto falsos y una notificación sin firma, y verifica en MongoDB que el pedido quedó en `PENDIENTE_PAGO` con el total calculado por el servidor; P08 compara la huella del documento del pedido antes y después del intento ajeno; P17 verifica en MongoDB que los pedidos rechazados por distancia no se crearon; P18 comprueba, con un control positivo, que el broker rechaza al anónimo y no «porque esté caído».
- **Cómo se sabe que el arnés compara de verdad.** Durante los ensayos fallaron pruebas por supuestos errados de la propia prueba (sección 9, hallazgos HE-01 a HE-06), y en la línea base fallan P17 y P18 con datos reales: un arnés que aprueba por construcción no habría fallado.
- **Qué no se puede concluir.** Dos repeticiones sin intermitencias no demuestran que no existan; los controles de regresión verifican la API y sus reglas, no las pantallas; la pasarela, el correo y el geocodificador son dobles de prueba; el móvil es una emulación.
- **Zonas horarias.** Los registros de las corridas usan la hora local del equipo con su zona (UTC−3); los logs de los contenedores están en UTC, de modo que una misma petición aparece con tres horas de diferencia entre el registro y sus logs. La unión se hace por el `X-Request-Id`, no por la hora.
- **Imágenes.** Cada registro anota el id de las imágenes de los contenedores; el arnés las reconstruye desde el código del sistema bajo prueba en cada corrida (`up -d --build`), de modo que la línea base ejecutó realmente el código de `ce243f3`.


Pruebas distintas planificadas: **18**. Corridas de la versión final: **2** (por tanto, ejecuciones individuales de prueba: **36**). Controles de regresión por corrida: **27**. Pruebas distintas y repeticiones se cuentan por separado.

**Regla de consolidación (fijada antes de ejecutar).** Una prueba distinta es `aprobada` si lo fue en todas las corridas de la versión final; aprobada en una y fallida en otra es `intermitente` y cuenta como no aprobada; fallida en alguna es `fallida`; si no falló pero alguna corrida la dejó `bloqueada` o `no_ejecutada`, se informa así y no cuenta como aprobada. Los resultados completos, incluidos los de la línea base, están en `registro-ejecuciones.md`.

## 9. Incidencias y correcciones

Se distinguen cuatro tipos de registro (detalle completo en `incidencias.md`):

| Tipo | Cantidad | Qué son |
|---|---|---|
| Incidencias del sistema (INC) | 5 | INC-01 captura «Entregado» duplicada (corregida en la Unidad 2, `03594d1`); INC-02 el aviso de producto agregado no enlazaba al carrito (corregida en `ce243f3`, validada por P01 y P02); INC-03 Vault vuelve sellado tras reiniciar el equipo (abierta, con mitigación documentada); **INC-04** broker y montajes sin mínimo privilegio y **INC-05** despacho por comuna en vez de por distancia (ambas cerradas en la versión final y **demostradas** por P18 y P17 fallidas en la línea base) |
| Cambios de criterio (CC) | 3 | CC-01 (CA15), CC-02 (CA14) y CC-03 (CA08): los tres hechos antes de las corridas oficiales de su serie, y el último hizo el criterio más estricto |
| Hallazgos de los ensayos (HE) | 6 | Errores de las propias pruebas o del ejecutor; no son defectos del sistema |
| Hallazgos de la revisión final (RV) | 7, corregidos | Debilidades del expediente (no del sistema) que obligaron a repetir las corridas de la serie 1; ver la sección 4 de `incidencias.md` |

**Las corridas de la versión final no abrieron incidencias nuevas**: las 18 pruebas y los 27 controles aprobaron en `RUN01` y en `RUN02`. Las incidencias que sí se corrigieron para llegar a esta versión (INC-04 e INC-05) salen de la retroalimentación de la Evaluación 2 y las prueban P18 y P17 en la línea base. La búsqueda de defectos se acredita por escenarios: de las 18 pruebas, 5 son de éxito, 7 de rechazo (precio o firma alterados, falta de stock, pedido ajeno, sin sesión, sesión perdida, roles sin permiso, aislamiento de secretos y broker), 3 de límite (idempotencia, límites de GraphQL y despacho a 3 km) y 3 de recuperación (anular un pedido pagado, pagos caído y Vault desconectado); además de los 27 controles de regresión de la Unidad 2 en cada corrida.

**Correcciones con validación posterior (para la defensa).** Las dos que se pueden explicar de punta a punta son INC-04 e INC-05: el síntoma lo da la línea base (P18 y P17 fallidas con cifras concretas), la causa está en el código anterior (volúmenes completos en todos los contenedores y broker abierto; una lista de comunas en vez de distancia), el cambio son los commits `30d3471` y `1fd92fc`, y la validación posterior son P18 y P17 aprobadas en `RUN01` y `RUN02` más los 27 controles de regresión. Una tercera, INC-02 (el aviso sin enlace al carrito), la validan P01 y P02 porque hacen clic en ese enlace.

**Riesgo pendiente.** INC-03 sigue abierta: tras reiniciar el equipo hay que ejecutar `docker compose up -d` para desbloquear Vault. Además, el geocodificador del despacho es un doble de prueba y los archivos de cada contenedor son legibles dentro de su carpeta propia (ver las limitaciones del informe).


El registro completo (síntoma, impacto, pasos, esperado, evidencia, causa, corrección, versión, nueva ejecución y estado) está en `incidencias.md`. Solo se registran incidencias reales.

## 10. Indicadores

Calculados sobre las corridas de la versión final con la regla de consolidación anterior. Un denominador cero se informa como «no calculable», nunca como 100 %.

| Indicador | Fórmula | Valor | Porcentaje | Nota |
|---|---|---|---|---|
| Cobertura del diseño | requisitos en alcance con al menos una prueba / requisitos en alcance | 15 / 20 | 75,0 % |  |
| Ejecución del plan | pruebas ejecutadas / pruebas planificadas | 18 / 18 | 100,0 % |  |
| Aprobación observada | pruebas aprobadas / pruebas ejecutadas | 18 / 18 | 100,0 % |  |
| Logro demostrado | requisitos en alcance con todas sus pruebas aprobadas y conclusión plena / requisitos en alcance | 13 / 20 | 65,0 % |  |


Cómo leerlos: la **cobertura del diseño** dice cuánto del alcance tiene pruebas definidas; la **ejecución del plan** dice cuántas de esas pruebas se llegaron a ejecutar; la **aprobación observada** dice cuántas de las ejecutadas pasaron; y el **logro demostrado** dice cuántos requisitos tienen todas sus pruebas aprobadas y cuya conclusión no quedó limitada a «parcialmente demostrada» (un requisito parcial no cuenta: por eso R19, sostenido solo con emulación móvil, y R07, cuya regla de distancia usa un geocodificador de demostración, no suman). Un requisito cubierto solo por controles de regresión (R01, R05, R12 y R13: 4 de 19) **no** cuenta ni en la cobertura del diseño ni en el logro demostrado; se informa aparte, con su conclusión «parcialmente demostrada». R03 (promociones) no tiene ni prueba ni control automático y queda «no demostrado». Las pruebas bloqueadas o no ejecutadas no respaldan ningún logro.

## 11. Matriz de conclusiones

Cada conclusión indica su resultado (demostrada, parcialmente demostrada o no demostrada), derivado automáticamente del estado consolidado de sus pruebas y limitado por lo que la evidencia puede sostener. La matriz completa requisito–flujo–prueba–evidencia está en `trazabilidad.csv`.

| ID | Afirmación | Requisitos | Criterios | Pruebas y resultados por corrida | Evidencias | Resultado | Límite de validez | Riesgo pendiente | Próxima acción |
|---|---|---|---|---|---|---|---|---|---|
| K01 | Un cliente completa una compra desde la interfaz (armar, confirmar, pagar, ver el pedido pagado) y el pedido, el pago, la venta, la reserva y el stock quedan consistentes en MongoDB. | R02, R04, R07, R08, R16 | CA01, CA02 | P01, P02 (P01: aprobada / aprobada; P02: aprobada / aprobada) | RUN01: E001–E030 (30); RUN02: E001–E030 (30) | **demostrada** | Un bowl de una receta, retiro en local, cuenta de demostración; pasarela simulada (el resultado vale para el contrato simulado, no para el proveedor real); móvil emulado. | Promociones, despacho a domicilio y otros medios de pago no tienen prueba profunda. | Agregar una prueba profunda de promoción y de despacho a domicilio. |
| K02 | El servidor calcula el total y el monto cobrado: un precio o monto alterado por el cliente se ignora, y una notificación de pago sin firma o con firma falsa se rechaza sin cambiar el pedido. | R08, R15, R16 | CA03 | P03 (P03: aprobada / aprobada) | RUN01: E031–E037 (7); RUN02: E031–E037 (7) | **demostrada** | Solo las alteraciones probadas (precio y total del pedido, monto del pago, firma ausente y firma falsa); no es una prueba de penetración. | Otras manipulaciones del cuerpo de la solicitud no se probaron. | Ampliar con una prueba por campo manipulable. |
| K03 | Cuando no alcanza el stock, el pedido se rechaza con un mensaje comprensible y no queda ningún pedido ni reserva. | R15, R16 | CA04 | P04 (P04: aprobada / aprobada) | RUN01: E038–E048 (11); RUN02: E038–E048 (11) | **demostrada** | Un producto con stock 1 y un pedido de 2 unidades; una sola cuenta. | La competencia entre dos compras simultáneas por la última unidad no se probó. | Prueba concurrente de la última unidad. |
| K04 | Repetir la misma solicitud (mismas claves de idempotencia) o la misma notificación de pago no duplica el pedido, el pago, la venta ni el cambio de estado. | R08, R16 | CA05 | P05 (P05: aprobada / aprobada) | RUN01: E049–E058 (10); RUN02: E049–E058 (10) | **demostrada** | Repeticiones secuenciales, no simultáneas. | Repeticiones en paralelo no se probaron. | Prueba con solicitudes simultáneas. |
| K05 | Anular un pedido pagado lo deja ANULADO, anula la venta, devuelve el pago y libera la reserva y el stock. | R11, R16 | CA06 | P06 (P06: aprobada / aprobada) | RUN01: E059–E069 (11); RUN02: E059–E069 (11) | **demostrada** | Anulación hecha por la dueña del pedido, con pago aprobado en la pasarela simulada; la devolución vale para el contrato simulado. | Anulación por el administrador y pedidos en preparación no tienen prueba profunda. | Agregar esos dos escenarios. |
| K06 | La pantalla del pedido, la API REST, la consulta GraphQL (pedidos, pagos e inventario) y MongoDB muestran los mismos datos, y el pedido persiste en una sesión nueva. | R14, R18 | CA07, CA13 | P07, P13 (P07: aprobada / aprobada; P13: aprobada / aprobada) | RUN01: E070–E105 (15); RUN02: E070–E105 (15) | **demostrada** | Pedido pagado de un bowl; el viewport móvil es una emulación. | Pedidos con varias líneas o con promoción no se compararon campo a campo. | Comparar un pedido con varias líneas. |
| K07 | El acceso a un pedido está protegido: otra clienta recibe 404 sin datos (REST) y null (GraphQL) sin alterar el pedido, quien no tiene sesión recibe 401 y la interfaz lo lleva a ingresar, y una sesión perdida vuelve a ingresar con un aviso. | R15 | CA08, CA09, CA10 | P08, P09, P10 (P08: aprobada / aprobada; P09: aprobada / aprobada; P10: aprobada / aprobada) | RUN01: E078–E090 (13); RUN02: E078–E090 (13) | **demostrada** | Dos cuentas de demostración; la sesión se pierde reiniciando el servicio de autenticación (no por vencimiento de tiempo). | Vencimiento por inactividad no se probó con espera real. | Probar el vencimiento por inactividad con un tiempo corto configurado. |
| K08 | GraphQL rechaza una consulta que supera el costo permitido y una página de más de 50 elementos, sin devolver datos. | R18 | CA11 | P11 (P11: aprobada / aprobada) | RUN01: E091–E093 (3); RUN02: E091–E093 (3) | **demostrada** | Una consulta costosa y una página de 51. | Otras formas de consulta abusiva (alias repetidos, profundidad) no se probaron. | Ampliar los casos de abuso. |
| K09 | Si una dependencia cae, el sistema responde de forma controlada y se recupera: con pagos detenido la pantalla del pedido avisa sin inventar pagos, y con Vault desconectado el catálogo responde 503 y vuelve a 200 al reconectar. | R17 | CA12, CA16 | P12, P16 (P12: aprobada / aprobada; P16: aprobada / aprobada) | RUN01: E094–E129 (9); RUN02: E094–E129 (9) | **demostrada** | Caída total y breve de un servicio a la vez; no se probaron lentitud, cortes parciales ni caídas simultáneas. | Otras dependencias (Mongo, ActiveMQ) no se probaron. | Pruebas de caída de Mongo y de ActiveMQ. |
| K10 | Cocina y despacho solo pueden hacer lo suyo: el flujo completo funciona con los roles correctos y deja al actor en el historial, y los roles cruzados reciben 403 sin cambiar el pedido. | R06, R09, R10, R15 | CA14, CA15 | P14, P15 (P14: aprobada / aprobada; P15: aprobada / aprobada) | RUN01: E106–E125 (20); RUN02: E106–E125 (20) | **demostrada** | Un pedido con despacho a domicilio y los roles de demostración. | Retiro en local y el rol administrador en estas pantallas no tienen prueba profunda. | Agregar el flujo de retiro. |
| K11 | Las pantallas del recorrido de compra y de consulta no se desbordan horizontalmente en un móvil emulado y completan las mismas acciones que en escritorio. | R19 | CA02, CA13 | P02, P13 (P02: aprobada / aprobada; P13: aprobada / aprobada) | RUN01: E016–E105 (22); RUN02: E016–E105 (22) | **parcialmente demostrada** | Emulación de Chromium (390×812): no es un teléfono real ni otro motor de navegador; el protocolo manual (`responsive-manual.md`) queda pendiente de ejecutar. | Comportamiento en dispositivos y navegadores reales. | Ejecutar el protocolo manual en un teléfono real. |
| K12 | Los requisitos de catálogo, registro, mantenedores y reportes siguen cumpliéndose tras la integración, según los controles de regresión de la Unidad 2. | R01, R05, R12, R13 | — | — (controles de regresión) | ver registro de controles | **parcialmente demostrada** | Son controles ya existentes (suites y casos de punta a punta), no pruebas diseñadas para esta evaluación; verifican contratos de API y reglas, no la pantalla completa. La descarga de CSV se arma en el navegador y no tiene control automático. | Las pantallas de administración y de registro no tienen recorrido propio. | Agregar recorridos profundos de administración y de registro. |
| K14 | El despacho gratis se concede según la distancia real de la dirección al local (3 km) y no según la comuna: se rechaza, con los kilómetros, a quien queda más lejos; se acepta a quien queda dentro aunque su comuna no figurara en la lista anterior; una dirección que no se puede ubicar no recibe despacho; y el formulario de registro lo avisa con la distancia. | R07 | CA17 | P17 (P17: aprobada / aprobada) | RUN01: E130–E143 (14); RUN02: E130–E143 (14) | **parcialmente demostrada** | La ubicación la hace un geocodificador de demostración (11 calles con coordenadas aproximadas), un doble de prueba declarado: quedan probadas la regla y el servicio, no la precisión de un proveedor real de mapas; distancia en línea recta. | Las direcciones fuera de esas calles no reciben despacho, y no se midió la cobertura con direcciones reales. | Conectar un proveedor de geocodificación real detrás de la misma interfaz y repetir P17 con direcciones reales. |
| K15 | Cada componente accede solo a sus propios certificados, claves y tokens, y el broker ActiveMQ exige identidad y permisos por cola sin romper la compra: ningún contenedor ve archivos de otro, la lectura cruzada se deniega, el broker rechaza la conexión anónima y al notificador cuando intenta publicar, y el notificador sigue consumiendo los avisos de los pedidos pagados. | R20 | CA18 | P18 (P18: aprobada / aprobada) | RUN01: E144–E147 (4); RUN02: E144–E147 (4) | **demostrada** | Docker Compose local con volúmenes y subpath; dentro de cada carpeta los archivos son legibles (644) porque cada imagen corre con otro usuario; la clave del almacén de ActiveMQ no pasa por Vault; no se probó un orquestador real. | Un componente comprometido sigue pudiendo leer sus propios secretos (es lo esperable), y no se prueban Docker secrets ni Kubernetes. | Pasar la clave del almacén del broker por Vault y repetir P18 en un orquestador con secretos montados por servicio. |
| K13 | Las promociones armables (combo con bebida, dúo de bowls) funcionan integradas con el backend. | R03 | — | — (sin prueba ni control) | — | **no demostrada** | No hay prueba ni control automático de promociones: solo el análisis estático de contratos (`contratos.md`) comprueba que las rutas que usa la pantalla existen en el gateway. | Una promoción mal calculada o que no se pueda agregar al carrito no se detectaría. | Agregar una prueba profunda de promoción (armar, agregar, confirmar y pagar). |


## 12. Amenazas a la validez

- **Independencia de las pruebas.** Las pruebas las diseñó quien conoce el sistema por dentro, de modo que pueden compartir supuestos con la implementación (en los ensayos aparecieron varios, ver la sección 9). Se mitiga con verificación independiente en MongoDB, con criterios escritos antes de ejecutar y con el escaneo de secretos, pero no se elimina.
- **Datos sintéticos.** Una semilla pequeña de demostración; no hay volúmenes, datos sucios ni comportamientos de clientes reales.
- **Emulación móvil.** Los resultados de móvil valen para Chromium a 390×812, no para un teléfono real ni para otros motores.
- **Pasarela y correo simulados.** Los resultados con ellos valen para el contrato simulado.
- **Entorno local.** Un solo equipo, sin latencia de red real ni balanceo. Una advertencia del entorno: en esta máquina `localhost` resuelve a IPv6 y otro programa ocupa `127.0.0.1:8080`; el arnés usa `localhost` y registra la advertencia en cada corrida.
- **Escenarios acotados.** Cada prueba cubre un caso representativo, no todas las variantes; las conclusiones son por afirmación con su límite, sin afirmaciones universales.
- **Tiempo.** Las caídas de dependencias (P12, P16) son totales y breves; no se probaron degradaciones parciales.

## 13. Decisiones sobre analítica y gRPC

**Analítica:** no se agrega. El sistema no necesita medir el uso de los clientes para cumplir los requisitos del caso, y recolectar eventos de comportamiento agregaría datos personales y una superficie nueva sin un requisito que la justifique. La observabilidad que sí necesita (seguir una petición de punta a punta) ya existe con el `X-Request-Id` y los logs.

**gRPC:** no se agrega. Las llamadas entre servicios son pocas y simples (cotizar, reservar, consultar la ficha, confirmar un pago), con latencias de milisegundos en una red privada; REST sobre TLS con credencial por servicio las cubre y mantiene un solo estilo de contrato verificable por el arnés. gRPC se reconsideraría si apareciera una llamada interna de alto volumen o con transmisión de datos. Es la misma decisión de la Unidad 2 (ADR 0001), con este fundamento actualizado a la luz de lo que se pudo probar.

## 14. Limitaciones

- Los flujos no críticos y los requisitos R01, R05, R12 y R13 se sostienen solo con controles de regresión, que verifican la API y sus reglas, no la pantalla completa; por eso su conclusión es, como máximo, «parcialmente demostrada». R03 (promociones armables) no tiene ni prueba ni control automático: su conclusión es «no demostrada» y es el hueco más claro de esta evaluación.
- El protocolo manual responsivo (`responsive-manual.md`) está definido pero su ejecución en un teléfono real no forma parte de las corridas automáticas.
- El geocodificador que mide la distancia del despacho es un doble de prueba (11 calles con coordenadas aproximadas): las direcciones fuera de esas calles no reciben despacho y la precisión no se contrastó con un proveedor real de mapas (por eso R07 queda «parcialmente demostrada»).
- El aislamiento de secretos (R20) se probó con volúmenes y `subpath` de Docker Compose en un solo equipo; no se probó un orquestador real.
- No hay pruebas de concurrencia ni de carga.
- Las dependencias externas (pasarela, correo) son dobles de prueba.
- El resultado describe la versión identificada en la sección 2; cualquier cambio posterior es una versión nueva.

## 15. Reproducción, restauración y defensa

**Requisitos:** Windows con Docker Desktop, Python 3.14 con `playwright` (Chromium instalado), `httpx` y `pytest`, y git.

**Reproducir una corrida completa desde un estado limpio:**

```powershell
git checkout u3-final-2
python pruebas/u3/ejecutar.py --run RUN03 --regresion
```

El comando reinicia el entorno (`docker compose down -v` y `up -d`), espera a que todo esté sano, ejecuta las 18 pruebas, luego los controles de regresión, y deja el registro y las evidencias en `docs/unidad3/evidencias/RUN03/`. Opciones útiles: `--solo P01,P02` (algunas pruebas), `--ensayo` (escribe en `.ensayo/` y no entra al expediente), `--sin-reiniciar` (usa el entorno que ya está levantado).

**Restauración.** Después de una corrida, el estado de los datos no se restaura por sí solo: se reinicia con `docker compose down -v` y `docker compose up -d` (lo que ya hace el arnés al comenzar). Las pruebas que cambian un dato que otra necesita lo restauran en su `finally` (por ejemplo, el stock de P04). Si una corrida muere con un servicio detenido o con Vault desconectado, el arnés lo restaura al comenzar la siguiente.

**Regenerar los documentos del expediente:**

```powershell
python -m pruebas.u3.construir
```

**Defensa.** `defensa.md` contiene el guion y la cadena probatoria de cada conclusión principal (qué prueba, qué ejecución, qué evidencias y cómo mostrarlas).

## 16. Contribuciones

El trabajo lo realizó Kevin Muñoz Castillo: diseño del plan de pruebas, arnés, recorridos, ejecución, análisis e informe, y la preparación de la defensa. El historial de git (`bitacora.md`) es el registro de cada cambio con su fecha y su commit.
