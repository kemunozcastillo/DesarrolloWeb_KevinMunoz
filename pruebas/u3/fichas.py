"""Requisitos, flujos y fichas de prueba de la Unidad 3 (protocolo v3: v1 más P17, P18 y R20, escritos antes de la serie final).

Todo esto se escribió ANTES de ejecutar ninguna prueba: los criterios no se adaptan al resultado obtenido.
Cualquier cambio posterior se registra en la bitácora con su motivo y las pruebas que deben repetirse.
"""

from pruebas.u3.nucleo import Ficha

# ---------------------------------------------------------------------------------------------- requisitos
REQUISITOS: dict[str, str] = {
    "R01": "Catálogo por categorías, con dos tamaños y reglas de armado (recargos por extra e ingredientes premium) [R1 de la Unidad 2]",
    "R02": "Armar un bowl personalizado y ver su precio [R2]",
    "R03": "Promociones armables (combo con bebida, dúo de bowls) [R3]",
    "R04": "Carrito de compra [R4]",
    "R05": "Registro de clientes con verificación del correo [R5]",
    "R06": "Ingreso de clientes y de usuarios internos con perfiles: administrador, dueño, cocina y encargado de despacho [R6]",
    "R07": "Venta solo a clientes registrados; retiro en local o despacho gratis dentro de 3 km [R7]",
    "R08": "Pago en línea en Servipag; con el pago confirmado se registra la venta y se emite la boleta [R8]",
    "R09": "Cocina recibe los pedidos pagados en orden de llegada, los acepta y los marca listos [R9]",
    "R10": "Despacho asigna chofer y registra la entrega; los retiros quedan listos en el local [R10]",
    "R11": "Anulación con motivo mientras cocina no acepte; si estaba pagado, se devuelve el pago [R11]",
    "R12": "Mantenedores: productos (precio, disponibilidad, stock), clientes y usuarios internos [R12]",
    "R13": "Caja web del día y reporte de ventas por período, descargable en CSV [R13]",
    "R14": "Seguimiento del pedido, boleta e historial del cliente [R14]",
    "R15": "Acceso protegido: sin sesión o con sesión expirada, rol sin permiso y recurso ajeno no entregan ni modifican datos",
    "R16": "Integridad: el servidor decide los precios, los totales y el estado de un pago; una repetición no duplica efectos",
    "R17": "Una dependencia privada caída o lenta produce una respuesta controlada y comprensible, y el sistema se recupera",
    "R18": "Agregación GraphQL de varios subsistemas con permisos por campo y recurso, y límites de costo y paginación",
    "R19": "Interfaz responsiva: las acciones, validaciones y mensajes funcionan en escritorio y móvil contra el mismo backend",
    "R20": "Mínimo privilegio en secretos y mensajería: cada componente accede solo a sus propios certificados, claves y tokens, y el broker exige identidad y permisos por cola [mejora C5 de la recuperación de la Evaluación 2]",
}
ALCANCE: list[str] = [f"R{n:02d}" for n in range(1, 21)]

# Requisitos sin protocolo profundo (P01-P16): se cubren con controles de regresión ya existentes; el origen
# de cada control es una suite o un caso de la Unidad 2 (los IDs C01... los asigna `regresion.py`, uno por caso o suite).
# Un requisito con un control no es un requisito "demostrado en profundidad": los indicadores los cuentan aparte.
CONTROLES: dict[str, list[str]] = {
    "R01": ["pytest servicios: reglas de armado y cotización en el servidor", "caso 7.1 (catálogo anónimo)"],
    "R03": ["contratos frontend–gateway (las rutas que usa la pantalla de promociones)", "protocolo manual responsive (pantalla de promociones)"],
    "R05": ["pytest servicios: registro de clientes", "npm test auth-service: cuenta nueva sin verificar no entra"],
    "R12": ["pytest servicios: mantenedores de inventario y clientes", "caso 7.3 (administración desde un rol sin permiso)"],
    "R13": ["caso 8.3 (reporte de ventas con agregación)", "contratos frontend–gateway (la ruta /reportes/ventas que alimenta el reporte y el CSV)"],
}

