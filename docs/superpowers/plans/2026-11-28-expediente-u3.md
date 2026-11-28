# Expediente de integración y validación (Unidad 3): plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir un arnés automático que ejecute recorridos de extremo a extremo (frontend → gateway → servicios → MongoDB), deje evidencias numeradas y vinculadas, y producir con sus resultados reales el expediente que pide la Evaluación 3.

**Architecture:** Un paquete Python `pruebas/u3/` con núcleo puro y probado (modelos, almacén de evidencias, sanitizador, indicadores), recolectores (captura, red, logs por `X-Request-Id`, consulta a MongoDB), fichas de prueba como datos, tres módulos de recorridos (J1, J2, J3) y un ejecutor por línea de comandos. Los documentos del expediente se generan o se redactan a partir de `registro.json` de cada corrida.

**Tech Stack:** Python 3.14, Playwright (Chromium), httpx, pytest, `docker compose` y `mongosh` dentro del contenedor `mongo`, Git (worktree para la línea base).

**Spec:** `docs/superpowers/specs/2026-11-28-expediente-u3-design.md`

## Global Constraints

- Identificadores: R (requisito), F (flujo), CA (criterio), P (prueba), RUN (ejecución), E (evidencia), INC (incidencia). Se conservan R1 a R14 (escritos R01 a R14) y S01 a S44 de la Unidad 2; se agregan R15 acceso protegido y propiedad, R16 integridad de precios y pagos, R17 dependencia caída, R18 agregación GraphQL con permisos y límites, R19 interfaz responsiva.
- Viewports: escritorio 1280×900; móvil emulado 390×812 (se declara como emulación).
- Estado inicial controlado: `docker compose down -v` y `docker compose up -d` (sin `--build`); esperar todos los servicios sanos.
- Línea base: commit `ce243f3`, ejecutada desde un `git worktree`. Rama de trabajo `unidad-3`; etiqueta anotada `u3-final` sobre la versión final. El estudiante fusiona a `main`; no se fusiona ni se reescribe historial desde el arnés.
- Nunca se guardan cookies, `Authorization`, `Set-Cookie`, tokens ni contraseñas en evidencias, logs, capturas ni exportaciones de red. Datos ficticios.
- No se evalúa rendimiento ni se concluye sobre él. Analítica y gRPC: sin cambios (ADR 0001).
- Estados de prueba: `aprobada`, `fallida`, `bloqueada` (precondición no cumplida, con motivo), `no_ejecutada` (con motivo). Un rechazo correcto del sistema cuenta como `aprobada`.
- Regla de consolidación (fijada antes de ejecutar): una prueba distinta es `aprobada` si lo fue en todas las corridas válidas de la versión evaluada; si lo fue en una y falló en otra es `intermitente` y cuenta como `fallida` en los indicadores, informándola aparte. `bloqueada` y `no_ejecutada` se informan aparte y no se quitan del denominador de la ejecución del plan.
- Indicadores (×100; si el denominador es cero: "no calculable" con la razón): cobertura del diseño = requisitos con criterios y pruebas definidos / requisitos en alcance; ejecución del plan = pruebas distintas aprobadas o fallidas / pruebas distintas planificadas; aprobación observada = pruebas distintas aprobadas / pruebas distintas ejecutadas; logro demostrado = requisitos con criterios cumplidos con evidencia suficiente / requisitos en alcance (parcial no cuenta).
- Cambios al código de la aplicación: tope de unas 6 horas en total; una incidencia se corrige solo si el arreglo es pequeño; el criterio nunca se cambia para convertir un fallo en aprobación (si el criterio tenía un error, se documenta el motivo y se repiten las pruebas afectadas).
- Antes de instalar cualquier paquete nuevo hay que pedir permiso al estudiante.
- Fechas con zona horaria (ISO 8601, por ejemplo `-03:00`).

## Review Focus

Entradas o condiciones que el diseño implica y que ninguna tarea probaría por sí sola; cada una tiene su prueba en la tarea indicada:

1. **Secretos en las evidencias** (Tarea 2): un archivo con `pf_sesion=`, `Set-Cookie`, `Authorization`, `X-Credencial-Interna` o una contraseña de demostración debe detectarse y hacer fallar la corrida.
2. **Estado sucio entre corridas o pruebas** (Tarea 6): bloqueo de cuenta por 5 intentos fallidos, límite de 20 logins por minuto por IP, stock modificado por P04; el ejecutor debe restaurar o declarar `bloqueada`, nunca aprobar con datos residuales.
3. **Fallo a medias** (Tarea 5): si el arnés muere con `pagos` detenido, Vault desconectado o el Auth Service reiniciándose, el siguiente arranque debe detectarlo y restablecer (los gestores de fallo restauran en `finally`).
4. **Excepción inesperada marcada como aprobada o como bloqueada** (Tarea 6): una excepción en una prueba es `fallida`; solo `Bloqueada` (precondición) da `bloqueada`.
5. **Precondiciones del entorno** (Tarea 6): Docker apagado, otro programa en el puerto 8080 de IPv4 o servicios no sanos deben terminar con un mensaje claro y todas las pruebas `no_ejecutada`, no con falsos aprobados.

