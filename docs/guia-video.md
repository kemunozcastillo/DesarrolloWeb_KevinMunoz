# Guía para el video de demostración

Módulo que se demuestra: **Pedidos**. Una clienta arma un bowl y confirma su pedido, y se sigue esa misma petición por los cinco contenedores: navegador, API Gateway, Auth Service, backend (pedidos, con inventario y clientes) y persistencia (MongoDB).

Todo sale de una idea: cada petición lleva un identificador, el **`X-Request-Id`**, que el gateway crea y reenvía a todos. Los logs de cada contenedor lo llevan entre corchetes, así que con un solo identificador se ve el recorrido completo.

## 0. Antes de grabar

1. Levantar el sistema y esperar a que todo esté `healthy` (salvo `vault-init` y `semilla`, que terminan):

   ```bash
   docker compose up -d
   docker compose ps
   ```

2. Abrir **https://localhost:8080** y aceptar la advertencia del certificado (es de prueba). Hacer lo mismo con https://localhost:9000.
3. **Forzar que el gateway consulte a Vault** durante la grabación. Lo que lee de Vault queda 30 segundos en caché, y la línea `VAULT` solo aparece cuando de verdad le pregunta. Justo antes de grabar:

   ```bash
   docker compose restart gateway
   ```

4. Preparar cuatro ventanas de terminal (o pestañas), todas en la carpeta del proyecto. Una por contenedor, para mostrarlas una a una:

   | Terminal | Comando |
   |---|---|
   | Gateway | `docker compose logs -f --since 1m gateway` |
   | Auth Service | `docker compose logs -f --since 1m auth` |
   | Backend | `docker compose logs -f --since 1m pedidos inventario clientes` |
   | Comandos | (para el resumen final y la consulta a MongoDB) |

5. Iniciar sesión en la tienda como clienta: `cliente@correo.cl` / `Cliente2026`.

## 1. Contenedor Frontend: el navegador llama al API Gateway

Aclaración para el video: el frontend es HTML, CSS y JavaScript estático y **lo sirve el propio contenedor del gateway** (mismo origen). Por eso las llamadas van a `https://localhost:8080/api/v1/...` y no hay CORS. El navegador nunca habla con un servicio interno.

1. En el navegador, abrir las herramientas de desarrollo: **F12 → pestaña Red (Network)** y filtrar por **Fetch/XHR**.
2. Armar un bowl, agregarlo al carrito y pulsar **Confirmar pedido**.
3. En la lista aparece la llamada `pedidos` (método **POST**). Hacer clic y mostrar:
   - **Encabezados → URL de la solicitud:** `https://localhost:8080/api/v1/pedidos`, es decir, el gateway.
   - **Estado:** `201 Created`.
   - **Encabezados de respuesta → `x-request-id`:** **copiar ese valor** (se usa en todo lo que sigue) y `strict-transport-security`.
   - **Encabezados de solicitud → `cookie: pf_sesion=...`:** es el token de sesión (HttpOnly: el JavaScript de la página no puede leerlo).
   - **Vista previa (Preview):** el pedido creado, con el total calculado por el servidor.

Qué decir: "El navegador solo conoce el gateway. Le manda la cookie de sesión y lo que eligió la persona; el precio lo calcula el servidor."

## 2. Contenedor API Gateway

Ir a la terminal **Gateway** (o ejecutar `docker compose logs gateway | Select-String "<x-request-id>"`). Se ve, en orden, con el mismo identificador:

```
[id] AUTH     cookie de sesión recibida: se pide validación al Auth Service (introspección)
[id] AUTH     Auth Service respondió: sesión activa, rol cliente, cuenta 072b2a99
[id] VAULT    Secret Manager consultado: lectura de «poke-fresh/internos/pedidos» (HTTP 200, 7 ms); queda en caché 30 s
[id] SECRETO  credencial interna de «pedidos» obtenida del Secret Manager y agregada a la llamada (su valor no se registra)
[id] RUTA     POST /api/v1/pedidos -> pedidos POST /pedidos con la identidad verificada (cliente)
[id] DESTINO  pedidos respondió 201 en 121 ms
POST /api/v1/pedidos cliente:072b2a99 201 141 ms [id]
```

Qué mostrar: primero **pidió validación al Auth Service** (`AUTH`), luego **leyó el secreto en Vault** (`VAULT`, `SECRETO`) y por último **enrutó** la llamada al backend correspondiente (`RUTA`, `DESTINO`). Si la línea `VAULT` no aparece es porque el secreto estaba en caché (ver el paso 3 de la preparación).

## 3. Contenedor Auth Service

Terminal **Auth Service**. Las mismas llamadas, vistas desde el otro lado:

```
[id] CLIENTE    servicio «gateway» autenticado: su secreto coincide con el de Vault y puede usar /introspect
[id] INTROSPECT el gateway pide validar una sesión antes de enrutar la llamada
[id] INTROSPECT resultado: sesión activa, rol cliente, cuenta 072b2a99
POST /introspect 200 3 ms rid=[id]
```