# Qué flujos del inventario (F01-F18) recorre cada prueba: es el eslabón requisito -> flujo -> prueba de la trazabilidad.
FLUJOS_POR_PRUEBA: dict[str, list[str]] = {
    "P01": ["F03", "F05", "F06", "F07", "F08"], "P02": ["F03", "F05", "F06", "F07", "F08"],
    "P03": ["F06", "F07"], "P04": ["F05", "F06"], "P05": ["F06", "F07"], "P06": ["F11"],
    "P07": ["F08"], "P08": ["F08"], "P09": ["F03", "F08"], "P10": ["F03"], "P11": ["F08"], "P12": ["F08"], "P13": ["F08"],
    "P14": ["F12", "F13"], "P15": ["F12", "F13"], "P16": ["F01"], "P17": ["F02", "F06"], "P18": ["F06", "F12"],
}

# ---------------------------------------------------------------------------------------------- flujos
_F = lambda nombre, pantalla, rol, servicios, riesgo, just, inicial, critico=False: {  # noqa: E731
    "nombre": nombre, "pantalla": pantalla, "rol": rol, "servicios": servicios, "riesgo": riesgo,
    "justificacion": just, "estado_inicial": inicial, "critico": critico,
}
_INTEGRADO = "Integrado con la API real desde la Unidad 2"

FLUJOS: dict[str, dict] = {
    "F01": _F("Consultar catálogo", "#/menu", "visitante", "S01, S03", "bajo", "Solo lectura de datos públicos", _INTEGRADO),
    "F02": _F("Registro y verificación de correo", "#/registro, #/verificar", "visitante", "S07, S38, S39", "medio", "Crea datos personales; el correo es simulado", _INTEGRADO + "; correo simulado (doble de prueba)"),
    "F03": _F("Ingreso, sesión y salida", "#/ingresar", "todos", "S33, S34, S35, S36", "alto", "Un fallo abre o bloquea el acceso a todo", _INTEGRADO),
    "F04": _F("Mis datos y cambio de clave", "#/mi-cuenta", "cliente", "S08, S09, S37", "medio", "Datos personales del cliente", _INTEGRADO),
    "F05": _F("Armar bowl y carrito", "#/armar, #/promo, #/carrito", "cliente", "S01, S03", "medio", "Un precio mal calculado afecta el cobro", _INTEGRADO + ". Incidencia previa corregida: el aviso al agregar no enlazaba al carrito"),
    "F06": _F("Confirmar pedido", "#/checkout", "cliente", "S15 (pedidos, inventario, clientes)", "alto", "Cambia datos y reserva stock", _INTEGRADO, True),
    "F07": _F("Pago en la pasarela", "#/pago/:id", "cliente", "S27, S29 (pagos, pedidos, pasarela)", "alto", "Mueve dinero y cambia el estado del pedido", _INTEGRADO + "; pasarela simulada (sandbox)", True),
    "F08": _F("Seguimiento del pedido", "#/orden/:id", "cliente", "S30, S17 (GraphQL: pedidos, pagos, inventario)", "alto", "Datos personales y agregación entre subsistemas", _INTEGRADO, True),
    "F09": _F("Mis pedidos", "#/mis-pedidos", "cliente", "S16", "medio", "Historial propio", _INTEGRADO),
    "F10": _F("Boleta", "#/boleta/:n", "cliente", "S18", "medio", "Documento de venta con datos personales", _INTEGRADO),
    "F11": _F("Anular pedido", "#/orden/:id", "cliente, admin", "S25 (pedidos, pagos, inventario)", "alto", "Devuelve dinero y stock", _INTEGRADO, True),
    "F12": _F("Cocina: aceptar y dejar listo", "#/admin/cocina", "cocina", "S16, S20, S21, S24", "alto", "Cambios de estado con permisos por rol", _INTEGRADO, True),
    "F13": _F("Despacho: chofer y entrega", "#/admin/despacho", "despacho", "S16, S22, S23", "alto", "Cambios de estado con permisos por rol", _INTEGRADO, True),
    "F14": _F("Caja y reportes", "#/admin/caja, #/admin/reportes", "admin, dueño", "S26, S32", "medio", "Cifras de venta y agregación", _INTEGRADO),
    "F15": _F("Productos y stock", "#/admin", "admin, dueño", "S01, S02, S04, S05, S06", "medio", "Cambia precios y stock", _INTEGRADO),
    "F16": _F("Clientes (panel)", "#/admin/clientes", "admin", "S10, S11, S12, S13, S14", "medio", "Datos personales", _INTEGRADO),
    "F17": _F("Usuarios internos", "#/admin/usuarios", "admin", "S40, S41, S42, S43", "medio", "Cuentas con permisos", _INTEGRADO),
    "F18": _F("Pedidos (panel)", "#/admin/pedidos", "admin", "S16, S17, S25", "medio", "Consulta y anulación por el personal", _INTEGRADO),
}

