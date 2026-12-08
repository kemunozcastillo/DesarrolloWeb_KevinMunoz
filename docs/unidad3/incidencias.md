# Registro de incidencias, cambios de criterio y hallazgos de ensayo

Aquí solo hay lo que realmente ocurrió. Se separan tres cosas que no son lo mismo:

1. **Incidencias del sistema** (INC): comportamientos del producto que no cumplían lo esperado.
2. **Cambios de criterio** (CC): un criterio de aceptación que estaba mal escrito y se corrigió, con su motivo.
3. **Hallazgos de los ensayos** (HE): errores de las propias pruebas o supuestos incorrectos descubiertos al ensayar el arnés. No son defectos del sistema y no se cuentan como incidencias, pero se registran porque explican por qué el protocolo cambió y muestran que el arnés compara de verdad (un arnés que aprueba por construcción no los habría detectado).

Los ensayos (`.ensayo/`, fuera del expediente) se hicieron antes de las corridas oficiales; ningún resultado de ensayo entra en los indicadores.

## 1. Incidencias del sistema

| ID | Detectada | Síntoma | Impacto | Pasos | Esperado | Evidencia de origen | Prioridad |
|---|---|---|---|---|---|---|---|
| INC-01 | 2026-11-08 (Unidad 2) | La captura «Entregado» de la galería de pantallas salía duplicada (mostraba el mismo estado que la anterior) | Evidencia engañosa: la galería no mostraba el estado final real | Generar las capturas con `pruebas/e2e/pantallas.py` y comparar la captura 09 con la 08 | Una captura distinta por estado | Revisión de la galería al preparar el informe de la Unidad 2 | Media |
| INC-02 | 2026-11-23 (reporte del estudiante) | Tras agregar un bowl al carrito, el aviso no ofrecía ir a pagar; había que entrar al carrito a mano | El flujo de compra se cortaba en el primer paso | Armar un bowl y agregarlo al carrito | El aviso de producto agregado enlaza al carrito | Captura de pantalla del estudiante (de la sesión de trabajo; no está en el paquete de evidencias) | Alta |
| INC-03 | 2026-11-28 (observada al reiniciar el equipo) | Tras reiniciar Docker, varios servicios quedaron en `Restarting` porque Vault volvió sellado | Sistema no disponible hasta rearmar Vault | Reiniciar el equipo y ejecutar `docker compose up -d` | Los servicios arrancan sin intervención | Salida de `docker compose up -d` y `ps` de esa sesión (no está en el paquete) | Media |
| INC-04 | 2026-12-08 (retroalimentación C5 de la Evaluación 2) | Cada contenedor montaba los volúmenes `tls` y `tokens` completos y veía las claves privadas y los tokens de Vault de todos los demás; ActiveMQ aceptaba conexiones anónimas y cualquiera podía publicar o consumir en cualquier cola | Un servicio comprometido podía suplantar a otro y alterar los avisos de pedidos | Entrar al gateway y listar `/run/tls` y `/run/vault`; conectarse al broker sin credenciales | Cada componente ve solo lo suyo; el broker exige identidad y permisos por cola | P18 en `RUN00-base` (209 archivos de TLS ajenos y 73 tokens ajenos visibles; lectura cruzada LEIBLE; conexión anónima y publicación del notificador ACEPTADAS) | Alta |
| INC-05 | 2026-12-08 (retroalimentación C8 de la Evaluación 2) | El despacho gratis se decidía por la comuna (lista de cinco comunas), no por la distancia de 3 km del caso | Se concedía despacho a direcciones a más de 5 km (Las Condes) y se negaba a otras a menos de 3 km (Vitacura); una dirección inexistente recibía despacho | Registrar un cliente con «Av. Apoquindo 4500», Las Condes, y pedir despacho | Despacho solo dentro de 3 km, medidos desde la dirección | P17 en `RUN00-base` (Las Condes: pedido con despacho creado; Vitacura: rechazado; dirección inventada: pedido creado) | Media |