---

## Estructura de archivos

| Archivo | Responsabilidad |
|---|---|
| `pruebas/u3/nucleo.py` | `Estado`, `Ficha`, `Observacion`, `Bloqueada` |
| `pruebas/u3/evidencias.py` | `Almacen` (numeración E por corrida), `sanear_cabeceras`, `buscar_secretos`, `escanear_carpeta` |
| `pruebas/u3/recolectores.py` | `RegistradorRed`, `logs_de_peticion`, `consulta_mongo`, `capturar` |
| `pruebas/u3/entorno.py` | versión, reinicio, espera de salud, gestores de fallo |
| `pruebas/u3/contexto.py` | `Contexto` que reciben las pruebas |
| `pruebas/u3/fichas.py` | requisitos, criterios y fichas P01 a P16 como datos |
| `pruebas/u3/j1_compra.py`, `j2_consulta.py`, `j3_cocina.py` | funciones `p01` a `p16` |
| `pruebas/u3/regresion.py` | pytest y `casos.py --docker` como controles C01… |
| `pruebas/u3/contratos.py` | frontend contra la matriz de rutas del gateway |
| `pruebas/u3/indicadores.py` | consolidación y cuatro indicadores |
| `pruebas/u3/informes.py` | genera fichas, registro consolidado, índice, trazabilidad, bitácora |
| `pruebas/u3/ejecutar.py` | CLI |
| `pruebas/u3/tests/` | pruebas pytest de la parte pura |
| `docs/unidad3/` | el expediente (ver el diseño) |

---

### Task 1: Núcleo, indicadores y consolidación

**Files:** Create `pruebas/u3/__init__.py`, `pruebas/u3/nucleo.py`, `pruebas/u3/indicadores.py`; Test `pruebas/u3/tests/test_indicadores.py`.

**Interfaces:**
- Produces (`nucleo.py`): `Estado = Literal["aprobada","fallida","bloqueada","no_ejecutada"]`; `@dataclass Ficha(id: str, titulo: str, flujo: str, tipo: Literal["exito","rechazo","limite","recuperacion"], viewport: Literal["escritorio","movil","n/a"], requisitos: list[str], criterio: str, precondiciones: list[str], procedimiento: list[str], esperado: str, verificacion: list[str], restauracion: str)`; `@dataclass Observacion(observado: str, estado: Estado, evidencias: list[str], motivo: str = "")`; `class Bloqueada(Exception)`.
- Produces (`indicadores.py`): `consolidar(corridas: list[dict[str, Estado]]) -> dict[str, str]` con valores `aprobada|fallida|intermitente|bloqueada|no_ejecutada`; `calcular(planificadas: list[str], consolidado: dict[str, str], requisitos_en_alcance: list[str], requisitos_con_prueba: set[str], requisitos_demostrados: set[str]) -> dict[str, dict]` con claves `cobertura_diseno`, `ejecucion_plan`, `aprobacion_observada`, `logro_demostrado`; cada valor `{"numerador": int, "denominador": int, "porcentaje": float | None, "nota": str}`.

- [ ] **Step 0: Preparar la rama**: `git checkout -b unidad-3` (desde `logs-de-seguridad`); agregar `.ensayo/` a `.gitignore`; `git add docs/superpowers && git commit -m "U3: diseño y plan"`.
- [ ] **Step 1: Write failing tests** en `test_indicadores.py`: `test_aprobada_en_todas_las_corridas`, `test_intermitente_cuenta_como_fallida_en_indicadores` (corridas `[{"P01":"aprobada"},{"P01":"fallida"}]` → `"intermitente"`; `aprobacion_observada` con 1 aprobada y 1 intermitente = 1/2), `test_denominador_cero_no_calculable` (`porcentaje is None` y nota que contiene "no calculable"), `test_bloqueadas_no_salen_del_denominador_del_plan` (4 planificadas, 1 bloqueada, 1 no_ejecutada, 1 aprobada, 1 fallida → ejecución del plan 2/4 = 50.0), `test_logro_parcial_no_cuenta`.
- [ ] **Step 2: Run** `python -m pytest pruebas/u3/tests/test_indicadores.py -q` → FAIL (módulo inexistente).
- [ ] **Step 3: Implement** `nucleo.py` e `indicadores.py` según las firmas; porcentaje con un decimal.
- [ ] **Step 4: Run** el mismo comando → PASS.
- [ ] **Step 5: Commit** `git add pruebas/u3 && git commit -m "U3: núcleo e indicadores con consolidación de repeticiones"`.

### Task 2: Almacén de evidencias y sanitizador

**Files:** Create `pruebas/u3/evidencias.py`; Test `pruebas/u3/tests/test_evidencias.py`.