# ---------------------------------------------------------------------------------------------- fichas
_VERIF_BASE = [
    "Captura de pantalla de la acción y de su resultado",
    "Solicitud y respuesta observadas con su X-Request-Id (cabeceras sanitizadas)",
    "Líneas de log de gateway, Auth Service y backend con ese X-Request-Id",
]


def _ficha(id, titulo, flujo, tipo, viewport, requisitos, criterio, pre, pasos, esperado, verif, restaura):
    return Ficha(id, titulo, flujo, tipo, viewport, requisitos, criterio, pre, pasos, esperado, _VERIF_BASE + verif, restaura)


_PRE = ["Estado inicial limpio (down -v, up -d) con los datos de ejemplo", "Todos los servicios sanos", "Versión y commit registrados en la ejecución"]
_BOWL = "bowl regular de quinoa, salmón, salsa de goma, mango y edamame"

FICHAS: dict[str, Ficha] = {f.id: f for f in [
    _ficha("P01", "Compra completa en escritorio", "J1 Compra completa", "exito", "escritorio", ["R02", "R04", "R07", "R08", "R16"],
           "CA01: Tras armar un " + _BOWL + ", confirmar y pagar en la pasarela, la pantalla muestra el pedido en 'Esperando cocina' con el pago 'Aprobado' y el total que calculó el servidor; MongoDB tiene el pedido en PAGADO con venta y boleta, un único pago APROBADO, la reserva ACTIVA y el stock de base_quinoa 1 unidad menor.",
           _PRE + ["Cuenta cliente@correo.cl"],
           ["Ingresar como cliente", "Armar el bowl y agregarlo al carrito", "Confirmar pedido (retiro en local)", "Pagar y completar el pago en la pasarela", "Leer el estado en #/orden/<id>"],
           "Pantalla: 'Esperando cocina' y 'Aprobado'. API: pedido PAGADO. Datos: pedido PAGADO con venta y boleta, 1 pago APROBADO, reserva ACTIVA, stock de base_quinoa -1.",
           ["Consulta a pf_pedidos.pedidos, pf_pagos.pagos, pf_inventario.reservas y pf_inventario.items (stock antes y después)"],
           "Reinicio completo del entorno antes de la siguiente corrida"),
    _ficha("P02", "Compra completa en móvil", "J1 Compra completa", "exito", "movil", ["R02", "R04", "R07", "R08", "R19"],
           "CA02: En un viewport móvil emulado de 390x812, el mismo recorrido de P01 termina con los mismos resultados en pantalla, API y MongoDB, y ninguna pantalla del recorrido tiene desborde horizontal.",
           _PRE + ["Cuenta cliente@correo.cl", "Emulación de teléfono (no es un dispositivo físico)"],
           ["Repetir los pasos de P01 con el viewport 390x812 táctil", "En cada pantalla comprobar que scrollWidth <= innerWidth + 1"],
           "Mismos resultados que P01 y sin desborde horizontal en ninguna pantalla.",
           ["Consulta a MongoDB como en P01", "Medición de desborde por pantalla"],
           "Reinicio completo del entorno antes de la siguiente corrida"),
    _ficha("P03", "Precio, monto y notificación alterados", "J1 Compra completa", "rechazo", "n/a", ["R08", "R15", "R16"],
           "CA03: Un precio o total enviado por el navegador se ignora (el servidor calcula el total); un pago iniciado con monto 1 cobra el monto del pedido; una notificación de pago sin firma o con firma falsa se rechaza con 401; el pedido sigue en PENDIENTE_PAGO.",
           _PRE + ["Cuenta cliente@correo.cl"],
           ["Crear un pedido con precioUnitario y total falsos en el cuerpo", "Iniciar el pago con monto 1", "Enviar a /pagos/notificacion un aviso sin firma y otro con firma falsa", "Leer el pedido"],
           "Total del servidor; monto del pedido; dos respuestas 401; pedido PENDIENTE_PAGO.",
           ["Consulta a pf_pedidos.pedidos y pf_pagos.pagos"],
           "Reinicio completo del entorno"),
    _ficha("P04", "Pedido sin stock suficiente", "J1 Compra completa", "rechazo", "escritorio", ["R15", "R16"],
           "CA04: Con el stock de un producto en 1, pedir 2 unidades responde 409 SIN_STOCK, la interfaz muestra un mensaje comprensible, no se crea reserva para ese pedido y el stock sigue en 1.",
           _PRE + ["Cuenta admin para fijar el stock", "Se guarda el stock original para restaurarlo"],
           ["Fijar stock 1 en un producto (admin)", "Intentar confirmar un pedido de 2 unidades como cliente", "Leer el stock y las reservas"],
           "409 SIN_STOCK; mensaje visible; sin reserva nueva; stock 1.",
           ["Consulta a pf_inventario.items y pf_inventario.reservas"],
           "Restaurar el stock original del producto"),
    _ficha("P05", "Doble envío y notificación repetida", "J1 Compra completa", "limite", "n/a", ["R08", "R16"],
           "CA05: Dos creaciones de pedido con la misma clave de idempotencia devuelven el mismo pedido; dos inicios de pago con la misma clave devuelven el mismo pago; una notificación firmada repetida responde repetido=true; MongoDB tiene un solo pedido con esa idempotencia, un solo pago APROBADO y una sola venta.",
           _PRE + ["Cuenta cliente@correo.cl", "Acceso al secreto de firma solo dentro del contenedor de pagos"],
           ["POST /pedidos dos veces con la misma Idempotency-Key", "POST /pagos dos veces con la misma clave", "Enviar dos veces la notificación firmada", "Contar documentos"],
           "Un pedido, un pago APROBADO, una venta; la segunda notificación responde repetido=true.",
           ["Consulta a pf_pedidos.pedidos y pf_pagos.pagos"],
           "Reinicio completo del entorno"),
    _ficha("P06", "Anular un pedido pagado", "J1 Compra completa", "recuperacion", "n/a", ["R11", "R16"],
           "CA06: Anular un pedido pagado con motivo lo deja ANULADO, marca la venta como anulada, devuelve el pago y libera la reserva; el stock vuelve al valor anterior a la compra.",
           _PRE + ["Un pedido pagado y aún no aceptado por cocina"],
           ["Anular el pedido con un motivo de 5 a 200 caracteres", "Leer pedido, pago, reserva y stock"],
           "Pedido ANULADO; venta anulada; pago DEVUELTO; reserva LIBERADA; stock restablecido.",
           ["Consulta a pedidos, pagos, reservas e items"],
           "Reinicio completo del entorno"),
    _ficha("P07", "Consultar un pedido propio", "J2 Consultar un pedido", "exito", "escritorio", ["R14", "R15", "R18"],
           "CA07: La dueña de un pedido ve en #/orden/<id> el identificador, el estado, los pagos y los productos; la API y GraphQL (que combina pedidos, pagos e inventario) devuelven los mismos datos que MongoDB; en una sesión nueva el pedido sigue ahí.",
           _PRE + ["Un pedido pagado de cliente@correo.cl"],
           ["Abrir el pedido desde la interfaz", "GET /pedidos/<id> y resumenPedido por GraphQL", "Abrir una sesión nueva y volver a consultar"],
           "Interfaz, REST, GraphQL y MongoDB coinciden; persiste tras abrir otra sesión.",
           ["Consulta a pf_pedidos.pedidos"],
           "Ninguna (solo lectura)"),
    _ficha("P08", "Consultar el pedido de otra persona", "J2 Consultar un pedido", "rechazo", "n/a", ["R15"],
           "CA08: Otra clienta que pide el pedido ajeno recibe 404 sin datos por REST y resumenPedido null por GraphQL; el documento del pedido en MongoDB no cambia; el log del backend deja constancia de la verificación de identidad y de la respuesta 404 para ese pedido. (Versión 2 del criterio: la versión 1 decía «constancia del permiso», que el log no distingue de una operación permitida.)",
           _PRE + ["Dos cuentas de cliente", "Un pedido de la primera"],
           ["Segunda cuenta: GET /pedidos/<id>", "Segunda cuenta: resumenPedido(id)", "Comparar el documento antes y después"],
           "404; resumenPedido null; documento idéntico.",
           ["Huella del documento en pf_pedidos.pedidos antes y después"],
           "Ninguna"),
    _ficha("P09", "Consultar sin sesión", "J2 Consultar un pedido", "rechazo", "escritorio", ["R15"],
           "CA09: Sin sesión, la operación responde 401 SIN_SESION, la interfaz lleva a la pantalla de ingreso y el log del gateway muestra la petición denegada sin reenviarla.",
           _PRE,
           ["Abrir #/mis-pedidos sin sesión", "GET /pedidos sin cookie"],
           "401 SIN_SESION; redirección a ingreso; denegación en el log del gateway.",
           ["Línea DENEGADO o 'sin cookie' en el gateway"],
           "Ninguna"),
    _ficha("P10", "Sesión expirada", "J2 Consultar un pedido", "rechazo", "escritorio", ["R15"],
           "CA10: Tras reiniciar el Auth Service (las sesiones están en memoria), la siguiente acción del cliente responde SESION_EXPIRADA y la interfaz vuelve a ingreso con un mensaje; no se muestran datos.",
           _PRE + ["Cliente con sesión iniciada"],
           ["Iniciar sesión", "Reiniciar el servicio auth y esperar a que esté sano", "Abrir #/mis-pedidos"],
           "401 SESION_EXPIRADA; vuelve a ingreso con mensaje; sin datos.",
           ["Línea de introspección 'sesión inactiva' en el Auth Service"],
           "Volver a iniciar sesión en las pruebas siguientes"),
    _ficha("P11", "Consulta GraphQL que excede el límite", "J2 Consultar un pedido", "limite", "n/a", ["R18"],
           "CA11: Una consulta cuyo costo supera 1.000 es rechazada con un mensaje de costo, y pedir más de 50 elementos por página se rechaza como entrada inválida; ninguna de las dos devuelve datos.",
           _PRE + ["Cuenta cliente@correo.cl"],
           ["Enviar una consulta anidada de costo mayor a 1.000", "Pedir misPedidos(primeros: 51)"],
           "Rechazo por costo; BAD_USER_INPUT por paginación; data sin contenido.",
           ["Respuesta GraphQL completa sanitizada"],
           "Ninguna"),
    _ficha("P12", "Pagos caído durante la consulta", "J2 Consultar un pedido", "recuperacion", "escritorio", ["R17", "R18"],
           "CA12: Con el servicio pagos detenido, resumenPedido devuelve el pedido con pagos null y un error parcial, y la pantalla del pedido muestra 'No pudimos consultar los pagos en este momento.' sin inventar pagos; al reiniciar pagos, la consulta vuelve a mostrar los pagos.",
           _PRE + ["Un pedido pagado de cliente@correo.cl"],
           ["Detener pagos", "Abrir el pedido", "Reiniciar pagos y esperar a que esté sano", "Volver a abrir el pedido"],
           "pagos null con error parcial y aviso en pantalla; luego los pagos reales.",
           ["Consulta a pf_pagos.pagos (los pagos existen)", "Log del gateway con el fallo del destino"],
           "Reiniciar el servicio pagos (siempre, también si la prueba falla)"),
    _ficha("P13", "Consultar un pedido en móvil", "J2 Consultar un pedido", "exito", "movil", ["R14", "R19"],
           "CA13: En el viewport móvil emulado, la dueña ve el mismo pedido con los mismos datos que en P07 y sin desborde horizontal.",
           _PRE + ["Un pedido pagado de cliente@correo.cl", "Emulación de teléfono"],
           ["Abrir #/orden/<id> en 390x812", "Medir el desborde horizontal"],
           "Mismos datos que P07; sin desborde.",
           ["Consulta a MongoDB", "Medición de desborde"],
           "Ninguna"),
    _ficha("P14", "Cocina y despacho con los roles correctos", "J3 Cocina y despacho", "exito", "escritorio", ["R06", "R09", "R10"],
           "CA14: Cocina acepta y marca listo un pedido de despacho y el encargado de despacho asigna chofer y registra la entrega desde la interfaz; MongoDB muestra el pedido ENTREGADO con los pasos en orden, el chofer asignado y los actores con nombre y rol ('… (Cocina)' y '… (Encargado de despacho)').",
           _PRE + ["Un pedido pagado con despacho a domicilio", "Cuentas cocina y despacho"],
           ["Cocina: aceptar y marcar listo", "Despacho: asignar chofer y entregar", "Leer el historial del pedido"],
           "Estado final ENTREGADO; historial con los cuatro pasos y sus actores.",
           ["Consulta a pf_pedidos.pedidos (estado e historial)"],
           "Reinicio completo del entorno"),
    _ficha("P15", "Roles sin permiso", "J3 Cocina y despacho", "rechazo", "n/a", ["R06", "R15"],
           "CA15: Despacho no puede aceptar (403) y cocina no puede despachar (403); un cliente que pide GET /pedidos?cola=cocina no obtiene la cola de cocina: el servicio filtra por dueña y solo recibe sus propios pedidos, sin el de otra clienta; el estado del pedido en MongoDB no cambia. (Versión 2 del criterio: la versión 1 esperaba 403 también para el cliente, lo que contradecía el diseño de la Unidad 2; ver el registro de cambios de criterio en incidencias.md.)",
           _PRE + ["Un pedido pagado y uno de otra clienta", "Cuentas cocina, despacho, cliente y otra clienta"],
           ["Despacho: aceptar el pedido", "Cocina: despachar el pedido", "Cliente: GET /pedidos?cola=cocina", "Leer el pedido"],
           "Dos respuestas 403; el cliente recibe solo sus pedidos (ninguno ajeno); estado sin cambios.",
           ["Línea DENEGADO del gateway por cada rechazo", "Consulta a pf_pedidos.pedidos (pedidos de la clienta y estado del pedido)"],
           "Ninguna"),
    _ficha("P16", "Vault inaccesible y recuperación", "J3 Cocina y despacho", "recuperacion", "escritorio", ["R17"],
           "CA16: Con Vault desconectado de la red privada, tras 31 segundos el catálogo responde 503 SECRETOS_NO_DISPONIBLES y la interfaz muestra un mensaje comprensible; al reconectar Vault, el catálogo vuelve a responder 200.",
           _PRE,
           ["Desconectar Vault de la red privada", "Esperar 31 segundos y consultar el catálogo", "Reconectar Vault y consultar de nuevo"],
           "503 con mensaje controlado; luego 200.",
           ["Líneas del gateway con el error de Vault"],
           "Reconectar Vault con su alias (siempre, también si la prueba falla)"),
    _ficha("P17", "Despacho gratis solo dentro de 3 km", "J1 Compra completa", "limite", "escritorio", ["R07"],
           "CA17: El servidor decide el despacho por la distancia de la dirección al local (3 km), no por la comuna: «Av. Apoquindo 4500» (Las Condes) queda a más de 3 km y su pedido con despacho se rechaza con 400 FUERA_DE_RADIO indicando los kilómetros; «Av. Vitacura 1000» (Vitacura) queda a menos de 3 km y se acepta con 201; una dirección que no se puede ubicar se rechaza con 400 DIRECCION_NO_UBICABLE; el formulario de registro de la interfaz avisa la distancia y no solo la comuna; y en MongoDB no queda ningún pedido de los casos rechazados.",
           _PRE + ["Cuenta de administrador (para dar de alta clientes de prueba con direcciones elegidas)"],
           ["Dar de alta tres clientes: Las Condes (Av. Apoquindo 4500), Vitacura (Av. Vitacura 1000) y Providencia (Calle Inventada 99)", "Verificar sus cuentas e ingresar con cada una", "Intentar crear un pedido con despacho a domicilio con cada una", "Abrir el formulario de registro y escribir las dos primeras direcciones", "Contar los pedidos de cada cliente en MongoDB"],
           "Las Condes: 400 FUERA_DE_RADIO con kilómetros; Vitacura: 201; dirección inventada: 400 DIRECCION_NO_UBICABLE; el aviso del formulario menciona los km; sin pedidos creados en los casos rechazados.",
           ["Consulta a pf_pedidos.pedidos (pedidos de cada cliente)", "Aviso del formulario de registro (captura)"],
           "Reinicio completo del entorno (los clientes de prueba son datos de la corrida)"),
    _ficha("P18", "Mínimo privilegio en montajes y broker", "J4 Aislamiento de secretos y mensajería", "rechazo", "n/a", ["R20"],
           "CA18: Dentro de cada contenedor solo se ven los archivos de su propio componente en /run/tls y /run/vault (ningún certificado, clave o token ajeno); desde el gateway no se puede leer la clave privada ni el token de pagos; ActiveMQ rechaza una conexión sin credenciales; pedidos, con sus credenciales de Vault, sí puede publicar (control positivo); el notificador no puede publicar en /queue/cocina; y tras una compra pagada el notificador consume el aviso a cocina (el flujo sigue funcionando).",
           _PRE + ["Acceso a docker compose para ejecutar comandos dentro de los contenedores"],
           ["Listar /run/tls y /run/vault en cada contenedor (solo nombres de archivo)", "Comprobar si el gateway puede leer la clave y el token de pagos (solo el código de resultado)", "Conectarse a ActiveMQ desde pagos sin credenciales", "Publicar desde pedidos con sus credenciales de Vault", "Intentar publicar desde el notificador", "Hacer una compra pagada y leer el log del notificador"],
           "0 archivos ajenos visibles; lectura cruzada denegada; conexión anónima rechazada; pedidos publica; el notificador no publica; el notificador consume el aviso del pedido nuevo.",
           ["Nombres de archivo por contenedor (nunca su contenido)", "Líneas del log de ActiveMQ y del notificador"],
           "Ninguna (la prueba solo lee; el mensaje de prueba queda en una cola propia sin consumidor)"),
]}


# ---------------------------------------------------------------------------------------------- Markdown
def ficha_md(f: Ficha) -> str:
    lista = lambda xs, num=False: "\n".join(f"{i}. {x}" if num else f"- {x}" for i, x in enumerate(xs, 1))  # noqa: E731
    return f"""# {f.id}: {f.titulo}

## Identificación
- **Prueba:** {f.id} ({f.tipo}, viewport {f.viewport})
- **Flujo:** {f.flujo}
- **Requisitos:** {', '.join(f.requisitos)}
- **Criterio de aceptación:** {f.criterio}

## Precondiciones
{lista(f.precondiciones)}

## Procedimiento
{lista(f.procedimiento, True)}

## Resultado esperado
{f.esperado}

## Verificación
{lista(f.verificacion)}

## Restauración
{f.restauracion}
"""
