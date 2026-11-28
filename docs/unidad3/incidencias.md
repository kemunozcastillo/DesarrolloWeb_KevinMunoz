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

### Causa, corrección y validación posterior

| ID | Causa | Corrección | Versión | Nueva ejecución | Estado |
|---|---|---|---|---|---|
| INC-01 | Confirmada por el commit: `pantallas.py` esperaba un texto que siempre está en la barra de estados y no recargaba la ruta, así que la captura 09 salía igual a la 06 («Esperando cocina») | `03594d1` «corrige la captura de Entregado»: ahora recarga la ruta y espera la etiqueta de estado `Entregado` | Unidad 2 (anterior a la línea base `ce243f3`) | Galería regenerada en la Unidad 2 (la captura 09 ya muestra «Entregado») | Cerrada en la Unidad 2; no hay prueba automática propia en la Unidad 3 (riesgo pendiente: los scripts de pantallas no se vuelven a ejecutar aquí) |
| INC-02 | El componente de aviso (toast) no tenía un enlace de acción | `ce243f3` «el aviso de producto agregado trae un enlace Ir al carrito» (es la **línea base** de esta evaluación) | `ce243f3` | Los pasos de P01 y P02 hacen clic en ese enlace para continuar: si faltara, la prueba fallaría (corridas RUN00-base, RUN01 y RUN02, ver `registro-ejecuciones.md`) | Cerrada; validada por P01 y P02 |
| INC-03 | Vault (modo de desarrollo) guarda su estado solo en memoria: al reiniciar el contenedor se pierde lo inicializado y queda sellado | **No corregida** en esta entrega. Está documentada como limitación en el README («Si Vault se reinicia solo, queda sellado… se arregla con `docker compose up -d`»), y el arnés la maneja: restablece Vault tras una prueba que lo desconecta y reinicia el entorno completo al comenzar cada corrida | Sin cambio de código | P16 prueba la caída y la recuperación controladas de Vault (el servicio responde 503 y vuelve a 200); no prueba el reinicio con pérdida de estado | Abierta, con mitigación operativa. Riesgo pendiente: en un reinicio real del equipo se necesita intervención manual |

## 2. Cambios de criterio

| ID | Criterio | Qué decía la versión 1 | Por qué estaba mal | Versión 2 | Cuándo | Pruebas afectadas |
|---|---|---|---|---|---|---|
| CC-01 | CA15 (P15) | Un cliente que pide `GET /pedidos?cola=cocina` recibe 403 | El servicio de pedidos filtra por dueña: el cliente recibe 200 con **solo sus propios pedidos**. Es el diseño de la Unidad 2 (R15: propiedad del recurso); el 403 era un supuesto errado del criterio, no un defecto. La protección que importa (no ver pedidos ajenos ni la cola) se cumple | 403 para despacho y cocina; el cliente recibe solo sus pedidos y ninguno ajeno | En los ensayos, antes de toda corrida oficial | P15; se repitió en un ensayo y en las tres corridas oficiales |
| CC-02 | CA14 (P14) | Los actores del historial son «Cocina» y «Encargado de despacho» | El historial guarda «Nombre (Rol)», por ejemplo «Francisca Lagos (Cocina)». Aclaración de redacción; no cambia lo que se exige | Actores con nombre y rol | En los ensayos, antes de toda corrida oficial | P14 |

El criterio nunca se cambió para convertir un fallo del sistema en aprobación: en ambos casos el sistema se comportaba según su diseño y lo que estaba mal era lo escrito en el criterio.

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

## 4. Incidencias descubiertas por las corridas oficiales

Ver la sección 9 del informe: ninguna prueba de las corridas oficiales requirió abrir una incidencia nueva si no figura abajo.

<!-- INCIDENCIAS-OFICIALES -->