**Interfaces:**
- Produces: `PERMITIDAS = ("x-request-id","content-type","content-length","strict-transport-security","location","cache-control")`; `sanear_cabeceras(cab: dict[str,str]) -> dict[str,str]` (solo las permitidas, claves en minúscula); `buscar_secretos(texto: str) -> list[str]` (devuelve los patrones hallados: `pf_sesion=`, `set-cookie`, `authorization:`, `x-credencial-interna`, `x-vault-token`, y las contraseñas de demostración `Cliente2026`, `Admin2026`, `Dueno2026`, `Cocina2026`, `Despacho2026`, `Clave2026`); `escanear_carpeta(ruta: Path) -> list[tuple[Path,str]]` (archivos de texto; los binarios se omiten); `class Almacen(raiz: Path, run: str)` con `guardar_texto(p: str, tipo: str, nombre: str, contenido: str, rid: str | None = None) -> str` y `guardar_bytes(p, tipo, nombre, datos: bytes, rid=None) -> str`, que devuelven el ID `E001`, `E002`… (numeración por corrida), escriben `RAIZ/RUN/E001-P01-tipo-nombre.ext`, **rechazan** (ValueError) texto con secretos, y `indice() -> list[dict]` con `{id, p, tipo, ruta, rid, descripcion}`.

- [ ] **Step 1: Write failing tests**: `test_sanear_quita_cookie_y_authorization`, `test_buscar_secretos_detecta_cookie_y_clave_demo`, `test_almacen_numera_por_corrida` (dos almacenes con distinta `run` empiezan ambos en E001; dentro de uno, E001, E002), `test_almacen_rechaza_texto_con_secretos`, `test_escanear_carpeta_reporta_archivo` (Review Focus 1).
- [ ] **Step 2: Run** `python -m pytest pruebas/u3/tests/test_evidencias.py -q` → FAIL.
- [ ] **Step 3: Implement** `evidencias.py` con las firmas de arriba (rutas relativas con `/` en el índice).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `U3: almacén de evidencias con sanitizador`.

### Task 3: Fichas de prueba y protocolo v1 (antes de ejecutar)

**Files:** Create `pruebas/u3/fichas.py`; Test `pruebas/u3/tests/test_fichas.py`; Create (generados) `docs/unidad3/protocolos/P01.md`…`P16.md` e `docs/unidad3/protocolos/README.md`.

**Interfaces:**
- Produces: `REQUISITOS: dict[str,str]` (R01…R19 con su texto; R01 a R14 del caso copiados de la sección 0 del README, R15 a R19 los transversales), `ALCANCE: list[str]` (los 19), `FICHAS: dict[str, Ficha]` (P01…P16), `FLUJOS: dict[str, dict]` (F01…F18 con `{"nombre","pantalla","rol","servicios","riesgo": "alto|medio|bajo","justificacion","estado_inicial","critico": bool}`), `def ficha_md(f: Ficha) -> str`.
- Escenarios (spec): P01 compra éxito escritorio; P02 compra éxito móvil; P03 precio/monto alterado y notificación sin firma; P04 sin stock; P05 doble envío e idempotencia; P06 anular pedido pagado; P07 pedido propio con persistencia en sesión nueva; P08 pedido ajeno; P09 sin sesión; P10 sesión expirada (reinicio del Auth Service); P11 límite GraphQL; P12 `pagos` caído con error parcial y recuperación; P13 pedido propio en móvil; P14 cocina y despacho con roles correctos; P15 rechazo por rol; P16 Vault inaccesible y recuperación. Cada `criterio` es un CA01…CA16 con texto observable, escrito sin conocer resultados.

- [ ] **Step 1: Write failing tests**: `test_todas_las_fichas_tienen_los_campos` (ninguna lista vacía ni texto vacío), `test_cada_ficha_enlaza_requisitos_existentes` (todo id está en `REQUISITOS`), `test_tres_flujos_criticos_cubren_exito_rechazo_y_limite` (por flujo J1, J2, J3 hay al menos un `tipo` en `exito`, `rechazo` y `limite` o `recuperacion`), `test_todo_requisito_en_alcance_tiene_ficha_o_control` (R01 a R19 aparece en alguna ficha o en `CONTROLES` de la Tarea 8; mientras no exista `CONTROLES`, la prueba se marca `xfail` con ese motivo y se activa en la Tarea 8).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `fichas.py`; la verificación de cada ficha nombra las fuentes: captura de pantalla, solicitud y respuesta con `X-Request-Id`, log del backend y consulta a MongoDB (base y colección concretas: `pf_pedidos.pedidos`, `pf_pagos.pagos`, `pf_inventario.items`, `pf_inventario.reservas`).
- [ ] **Step 4: Run** → PASS (salvo el `xfail`).
- [ ] **Step 5: Generate** los `protocolos/Pxx.md` con `python -c "from pruebas.u3.fichas import FICHAS, ficha_md; ..."` (o `informes.py` cuando exista) y **commit** `U3: protocolo v1 (criterios y fichas, antes de ejecutar)`. Este commit marca la versión 1 del protocolo: cualquier cambio posterior se registra en la bitácora con su motivo.

### Task 4: Recolectores

**Files:** Create `pruebas/u3/recolectores.py`; Test `pruebas/u3/tests/test_recolectores.py`.