### Causa, corrección y validación posterior

| ID | Causa | Corrección | Versión | Nueva ejecución | Estado |
|---|---|---|---|---|---|
| INC-01 | Confirmada por el commit: `pantallas.py` esperaba un texto que siempre está en la barra de estados y no recargaba la ruta, así que la captura 09 salía igual a la 06 («Esperando cocina») | `03594d1` «corrige la captura de Entregado»: ahora recarga la ruta y espera la etiqueta de estado `Entregado` | Unidad 2 (anterior a la línea base `ce243f3`) | Galería regenerada en la Unidad 2 (la captura 09 ya muestra «Entregado») | Cerrada en la Unidad 2; no hay prueba automática propia en la Unidad 3 (riesgo pendiente: los scripts de pantallas no se vuelven a ejecutar aquí) |
| INC-02 | El componente de aviso (toast) no tenía un enlace de acción | `ce243f3` «el aviso de producto agregado trae un enlace Ir al carrito» (es la **línea base** de esta evaluación) | `ce243f3` | Los pasos de P01 y P02 hacen clic en ese enlace para continuar: si faltara, la prueba fallaría (corridas RUN00-base, RUN01 y RUN02, ver `registro-ejecuciones.md`) | Cerrada; validada por P01 y P02 |
| INC-03 | Vault (modo de desarrollo) guarda su estado solo en memoria: al reiniciar el contenedor se pierde lo inicializado y queda sellado | **No corregida** en esta entrega. Está documentada como limitación en el README («Si Vault se reinicia solo, queda sellado… se arregla con `docker compose up -d`»), y el arnés la maneja: restablece Vault tras una prueba que lo desconecta y reinicia el entorno completo al comenzar cada corrida | Sin cambio de código | P16 prueba la caída y la recuperación controladas de Vault (el servicio responde 503 y vuelve a 200); no prueba el reinicio con pérdida de estado | Abierta, con mitigación operativa. Riesgo pendiente: en un reinicio real del equipo se necesita intervención manual |
| INC-04 | Los volúmenes `tls` y `tokens` se montaban completos en todos los contenedores y el broker no tenía autenticación ni permisos | `30d3471` «C5: mínimo privilegio en montajes y broker ActiveMQ autenticado»: una carpeta por componente y por servicio con `subpath`, usuarios del broker en Vault, permisos por cola | `u3-final-2` | P18 aprobada en `RUN01` y `RUN02` (0 archivos y tokens ajenos, lectura cruzada DENEGADO, anónimo y notificador publicando RECHAZADOS, pedidos publica, el notificador consume); regresión: 27 de 27 controles | Cerrada; validada por P18 y la regresión. Riesgo pendiente: los archivos son legibles (644) dentro de la carpeta propia y la clave del almacén de ActiveMQ no pasa por Vault |
| INC-05 | La regla se aproximaba por una lista de comunas, porque no había forma de medir la distancia | `1fd92fc` «C8: el despacho se decide por la distancia real al local»: geocodificador de demostración, haversine y regla de 3 km, `DIRECCION_NO_UBICABLE` y aviso en el registro | `u3-final-2` | P17 aprobada en `RUN01` y `RUN02`; regresión 27 de 27 | Cerrada con una limitación declarada: el geocodificador es un doble de prueba (R07 queda «parcialmente demostrada») |

## 2. Cambios de criterio

