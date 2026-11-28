# Contratos entre el frontend y el API Gateway

Análisis estático generado con `python -m pruebas.u3.contratos --escribir`: lee las llamadas `api.get/post/put/patch/eliminar/graphql`
del JavaScript de `frontend/js` y las compara con la tabla de rutas `gateway/src/rutas.js` (más las rutas `/auth/*` que atiende el propio gateway).

- Llamadas distintas en el frontend: **38**
- Rutas publicadas por el gateway: **41**
- Llamadas del frontend con ruta y verbo en el gateway: **38**
- Llamadas del frontend que el gateway **no** publica: **0**
- Rutas del gateway que el frontend no usa: **3**

## Llamadas del frontend que el gateway no publica

_ninguna_

## Rutas del gateway sin uso en el frontend

| Método y ruta |
|---|
| `GET /pagos` |
| `GET /pedidos/configuracion` |
| `POST /pagos/notificacion` |

Las rutas sin uso no rompen la integración: el webhook de pagos lo llama la pasarela, no la interfaz; `GET /pagos` queda disponible para clientes de la API (la pantalla del pedido obtiene los pagos por GraphQL); y las que figuren como sin uso en el frontend, como `GET /pedidos/configuracion`, son candidatas a retirarse porque una ruta publicada y sin uso agranda la superficie expuesta.
El reporte descargable en CSV se arma en el navegador con los datos de `GET /reportes/ventas`; este análisis cubre esa ruta, no la generación del archivo.

## Rutas que usa el frontend

- `DELETE /catalogo/items/:id`
- `GET /auth/config`
- `GET /auth/sesion`
- `GET /catalogo/configuracion`
- `GET /catalogo/items`
- `GET /catalogo/items/:id`
- `GET /clientes`
- `GET /clientes/:id`
- `GET /clientes/yo`
- `GET /pedidos`
- `GET /pedidos/:id`
- `GET /pedidos/boleta/:id`
- `GET /reportes/ventas`
- `GET /usuarios`
- `PATCH /clientes/:id/estado`
- `PATCH /usuarios/:id/estado`
- `POST /auth/login`
- `POST /auth/logout`
- `POST /auth/reenviar`
- `POST /auth/verificar`
- `POST /catalogo/items`
- `POST /clientes`
- `POST /clientes/registro`
- `POST /graphql`
- `POST /pagos`
- `POST /pedidos`
- `POST /pedidos/:id/aceptar`
- `POST /pedidos/:id/anular`
- `POST /pedidos/:id/despachar`
- `POST /pedidos/:id/entregar`
- `POST /pedidos/:id/impresa`
- `POST /pedidos/:id/terminar`
- `POST /usuarios`
- `PUT /auth/clave`
- `PUT /catalogo/items/:id`
- `PUT /clientes/:id`
- `PUT /clientes/yo`
- `PUT /usuarios/:id`