**Interfaces:**
- Consumes: `Almacen`, `sanear_cabeceras` (Tarea 2).
- Produces: `class RegistradorRed(pagina: playwright.sync_api.Page)` con `.eventos: list[dict]` (cada uno `{"metodo","url","estado","rid","cabeceras": sanear_cabeceras(...)}` solo para URLs que contengan `/api/`) y `.ultimo(ruta_contiene: str, metodo: str | None = None) -> dict | None`; `logs_de_peticion(sistema: Path, rid: str, desde: str = "30m") -> dict[str, list[str]]` (claves `gateway`, `auth`, `pedidos`, `inventario`, `clientes`, `pagos`, `graphql`; líneas que contienen el `rid`, vía `docker compose logs --no-log-prefix --no-color --since`); `parsear_logs(texto: str, rid: str) -> list[str]` (función pura); `consulta_mongo(sistema: Path, base: str, coleccion: str, filtro: dict, proyeccion: dict | None = None, limite: int = 5) -> list[dict]` (ejecuta `mongosh` dentro de `mongo` con las credenciales del propio contenedor, `--eval` con `JSON.stringify(db.getCollection(...).find(...).limit(...).toArray())`, y parsea el JSON; los `$oid`/fechas se devuelven como cadenas); `capturar(pagina, almacen: Almacen, p: str, nombre: str, completa: bool = False) -> str` (guarda PNG, devuelve el ID E).

- [ ] **Step 1: Write failing tests** (puras): `test_parsear_logs_filtra_por_rid` (texto de ejemplo con tres líneas, solo las del rid), `test_registrador_ignora_cabeceras_secretas` (una respuesta simulada con `set-cookie` no aparece en `cabeceras`; se prueba con un objeto simulado que tenga `headers`, `request`, `status`).
- [ ] **Step 2: Run** `python -m pytest pruebas/u3/tests/test_recolectores.py -q` → FAIL.
- [ ] **Step 3: Implement** el módulo. `consulta_mongo` usa `docker compose exec -T mongo sh -c 'mongosh --quiet --tls --tlsCAFile /run/tls/ca.pem --host localhost -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin <base> --eval "<js>"'` (ya probado en la guía del video); nunca escribe la clave en la línea de comandos del anfitrión.
- [ ] **Step 4: Run** → PASS; y probar `consulta_mongo` a mano contra el sistema levantado: `python -c "from pathlib import Path; from pruebas.u3.recolectores import consulta_mongo; print(consulta_mongo(Path('.'), 'pf_pedidos','pedidos',{}, {'estado':1}, 2))"` → imprime una lista de documentos.
- [ ] **Step 5: Commit** `U3: recolectores de red, logs y MongoDB`.

### Task 5: Entorno y gestores de fallo

**Files:** Create `pruebas/u3/entorno.py`; Test `pruebas/u3/tests/test_entorno.py`.

**Interfaces:**
- Produces: `info_version(sistema: Path) -> dict` (`commit`, `commit_corto`, `rama`, `sucio: bool`, `etiqueta: str | None`, `fecha: str` ISO con zona); `reiniciar(sistema: Path) -> None` (`down -v`, `up -d`, luego `esperar_sano`); `esperar_sano(sistema: Path, timeout: int = 240) -> None` (lanza `TimeoutError` con los servicios no sanos); `precondiciones(sistema: Path) -> list[str]` (lista de problemas: Docker apagado, `https://localhost:8080/api/salud` distinto de 200, puerto 8080 atendido por otro programa); `@contextmanager detener_servicio(sistema, nombre: str)`, `@contextmanager desconectar_vault(sistema)` y `reiniciar_servicio(sistema, nombre)`; los gestores restauran en `finally` y esperan a que el servicio vuelva a estar sano; `restablecer_fallos_pendientes(sistema) -> list[str]` (si encuentra `pagos` detenido o Vault fuera de la red `privada` lo restaura y lo informa, Review Focus 3).

- [ ] **Step 1: Write failing tests** (con `subprocess.run` simulado por `monkeypatch`): `test_info_version_marca_sucio_si_hay_cambios`, `test_detener_servicio_reinicia_aunque_falle_el_bloque` (el bloque lanza excepción; se comprueba que se llamó a `docker compose start <nombre>`), `test_desconectar_vault_reconecta_con_alias` (se llamó a `docker network connect --alias vault ...`).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** reutilizando la lógica ya probada de `pruebas/e2e/casos.py` (caso 10.7: `docker network disconnect/connect --alias vault`). Nota de entorno: PowerShell/Git Bash, usar `MSYS_NO_PATHCONV=1` solo en comandos con rutas de contenedor.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `U3: entorno reproducible y gestores de fallo con restauración`.

### Task 6: Contexto y ejecutor

**Files:** Create `pruebas/u3/contexto.py`, `pruebas/u3/ejecutar.py`; Test `pruebas/u3/tests/test_ejecutar.py`.

