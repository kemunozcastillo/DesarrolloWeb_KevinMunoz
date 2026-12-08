# Verificación de mejoras: despues

Commit `1fd92fc`, 2026-12-07T21:25:44-03:00.

| ID | Qué se verifica | Esperado | Observado | Resultado |
|---|---|---|---|---|
| C5.1 | Archivos de TLS de OTROS componentes visibles dentro de cada contenedor (suma de los 9 servicios) | 0 | 0 | cumple |
| C5.2 | Tokens de Vault de OTROS servicios visibles dentro de cada contenedor (suma) | 0 | 0 | cumple |
| C5.3 | Desde el gateway, ¿se puede leer la clave privada y el token de Vault del servicio de pagos? | DENEGADO | DENEGADO | cumple |
| C5.4 | Un servicio ajeno (pagos) intenta conectarse a ActiveMQ SIN credenciales y publicar | RECHAZADO en la conexion | RECHAZADO en la conexion | cumple |
| C5.4b | Control positivo: pedidos (con SUS credenciales de Vault) sí puede publicar; así el rechazo anterior no es «el broker está caído» | ACEPTADO | ACEPTADO | cumple |
| C5.5 | El notificador (solo consumidor) intenta PUBLICAR en /queue/cocina | RECHAZADO al publicar | RECHAZADO al publicar | cumple |
| C8.1 | Providencia, cerca del local: «Av. Providencia 2133», Providencia | despacho SÍ | tieneDespacho=True, distancia=0.7 km; pedido con despacho: 201 creado | cumple |
| C8.2 | Vitacura, comuna que la aproximación por comuna excluía, a menos de 3 km: «Av. Vitacura 1000», Vitacura | despacho SÍ | tieneDespacho=True, distancia=2.5 km; pedido con despacho: 201 creado | cumple |
| C8.3 | Las Condes, comuna aceptada pero a más de 3 km: «Av. Apoquindo 4500», Las Condes | despacho NO | tieneDespacho=False, distancia=5.3 km; pedido con despacho: 400 FUERA_DE_RADIO | cumple |
| C8.4 | Santiago, comuna aceptada pero a más de 3 km: «San Diego 1020», Santiago | despacho NO | tieneDespacho=False, distancia=3.7 km; pedido con despacho: 400 FUERA_DE_RADIO | cumple |
| C8.5 | Ñuñoa, comuna aceptada pero a más de 3 km: «Irarrázaval 3450», Ñuñoa | despacho NO | tieneDespacho=False, distancia=3.2 km; pedido con despacho: 400 FUERA_DE_RADIO | cumple |
| C8.6 | Dirección que no existe, en una comuna aceptada: «Calle Inventada 99», Providencia | despacho NO | tieneDespacho=False, distancia=sin medir (solo comuna); pedido con despacho: 400 DIRECCION_NO_UBICABLE | cumple |