| ID | Criterio | Qué decía la versión 1 | Por qué estaba mal | Versión 2 | Cuándo | Pruebas afectadas |
|---|---|---|---|---|---|---|
| CC-01 | CA15 (P15) | Un cliente que pide `GET /pedidos?cola=cocina` recibe 403 | El servicio de pedidos filtra por dueña: el cliente recibe 200 con **solo sus propios pedidos**. Es el diseño de la Unidad 2 (R15: propiedad del recurso); el 403 era un supuesto errado del criterio, no un defecto. La protección que importa (no ver pedidos ajenos ni la cola) se cumple | 403 para despacho y cocina; el cliente recibe solo sus pedidos y ninguno ajeno | En los ensayos, antes de toda corrida oficial | P15; se repitió en un ensayo y en las tres corridas oficiales |
| CC-02 | CA14 (P14) | Los actores del historial son «Cocina» y «Encargado de despacho» | El historial guarda «Nombre (Rol)», por ejemplo «Francisca Lagos (Cocina)». Aclaración de redacción | Actores con nombre y rol, y chofer asignado (esto último lo hace algo más estricto) | En los ensayos, antes de toda corrida oficial | P14 |
| CC-03 | CA08 (P08) | El log del backend «deja constancia del permiso» | La línea `PERMISO` también aparece en operaciones permitidas (RUN02, E078 la muestra junto a un 404): no distingue la denegación por propiedad del pedido. Lo observado se ajustaba a la letra del criterio pero no a su intención | El log del backend muestra la verificación de identidad **y** la respuesta 404 de ese pedido | Tras la revisión final, antes de repetir las corridas oficiales | P08 (estricta: la versión nueva exige más que la anterior) |

El criterio nunca se cambió para convertir un fallo del sistema en aprobación: en CC-01 y CC-02 el sistema se comportaba según su diseño y lo que estaba mal era lo escrito en el criterio, y CC-03 hizo el criterio más exigente, no menos.

## 3. Hallazgos de los ensayos (errores de las pruebas, no del sistema)

| ID | Prueba | Qué falló en el ensayo | Causa | Qué se corrigió |
|---|---|---|---|---|
| HE-01 | P01 y P02 | «El stock de los cinco productos bajó 1» fallaba | La salsa (`sal_goma`) no lleva control de stock (`stock` nulo), así que no puede bajar | La prueba compara los productos con stock controlado (4 de 5) y lo exige explícitamente |
| HE-02 | P04 | La interfaz no mostraba «Se acabó…» | Ese texto es de otra regla del servicio (producto agotado mientras se confirma); para 2 unidades con stock 1 el mensaje real es «Quedan 1 porciones de … y tu pedido necesita 2» | La prueba espera el mensaje real y además comprueba el código `SIN_STOCK` por API |
| HE-03 | P11 | El código de la consulta costosa no era `CONSULTA_MUY_COSTOSA` | El gateway rechaza en la validación y Apollo informa `GRAPHQL_VALIDATION_FAILED`; lo que importa es el mensaje de costo y que se rechace antes de ejecutar | La prueba exige el mensaje de costo y ese código |
| HE-04 | P14 | El historial no mostraba actores «Cocina» tal cual | Formato «Nombre (Rol)» (ver CC-02) | La prueba comprueba el rol y que ningún actor sea un correo |
| HE-05 | Ejecutor | El ensayo de J3 terminó con un error de codificación al imprimir «→» | La consola de Windows (cp1252) no codifica esa flecha | El ejecutor fuerza UTF-8 en su salida; los procesos hijos también |
| HE-06 | Regresión | Los casos de punta a punta no producían resultados dentro de la corrida | Mismo problema de codificación en el proceso hijo de `casos.py` | Los procesos hijos se lanzan con UTF-8 |

Que el arnés haya fallado ante estos supuestos errados es la evidencia de que compara con lo observado.

## 4. Hallazgos de la revisión final (serie 1 de corridas) y qué se hizo

Este apartado describe la revisión hecha sobre la serie 1. Las series 1 y 2 se conservan en `evidencias/serie1/` y `evidencias/serie2-sin-mejoras/`; la serie final (con las mejoras C5 y C8 y las pruebas P17 y P18) es la que entra a los indicadores.

Antes de entregar se hizo una revisión independiente de toda la rama. No encontró defectos del sistema ni resultados falsos en las corridas, pero sí **debilidades del propio expediente** que se corrigieron; como tocaban el arnés, las corridas oficiales se **repitieron completas** (serie 2: RUN00-base, RUN01 y RUN02). La serie 1 se conserva en `evidencias/serie1/`, con su versión, y no entra a los indicadores.