**Interfaces:**
- Consumes: Tareas 1 a 5.
- Produces (`contexto.py`): `class Contexto(sistema: Path, run: str, almacen: Almacen, ca: Path)` con `.api(rol: str | None) -> httpx.Client` (base `https://localhost:8080/api/v1`, `verify=ca`, `Origin` fijo; cuentas por rol: `cliente`=`cliente@correo.cl`/`Cliente2026`, `otro`=`benjamin.castro@correo.cl`/`Clave2026`, `admin`, `cocina`, `despacho` con las cuentas de demostración del README; sesiones en caché por corrida), `.pagina(viewport: Literal["escritorio","movil"], rol: str | None = None) -> Page` (contexto nuevo de Playwright con `ignore_https_errors=True`, `locale="es-CL"`, `device_scale_factor=2` y `is_mobile=True, has_touch=True` solo en móvil; si hay `rol`, inicia sesión por el formulario), `.olvidar_sesiones()`, `.mongo(base, coleccion, filtro, proyeccion=None)`, `.logs(rid)`, `.rid(respuesta) -> str`; un limitador de logins que espera si ya hubo 15 en los últimos 60 s (el gateway permite 20 por minuto por IP).
- Produces (`ejecutar.py`): `ejecutar_prueba(ficha: Ficha, funcion, ctx) -> dict` (mide inicio y fin con zona; `Bloqueada` → `bloqueada`; cualquier otra excepción → `fallida` con el texto del error; devuelve `{"p","estado","observado","esperado","evidencias","motivo","inicio","fin","viewport"}`) y la CLI: `python pruebas/u3/ejecutar.py --run RUN01 [--sistema .] [--solo P01,P02] [--sin-reiniciar] [--ensayo]`; escribe `docs/unidad3/evidencias/RUN01/registro.json` y `registro.md` (con `version`, `inicio`, `fin`, `ejecutor` "Kevin Muñoz", `entorno` con SO, versiones de Docker, Python y Playwright, `navegador` con nombre y versión, y la lista de pruebas); `--ensayo` escribe en `.ensayo/` (ignorado por Git) y no cuenta para el expediente. Al terminar corre `escanear_carpeta` y falla si hay secretos.

- [ ] **Step 1: Write failing tests**: `test_excepcion_inesperada_es_fallida` y `test_bloqueada_conserva_motivo` (funciones de prueba falsas), `test_precondicion_fallida_marca_no_ejecutadas` (con `precondiciones` simulada devolviendo `["Docker apagado"]`, todas las pruebas salen `no_ejecutada` con ese motivo y ninguna aprobada), `test_registro_json_incluye_version_y_zona_horaria`.
- [ ] **Step 2: Run** `python -m pytest pruebas/u3/tests/test_ejecutar.py -q` → FAIL.
- [ ] **Step 3: Implement** ambos módulos. Orden de ejecución: P01 a P16 en orden; después de P10 y P16 llama `ctx.olvidar_sesiones()`.
- [ ] **Step 4: Run** → PASS. Verificación manual con sistema levantado: `python pruebas/u3/ejecutar.py --run ENSAYO --ensayo --solo P99` → error claro por prueba inexistente.
- [ ] **Step 5: Commit** `U3: contexto y ejecutor con registro por corrida`.

### Task 7: Recorrido J1 (compra), P01 a P06

**Files:** Create `pruebas/u3/j1_compra.py`.

**Interfaces:**
- Consumes: `Contexto` (Tarea 6), recolectores, `FICHAS`.
- Produces: `p01(ctx) -> Observacion` … `p06(ctx) -> Observacion`, y `FUNCIONES_J1: dict[str, Callable]`.

Cada prueba sigue el mismo patrón: ejecuta la acción en la interfaz, toma el `X-Request-Id` de la respuesta observada, guarda captura, solicitud y respuesta (sanitizadas), log por `rid` y consulta a MongoDB, y compara con el esperado de su ficha.
- P01 (escritorio, cliente `cliente`): armar un bowl regular de quinoa, salmón, goma, mango y edamame (como `pruebas/e2e/pantallas.py`), confirmar, pagar en la pasarela (`[data-pagar]`, luego `button.pagar`) y llegar a `#/orden/PF-…`. Esperado: la pantalla muestra "Esperando cocina" y "Aprobado"; `pf_pedidos.pedidos` con `estado: "PAGADO"`, `venta.numero` y `boleta.numero`; `pf_pagos.pagos` con un solo documento `estado: "APROBADO"` para ese pedido; `pf_inventario.reservas` con `estado: "ACTIVA"`; el stock de `base_quinoa` bajó 1 respecto de antes (consulta previa y posterior).
- P02: lo mismo en móvil; además `scrollWidth <= innerWidth + 1` en cada pantalla (sin desborde horizontal).
- P03: con `ctx.api("cliente")`, crear pedido con `precioUnitario` y `total` falsos en el cuerpo → el total es el calculado por el servidor; iniciar pago con `monto: 1` → monto del pedido; notificación a `/pagos/notificacion` sin firma y con firma falsa → 401; el pedido sigue `PENDIENTE_PAGO` en MongoDB.
- P04: con `ctx.api("admin")` dejar `stock: 1` en un producto (guardando el valor anterior), pedir 2 unidades como `cliente` → 409 `SIN_STOCK`; la interfaz muestra el mensaje; `reservas` sin documento para ese pedido; **restaurar** el stock en `finally`.
- P05: dos `POST /pedidos` con la misma `Idempotency-Key` → mismo id; dos `POST /pagos` con la misma clave → mismo pago; notificación firmada repetida (firma con el secreto de Vault leído dentro del contenedor `pagos`, nunca impreso) → `repetido: true`; MongoDB: un solo pedido con esa idempotencia, un solo pago `APROBADO`, una sola venta.
- P06: sobre un pedido pagado, anular con motivo → `ANULADO`; `venta.anulada: true`; pago `DEVUELTO`; reserva `LIBERADA`; stock vuelve al valor previo.

