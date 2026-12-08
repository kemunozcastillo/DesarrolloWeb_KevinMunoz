# Verificación de mejoras: antes

Commit `811c48d`, 2026-12-07T21:16:28-03:00.

| ID | Qué se verifica | Esperado | Observado | Resultado |
|---|---|---|---|---|
| C5.1 | Archivos de TLS de OTROS componentes visibles dentro de cada contenedor (suma de los 9 servicios) | 0 | 209 | NO cumple |
| C5.2 | Tokens de Vault de OTROS servicios visibles dentro de cada contenedor (suma) | 0 | 73 | NO cumple |
| C5.3 | Desde el gateway, ¿se puede leer la clave privada y el token de Vault del servicio de pagos? | DENEGADO | LEIBLE | NO cumple |
| C5.4 | Un servicio ajeno (pagos) intenta conectarse a ActiveMQ SIN credenciales y publicar | RECHAZADO en la conexion | ACEPTADO | NO cumple |
| C5.5 | El notificador (solo consumidor) intenta PUBLICAR en /queue/cocina | RECHAZADO al publicar | ACEPTADO | NO cumple |
| C8.1 | Providencia, cerca del local: «Av. Providencia 2133», Providencia | despacho SÍ | tieneDespacho=True, distancia=sin medir (solo comuna); pedido con despacho: 201 creado | cumple |
| C8.2 | Vitacura, comuna que la aproximación por comuna excluía, a menos de 3 km: «Av. Vitacura 1000», Vitacura | despacho SÍ | tieneDespacho=False, distancia=sin medir (solo comuna); pedido con despacho: 400 FUERA_DE_RADIO | NO cumple |
| C8.3 | Las Condes, comuna aceptada pero a más de 3 km: «Av. Apoquindo 4500», Las Condes | despacho NO | tieneDespacho=True, distancia=sin medir (solo comuna); pedido con despacho: 201 creado | NO cumple |
| C8.4 | Santiago, comuna aceptada pero a más de 3 km: «San Diego 1020», Santiago | despacho NO | tieneDespacho=True, distancia=sin medir (solo comuna); pedido con despacho: 201 creado | NO cumple |
| C8.5 | Ñuñoa, comuna aceptada pero a más de 3 km: «Irarrázaval 3450», Ñuñoa | despacho NO | tieneDespacho=True, distancia=sin medir (solo comuna); pedido con despacho: 201 creado | NO cumple |
| C8.6 | Dirección que no existe, en una comuna aceptada: «Calle Inventada 99», Providencia | despacho NO | tieneDespacho=True, distancia=sin medir (solo comuna); pedido con despacho: 201 creado | NO cumple |