| ID | Hallazgo | Corrección |
|---|---|---|
| RV-01 | El indicador «logro demostrado» contaba R19 aunque su conclusión (K11) quedaba parcial; contradecía la regla «un requisito parcial no cuenta». Valor correcto: 13/19 (68,4 %), no 14/19 | `requisitos_demostrados` excluye los requisitos de conclusiones limitadas; prueba unitaria nueva |
| RV-02 | Vault desconectado se detectaba pero no se reconectaba al arrancar con `--sin-reiniciar` | Se reconecta a la red privada con su alias, y la acción se declara en las advertencias; prueba unitaria nueva |
| RV-03 | Con Docker caído o servicios no sanos, el camino `--sin-reiniciar` terminaba con un error en vez de registrar `no_ejecutada` | La restauración está protegida (si falla, todas quedan `no_ejecutada` con el motivo) y las precondiciones revisan la salud de los servicios; pruebas unitarias nuevas |
| RV-04 | Comprobaciones que no podían fallar o no comprobaban lo que decían: P05 (el pedido se filtraba por `_id`, único), P08 (cualquier línea `PERMISO` pasaba), P15 (el pedido ajeno estaba sin pagar y nunca habría estado en la cola de cocina), P09 (`sin cookie` pasaba siempre) | P05 filtra por la clave de idempotencia; P08 exige la línea 404 del pedido; P15 usa un pedido pagado y comprueba que la cola de cocina sí lo contiene; P09 exige `DENEGADO` y que ningún backend recibiera la petición (CC-03) |
| RV-05 | Verificaciones que las fichas prometían y no se hacían: total en pantalla (P01), orden de los pasos del historial (P14), consulta a la base y log de la caída (P12), estado y total de GraphQL contra MongoDB (P07); y el informe afirmaba más de una fuente para todas las pruebas | Se agregaron las comprobaciones, y el informe indica qué pruebas usan una o varias fuentes |
| RV-06 | El registro anotaba el commit del código fuente, pero las imágenes de los contenedores se llaman igual en cualquier copia del proyecto: la línea base compartía las imágenes del backend con la copia principal | El arnés reconstruye las imágenes (`up -d --build`) y registra el id de cada una |
| RV-07 | El registro consolidado mezclaba la línea base en su columna «Consolidado» | Solo entran las corridas de la versión final |

Hallazgos menores, no corregidos (quedan como riesgo declarado en el informe): el escáner de secretos no reconoce cabeceras serializadas en JSON ni tokens `Bearer` o `hvs.` (hoy no hay ninguno porque solo se guardan cabeceras de una lista permitida); una prueba con cero comprobaciones se marcaría aprobada (ningún camino actual lo hace); una corrida parcial guardada como corrida final no cuenta las pruebas ausentes como no ejecutadas; los rangos de evidencias de la matriz de conclusiones pueden abarcar evidencias de otras pruebas; no se valida que los 27 controles estén todos presentes; y la comprobación de identidad del gateway solo mira que la respuesta contenga la palabra `gateway`.

## 5. Incidencias descubiertas por las corridas oficiales

INC-04 e INC-05 se **demuestran** en la corrida de la línea base de la serie final: P18 y P17 quedan `fallida` en `RUN00-base` (`ce243f3`) con datos reales (209 archivos de TLS y 73 tokens ajenos visibles; despacho concedido en Las Condes a 5,3 km). Eran brechas conocidas por la retroalimentación de la Evaluación 2, no hallazgos nuevos del arnés, y se corrigieron antes de ejecutar `RUN01` y `RUN02`, donde ambas pruebas aprueban. Su fila en la sección 1 trae la causa, la corrección y la validación.

Las corridas de la versión final (`RUN01` y `RUN02`) no abrieron incidencias nuevas: las 18 pruebas y los 27 controles aprobaron en las dos.