- [ ] **Step 1: Write** las seis funciones con sus verificaciones; cada una termina con `Observacion` cuyo `estado` sale de comparar contra el esperado (nunca fijo).
- [ ] **Step 2: Run** `python pruebas/u3/ejecutar.py --run ENSAYO --ensayo --solo P01,P02,P03,P04,P05,P06` con el sistema levantado (`docker compose up -d`) → lista de seis resultados con estados; revisar a mano que cada `observado` contenga datos reales (ids de pedido, estados, stock).
- [ ] **Step 3: Verify honesty**: forzar un fallo (por ejemplo, cambiar temporalmente el esperado de P01 a un texto falso) y comprobar que el ejecutor reporta `fallida`; revertir el cambio.
- [ ] **Step 4: Commit** `U3: recorrido J1 (compra) con verificación en MongoDB`.

### Task 8: Recorrido J2 (consulta), P07 a P13

**Files:** Create `pruebas/u3/j2_consulta.py`.

**Interfaces:** igual patrón; produce `p07`…`p13` y `FUNCIONES_J2`.
- P07: `cliente` ve su pedido en `#/orden/<id>` (identificador, estado, pagos y productos); `GET /pedidos/<id>` 200; `POST /graphql` `resumenPedido` con `pedido`, `pagos` y `productos` (tres subsistemas); MongoDB coincide; **en un contexto nuevo** (otra sesión) el pedido sigue ahí (persistencia).
- P08: `otro` pide el pedido de `cliente` por REST → 404 sin datos, por GraphQL → `resumenPedido: null`; el documento en MongoDB no cambia (se compara un hash antes y después); log del backend con `PERMISO`.
- P09: sin sesión → 401 `SIN_SESION` y la interfaz redirige a ingreso; el log del gateway muestra `DENEGADO` o `sin cookie`.
- P10: tras iniciar sesión, `reiniciar_servicio("auth")` (las sesiones están en memoria); la siguiente acción de la interfaz responde `SESION_EXPIRADA`, el frontend vuelve a la pantalla de ingreso con el mensaje; `ctx.olvidar_sesiones()`.
- P11: `resumenPedido` anidado con costo mayor que 1.000 → rechazo con el mensaje de costo (el caso 8.2 usa costo 11.102); `misPedidos(primeros: 51)` → `BAD_USER_INPUT`; las respuestas no traen datos.
- P12: con `detener_servicio("pagos")`, `resumenPedido` → `pagos: null` y un error parcial, y la pantalla del pedido muestra "No pudimos consultar los pagos en este momento." sin mostrar pagos inventados; al restaurar el servicio, la consulta vuelve a traer los pagos.
- P13: P07 en móvil.
- Al terminar esta tarea: crear `CONTROLES` en `fichas.py` (mapa requisito → controles de regresión C01…, ver Tarea 9) y activar el `xfail` de `test_todo_requisito_en_alcance_tiene_ficha_o_control`.

- [ ] **Step 1: Write** las siete funciones.
- [ ] **Step 2: Run** `python pruebas/u3/ejecutar.py --run ENSAYO --ensayo --solo P07,P08,P09,P10,P11,P12,P13` → siete resultados; comprobar que tras P10 y P12 el sistema queda sano (`curl.exe -sk https://localhost:8080/api/salud` con todo en `ok`).
- [ ] **Step 3: Commit** `U3: recorrido J2 (consulta, permisos y GraphQL)`.

### Task 9: Recorrido J3 y regresión, P14 a P16 y controles C01…

**Files:** Create `pruebas/u3/j3_cocina.py`, `pruebas/u3/regresion.py`; Test `pruebas/u3/tests/test_regresion.py`.

**Interfaces:**
- J3 produce `p14`…`p16`, `FUNCIONES_J3`. P14: crear y pagar un pedido de despacho (`modoEntrega: "DELIVERY"`), `cocina` acepta y lo marca listo desde la interfaz, `despacho` asigna chofer ("Andrea Muñoz") y entrega; MongoDB: `estado: "ENTREGADO"` y `historial` con los actores "Cocina" y "Encargado de despacho" (nombres de cuenta, no correos). P15: `despacho` intenta aceptar, `cocina` intenta despachar, `cliente` pide la cola de cocina → 403 cada uno; el estado del pedido no cambia (MongoDB). P16: con `desconectar_vault`, tras 31 s `GET /catalogo/items` → 503 `SECRETOS_NO_DISPONIBLES` y la interfaz muestra un mensaje comprensible; al reconectar vuelve a 200.
- `regresion.py` produce `correr_regresion(sistema: Path, almacen: Almacen) -> list[dict]`: ejecuta `pytest` de `servicios`, y `npm test` de `gateway`, `auth-service` y `graphql-gateway`, y `casos.py --docker --ca ca.pem --salida <carpeta de la corrida>`; devuelve controles `{"c": "C01"…, "origen": "casos 7.1"|"pytest servicios"|…, "estado", "detalle"}` (un control por caso de `casos.py` y uno por suite); `parsear_casos(ruta_json: Path) -> list[dict]` es puro y se prueba.

