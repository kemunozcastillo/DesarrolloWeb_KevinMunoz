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

{{TABLA_REQUISITOS}}

**Fuera de alcance.** Rendimiento y carga (la prueba de carga de la Unidad 2 se cita solo como contexto y no sostiene ninguna conclusión de este informe), dispositivos físicos, y el proveedor de pago real.

## 2. Línea base y versión final

Dos versiones del sistema participan en la evaluación:

- **Línea base:** el commit `ce243f3` (rama `logs-de-seguridad`), el estado exacto al comenzar la Unidad 3. Se ejecuta desde un `git worktree` aparte, con el mismo arnés de pruebas.
- **Versión final:** la etiqueta `u3-final-2`, que apunta al commit de entrega en `main`. Incluye las mejoras de la recuperación de la Evaluación 2 (C5: mínimo privilegio en montajes y broker autenticado; C8: despacho por distancia real), que la línea base no tiene. Las corridas RUN01 y RUN02 se hicieron sobre commits cuyo código (sistema y arnés) es idéntico al de la entrega; solo difieren documentos y evidencias (sección 8). Es la versión sobre la que se calculan los indicadores y se sostienen las conclusiones.

{{TABLA_CORRIDAS}}

Las corridas de la línea base y de la versión final **no se mezclan**: los indicadores y las conclusiones usan solo las corridas de la versión final, y la línea base se muestra aparte para compararla (entre ambas hay cambios reales de producto, las mejoras C5 y C8, y la sección 8 muestra su efecto prueba por prueba).

### Ficha del entorno de la versión final

{{FICHA_ENTORNO}}

El sistema corre en un solo equipo (Windows 11, Docker Desktop). El navegador de las corridas es Chromium dirigido por Playwright; el viewport móvil es una **emulación** (390×812, escala 2, táctil) declarada en el registro de cada corrida. Cada corrida empieza con `docker compose down -v` y `docker compose up -d` (estado inicial controlado, con la semilla de datos de demostración) y registra el commit, la fecha con zona horaria, el ejecutor, el navegador y el viewport.

## 3. Inventario de flujos

Los 18 flujos salen de las pantallas del frontend. Se profundizó en los seis de mayor riesgo (los que cambian dinero, datos o permisos); el resto se cubre con los controles de regresión y con el protocolo manual de pantallas. La prioridad es **Alta** para los flujos críticos (los que se recorren con pruebas profundas), **Media** para riesgo alto o medio sin prueba profunda y **Baja** para el resto.

{{TABLA_FLUJOS}}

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

{{TABLA_CRITERIOS}}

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

{{TABLA_RESULTADOS}}

{{NARRATIVA_RESULTADOS}}

Pruebas distintas planificadas: **{{PRUEBAS_DISTINTAS}}**. Corridas de la versión final: **{{REPETICIONES}}** (por tanto, ejecuciones individuales de prueba: **{{EJECUCIONES_TOTALES}}**). Controles de regresión por corrida: **{{CONTROLES_TOTALES}}**. Pruebas distintas y repeticiones se cuentan por separado.

**Regla de consolidación (fijada antes de ejecutar).** Una prueba distinta es `aprobada` si lo fue en todas las corridas de la versión final; aprobada en una y fallida en otra es `intermitente` y cuenta como no aprobada; fallida en alguna es `fallida`; si no falló pero alguna corrida la dejó `bloqueada` o `no_ejecutada`, se informa así y no cuenta como aprobada. Los resultados completos, incluidos los de la línea base, están en `registro-ejecuciones.md`.

## 9. Incidencias y correcciones

{{NARRATIVA_INCIDENCIAS}}

El registro completo (síntoma, impacto, pasos, esperado, evidencia, causa, corrección, versión, nueva ejecución y estado) está en `incidencias.md`. Solo se registran incidencias reales.

## 10. Indicadores

Calculados sobre las corridas de la versión final con la regla de consolidación anterior. Un denominador cero se informa como «no calculable», nunca como 100 %.

{{TABLA_INDICADORES}}

Cómo leerlos: la **cobertura del diseño** dice cuánto del alcance tiene pruebas definidas; la **ejecución del plan** dice cuántas de esas pruebas se llegaron a ejecutar; la **aprobación observada** dice cuántas de las ejecutadas pasaron; y el **logro demostrado** dice cuántos requisitos tienen todas sus pruebas aprobadas y cuya conclusión no quedó limitada a «parcialmente demostrada» (un requisito parcial no cuenta: por eso R19, sostenido solo con emulación móvil, y R07, cuya regla de distancia usa un geocodificador de demostración, no suman). Un requisito cubierto solo por controles de regresión (R01, R05, R12 y R13: 4 de 19) **no** cuenta ni en la cobertura del diseño ni en el logro demostrado; se informa aparte, con su conclusión «parcialmente demostrada». R03 (promociones) no tiene ni prueba ni control automático y queda «no demostrado». Las pruebas bloqueadas o no ejecutadas no respaldan ningún logro.

## 11. Matriz de conclusiones

Cada conclusión indica su resultado (demostrada, parcialmente demostrada o no demostrada), derivado automáticamente del estado consolidado de sus pruebas y limitado por lo que la evidencia puede sostener. La matriz completa requisito–flujo–prueba–evidencia está en `trazabilidad.csv`.

{{MATRIZ_CONCLUSIONES}}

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