Qué mostrar: el Auth Service recibió la consulta **antes** de que la llamada llegara al backend, comprobó que quien llama es el gateway (con su secreto de Vault) y respondió quién es la persona y su rol. El mismo identificador `[id]` une esta línea con la del gateway.

## 4. Contenedor Backend (pedidos)

Terminal **Backend**. Cada servicio verifica la credencial interna contra su secreto en Vault **antes** de atender:

```
pedidos    [id] SECRETO  credencial interna verificada contra el secreto de Vault («poke-fresh/internos/pedidos»): llamada autorizada, se atiende
pedidos    [id] PERMISO  identidad recibida del gateway: rol cliente; operación permitida
inventario [id] SECRETO  credencial interna verificada ... («poke-fresh/internos/inventario»): llamada autorizada, se atiende
clientes   [id] SECRETO  credencial interna verificada ... («poke-fresh/internos/clientes»): llamada autorizada, se atiende
```

El pedido llama a inventario (cotizar y reservar) y a clientes (la ficha), y **cada uno de esos servicios vuelve a verificar su propia credencial**.

### Mostrar también cuando se impide la llamada

**a) Un rol sin permiso** (la cocina intenta crear un pedido). Iniciar sesión como `cocina@pokefresh.cl` / `Cocina2026` e intentar la misma operación desde el navegador, o ejecutar:

```bash
python pruebas/demo/seguir_peticion.py <id-de-la-peticion-denegada>
```

El gateway la corta antes de llegar al backend:

```
[id] DENEGADO POST /api/v1/pedidos: el rol cocina no está entre los permitidos (cliente) -> 403, no se reenvía
```

**b) Acceso directo al backend, saltándose el gateway** (alguien dentro de la red privada, sin la credencial). Ejecutar:

```bash
docker compose exec -T clientes python -c "import httpx; r = httpx.get('https://pedidos:8003/pedidos', headers={'X-Request-Id': 'demo-directo', 'X-Usuario-Rol': 'admin'}); print(r.status_code, r.json()['codigo'])"
docker compose logs pedidos | Select-String demo-directo
```

Resultado: `403 ACCESO_DIRECTO` y, en el log del backend:

```
WARNING pedidos [demo-directo] SECRETO  llamada IMPEDIDA: no trae credencial interna (acceso directo saltándose el gateway) -> 403 ACCESO_DIRECTO
```

Aunque la petición diga `X-Usuario-Rol: admin`, el backend no le cree: no trae la credencial que solo conocen el gateway y los servicios autorizados.

## 5. Contenedor Persistencia (MongoDB)

Los servicios dejan en su log qué consultan o modifican en su propia base (operación, base y colección, nunca los datos):

```
pedidos    MONGO  CONSULTÓ pf_pedidos.pedidos
pedidos    MONGO  MODIFICÓ pf_pedidos.contadores      (el correlativo del número de pedido)
pedidos    MONGO  INSERTÓ en pf_pedidos.pedidos        (el pedido nuevo)
inventario MONGO  MODIFICÓ pf_inventario.items         (descuenta el stock)
inventario MONGO  INSERTÓ en pf_inventario.reservas    (la reserva del pedido)
clientes   MONGO  CONSULTÓ pf_clientes.clientes        (la ficha de la clienta)
```

Para verlas: `docker compose logs pedidos inventario clientes | Select-String MONGO`. (Las líneas `MONGO` no llevan el identificador; el resumen del paso siguiente las ubica por la hora de la petición.)

Para mostrar el dato guardado en la base, desde la terminal de comandos (la clave de Mongo no se escribe: la toma el propio contenedor):

```bash
docker compose exec -T mongo sh -c 'mongosh --quiet --tls --tlsCAFile /run/tls/ca.pem --host localhost -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin pf_pedidos --eval "db.pedidos.find({}, {estado:1,total:1,modoEntrega:1}).sort({creadoEn:-1}).limit(1).forEach(printjson)"'
```

Muestra el pedido recién creado (`PENDIENTE_PAGO`, con su total).

## 6. Resumen final: todo con un solo comando

Con el `x-request-id` copiado del navegador:

```bash
python pruebas/demo/seguir_peticion.py <x-request-id>
```

Imprime, ordenados y con título, los eventos de esa petición en cada contenedor: **2) API Gateway**, **3) Auth Service**, **4) Backend** (con la verificación de secretos) y **5) Persistencia** (las operaciones sobre MongoDB). Sirve como cierre del video.

## Si algo no sale

- **`docker compose` no responde:** abrir Docker Desktop y esperar a que el motor arranque.
- **El navegador muestra un error de certificado o una página que no es la tienda:** aceptar la advertencia para el puerto 8080 y el 9000; si otro programa ocupa el 8080, detenerlo (ver el README).
- **No aparece la línea `VAULT` en el gateway:** el secreto estaba en caché; `docker compose restart gateway` y repetir.
- **El script no encuentra el identificador:** debe ser el de la respuesta (`x-request-id`), no el de la solicitud; si el sistema se reinició hace más de una hora, añadir `--desde 3h`.
- **Rehacer la grabación desde cero:** `docker compose down -v` y `docker compose up -d --build` (las cuentas de prueba y los datos de ejemplo se vuelven a crear).