- [ ] **Step 1: Write failing tests**: `test_parsear_casos_convierte_ok_en_aprobada_y_ko_en_fallida` con un `e2e-resultados.json` de ejemplo de dos casos, y `test_ids_de_control_son_estables_y_consecutivos`.
- [ ] **Step 2: Run** `python -m pytest pruebas/u3/tests/test_regresion.py -q` → FAIL.
- [ ] **Step 3: Implement** `regresion.py` y `j3_cocina.py`. Dentro de una corrida, la regresión va **al final** porque el caso 7.11 bloquea la cuenta del dueño unos 5 minutos.
- [ ] **Step 4: Run** tests → PASS; ensayo `--solo P14,P15,P16` → tres resultados.
- [ ] **Step 5: Commit** `U3: recorrido J3 y controles de regresión`.

### Task 10: Verificador de contratos frontend–gateway

**Files:** Create `pruebas/u3/contratos.py`; Test `pruebas/u3/tests/test_contratos.py`.

**Interfaces:**
- Produces: `llamadas_frontend(dir_frontend: Path) -> set[tuple[str,str]]` (método y ruta normalizada con `:id` a partir de las llamadas `api.get/post/put/patch/del` y plantillas del JavaScript); `rutas_gateway(archivo: Path) -> set[tuple[str,str]]` (de `gateway/src/rutas.js` más las del propio gateway); `comparar(front, gateway) -> dict` con `faltan_en_gateway`, `sin_uso_en_frontend` y `coinciden`; `verificar_respuestas(eventos: list[dict]) -> list[str]` (durante las corridas, estados 4xx/5xx inesperados en rutas conocidas).

- [ ] **Step 1: Write failing tests**: `test_extrae_llamadas_de_un_fragmento_js` (`api.post("/pagos", {...})` → `("POST","/pagos")`; plantilla `/pedidos/${id}/anular` → `("POST","/pedidos/:id/anular")`), `test_comparar_detecta_ruta_inexistente`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**; el resultado de la comparación real se guarda en `docs/unidad3/contratos.md` (rutas y verbos; las diferencias encontradas son incidencias o decisiones de contrato).
- [ ] **Step 4: Run** tests → PASS; luego `python -m pruebas.u3.contratos` imprime el resumen real.
- [ ] **Step 5: Commit** `U3: verificador de contratos frontend y gateway`.

### Task 11: Generación de documentos y línea base

**Files:** Create `pruebas/u3/informes.py`; Test `pruebas/u3/tests/test_informes.py`.

**Interfaces:**
- Produces: `registro_consolidado_md(runs: list[dict]) -> str`; `indice_evidencias_md(runs: list[dict]) -> str`; `trazabilidad_csv(fichas, flujos, resultados_consolidados, runs) -> str` (columnas: requisito, flujo, pantalla, rol, servicio o integración, criterio, prueba, ejecución, evidencia, conclusión); `bitacora_md(sistema: Path, desde: str) -> str` (tabla de commits con fecha ISO, hash, mensaje y archivos agrupados por componente; las columnas de diferencia de contrato y siguiente acción se completan a mano); `tabla_indicadores_md(ind: dict) -> str`.
- Soporte de línea base: `ejecutar.py --sistema <dir>` ya existe (Tarea 6); crear el worktree con `git worktree add ../PokeFresh-linea-base ce243f3`.

- [ ] **Step 1: Write failing tests**: `test_trazabilidad_tiene_una_fila_por_requisito_y_prueba`, `test_indice_lista_todas_las_evidencias_con_ruta_relativa`, `test_bitacora_ordena_por_fecha`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `U3: generadores del expediente`.

### Task 12: Ejecuciones (línea base y versión final)

**Files:** Create `docs/unidad3/evidencias/RUN00-base/`, `RUN01/`, `RUN02/` (las produce el arnés); Modify `docs/unidad3/incidencias.md`.

- [ ] **Step 1: Ensayo completo** `python pruebas/u3/ejecutar.py --run ENSAYO --ensayo` hasta que no haya errores de arnés (los ensayos no entran al expediente).
- [ ] **Step 2: Línea base**: detener el despliegue actual (`docker compose down`), crear el worktree de `ce243f3` y correr `python pruebas/u3/ejecutar.py --run RUN00-base --sistema ..\PokeFresh-linea-base` (con el arnés de la rama `unidad-3`); volver a bajar ese despliegue.
- [ ] **Step 2b: Triage**: por cada prueba `fallida` o `bloqueada` crear `INC-xx` en `incidencias.md` (síntoma, impacto, pasos, esperado, evidencia, prioridad) **sin** borrar el resultado; investigar la causa con los logs correlacionados (confirmada o hipótesis) y, según la política del diseño, corregir lo pequeño. Cada corrección es un commit con mensaje `INC-xx: …`.
- [ ] **Step 3: Versión final**: con el código final comprometido y `git status` limpio, correr `RUN01` y luego `RUN02` (cada una arranca con `down -v` y `up -d`).
- [ ] **Step 4: Si una corrección cambió código después de `RUN01`**, `RUN01` y `RUN02` se repiten completas sobre la versión nueva; las corridas anteriores se conservan, marcadas con su versión, y no se mezclan.
- [ ] **Step 5: Commit** `U3: ejecuciones de línea base y versión final` (evidencias y registros, tras comprobar que `escanear_carpeta` no halla secretos).

### Task 13: Informe, matriz y documentos de apoyo

**Files:** Create `docs/unidad3/informe.md`, `docs/unidad3/trazabilidad.csv`, `docs/unidad3/indice-evidencias.md`, `docs/unidad3/registro-ejecuciones.md`, `docs/unidad3/bitacora.md`, `docs/unidad3/incidencias.md`, `docs/unidad3/responsive-manual.md`, `docs/unidad3/defensa.md`, `docs/unidad3/contratos.md`.

- [ ] **Step 1: Generate** con `informes.py` los archivos automáticos desde los `registro.json` reales y calcular los cuatro indicadores sobre la versión final.
- [ ] **Step 2: Write `informe.md`** con las secciones: caso y alcance; ficha del entorno y de versiones (línea base y final); inventario de flujos con riesgo y prioridad; diagrama actualizado del recorrido de las solicitudes (Mermaid, desde el diagrama de la Unidad 2 más los eventos de log); componentes reales, sandbox y dobles de prueba; criterios y protocolos; estrategia incremental y bitácora; resultados por corrida con evolución desde la línea base; incidencias y correcciones; indicadores (con definiciones y conteos de pruebas distintas y repeticiones por separado); matriz de conclusiones (requisito o flujo, afirmación, criterio, ejecuciones y evidencias, resultado, límite de validez, riesgo pendiente, próxima acción, con cada conclusión como demostrada, parcialmente demostrada o no demostrada); amenazas a la validez (un solo desarrollador que implementó y probó, datos sintéticos, emulación móvil, pasarela y correo simulados, entorno local); decisión de analítica y gRPC; limitaciones. Sin afirmaciones universales.
- [ ] **Step 3: Write `responsive-manual.md`** (protocolo manual en el navegador real para escritorio y móvil, con pasos, criterio y lugar para anotar resultados), **`defensa.md`** (guion con la cadena probatoria de al menos tres conclusiones: qué prueba, qué ejecución, qué evidencias y cómo se muestran) e incluir en el informe el procedimiento de restauración y de reproducción paso a paso.
- [ ] **Step 4: PDF**: comprobar `python -c "import markdown"`; si falta, **pedir permiso** antes de `pip install markdown`; generar HTML y `page.pdf` con Playwright a `docs/unidad3/informe.pdf`; revisar las tablas y las imágenes a mano.
- [ ] **Step 5: Commit** `U3: informe, matrices y documentos de apoyo`.

### Task 14: README, versión final y entrega

**Files:** Modify `README.md`.

- [ ] **Step 1: Add** al README una sección corta "Unidad 3: expediente de validación" con enlaces a `docs/unidad3/` y los comandos de reproducción (`docker compose up -d`, `python pruebas/u3/ejecutar.py --run RUN01`) y la restauración (`docker compose down -v`).
- [ ] **Step 2: Verify**: `python -m pytest pruebas/u3/tests -q` pasa; `escanear_carpeta(Path("docs/unidad3"))` devuelve vacío; los enlaces del informe existen; el commit de las ejecuciones coincide con el que dice el informe.
- [ ] **Step 3: Tag**: `git tag -a u3-final -m "Versión final evaluada en la Unidad 3"` sobre el commit de la versión final y `git push origin unidad-3 u3-final` (si los permisos no permiten empujar la etiqueta, dejarla local e informar).
- [ ] **Step 4: Regenerar el zip** del proyecto con `git archive` (sin `.env`, `node_modules` ni `.git`) y avisar al estudiante que abra el PR de `unidad-3` a `main` para fusionarlo.

---

## Self-review (spec coverage)

- Metas del diseño: arnés (Tareas 1 a 6), tres recorridos con éxito, rechazo y límite o recuperación (7 a 9), dos corridas finales y línea base (12), escritorio y móvil (P02, P13, `Contexto.pagina`), verificación independiente en MongoDB (4, 7 a 9).
- Entregables de la pauta: aplicación integrada (código existente + 14), informe (13), matriz (11, 13), paquete de evidencias con índice (2, 11), pruebas y reproducción (6, 13, 14), bitácora y contribuciones (11, 13).
- Incidencias, indicadores y conclusiones: 1, 12, 13. Contratos: 10. Regresión: 9. Protocolo antes de ejecutar: 3. Git y versiones: 12, 14. PDF y permiso de instalación: 13.
- Fuera de alcance, sin tarea: rendimiento, dispositivos físicos, proveedor de pago real, analítica y gRPC nuevos.
