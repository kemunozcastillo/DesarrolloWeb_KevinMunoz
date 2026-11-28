# Diseño: expediente de integración y validación (Unidad 3)

Fecha: 2026-11-28. Estado: borrador para aprobación.

## Intención y por qué

La Evaluación 3 pide demostrar que el frontend responsivo y el backend seguro de Poke Fresh (caso 24) funcionan integrados, y **sostener cada conclusión con evidencias**. El producto evaluado es la aplicación integrada y un **expediente verificable** de su validación. El 80 % del puntaje es proceso, evidencias, análisis y reproducibilidad; el 20 %, la integración funcional. Un sistema que funciona pero no tiene trazabilidad no recibe los puntos de proceso, y un fallo documentado con honestidad no da los puntos de funcionalidad.

Regla central de la pauta: toda afirmación sigue la cadena **requisito → criterio de aceptación → prueba → ejecución → evidencia → conclusión**.

Entrega y defensa: hay más de 20 horas hasta la entrega (la fecha y la duración de la defensa las comunica el docente). El equipo es una sola persona, Kevin Muñoz.

## La pauta, resumida

Fuente: `Evaluacion 3-1 (1).pdf` (Descargas del estudiante; no está en el repositorio). La fecha, el medio de entrega y la duración de la defensa los comunica el docente; no cambian lo que se construye.

- **Etapas:** 1 línea base y alcance (ficha del entorno, inventario de flujos con riesgo, diagrama del recorrido de solicitudes, limitaciones iniciales, entorno reproducible con restauración); 2 criterios y protocolos (una ficha por prueba, con escenarios de éxito, rechazo o fallo, y límite o recuperación; verificación independiente de la pantalla); 3 integración incremental (bitácora de integración, contratos, regresión antes de continuar); 4 ejecución y evidencias (ID por ejecución, fecha con zona horaria, ejecutor, entorno, navegador y viewport; resultado observado antes de interpretarlo; dos ejecuciones independientes; escritorio y móvil); 5 corrección y nueva validación (registro de incidencias); 6 análisis y conclusiones (cuatro indicadores, matriz de conclusiones, amenazas a la validez); 7 entrega y defensa.
- **Seis entregables:** aplicación integrada; informe; matriz de trazabilidad (puede ser un anexo editable); paquete de evidencias con índice; pruebas y reproducción (scripts y protocolo manual responsive); bitácora y contribuciones.
- **Rúbrica (100 puntos):** integración funcional 20; plan y trazabilidad 15; calidad de las evidencias 20; ejecución sistemática 15; corrección y aprendizaje 10; análisis y conclusiones 15; reproducibilidad y defensa 5. Los niveles multiplican el puntaje por 1,00, 0,75, 0,50, 0,25 o 0.
- **Reglas de valoración:** documentar un fallo con honestidad no da los puntos de funcionalidad; una dependencia simulada no acredita integración real; las pruebas bloqueadas o no ejecutadas no respaldan afirmaciones de logro; la ausencia justificada de analítica o gRPC no reduce la nota por sí sola.
- **Guion de la defensa:** identificar versión y entorno; ejecutar un flujo crítico elegido por el docente con sus evidencias en servicios y datos; ejecutar un rechazo o fallo controlado; reconstruir la cadena de una conclusión; explicar una corrección con su validación posterior (o los controles si no hubo incidencias); explicar aportes.

## Metas, no-metas y anti-metas

**Metas**
- Un arnés automático que ejecuta recorridos de extremo a extremo desde el frontend, registra cada corrida y deja evidencias numeradas que unen pantalla, solicitud, log del backend y base de datos mediante el `X-Request-Id`.
- Todo el expediente que pide la pauta: ficha del entorno, inventario de flujos con riesgo, protocolos, bitácora de integración, registro de ejecuciones, paquete de evidencias, registro de incidencias, indicadores, matriz de conclusiones y de trazabilidad, protocolo manual responsive y guion de defensa.
- Tres recorridos críticos con escenarios de éxito, rechazo y límite o recuperación; dos ejecuciones independientes desde un estado inicial controlado; escritorio y móvil.

**No-metas**
- No se evalúa rendimiento: la prueba de carga de la Unidad 2 se cita solo como contexto y no entra en las conclusiones.
- No se prueba con dispositivos físicos ni con el proveedor de pago real.
- No se agrega analítica ni gRPC: se mantiene la decisión de la Unidad 2 (ADR 0001), con su fundamento actualizado.

**Anti-metas** (lo que sería un fracaso aunque "funcione")
- Un arnés que aprueba por construcción (la captura 09 de la Unidad 2 salía duplicada por un bug del script de pantallas).
- Mezclar ejecuciones de versiones distintas como una sola muestra, o borrar corridas fallidas.
- Conclusiones universales ("seguro", "sin errores", "listo para producción").
- Contraseñas, tokens o cookies en capturas, logs o exportaciones de red.
- Inventar incidencias: solo se registran las reales.

## Restricciones

- Windows 11, Docker Desktop, Python 3.14 con Playwright y httpx ya instalados; el sistema corre con `docker compose`.
- Datos ficticios; no se versionan secretos. El expediente no puede contener cookies ni tokens.
- Los cambios hechos durante la defensa se consideran una nueva versión y no alteran los resultados entregados.
- La pasarela de pago y el correo son dobles de prueba declarados: los resultados con ellos se limitan al contrato simulado.

## Enfoques considerados

- **A. Arnés automático nuevo (elegido).** Fichas de prueba como datos; corre, restaura el estado, captura y calcula los indicadores. Más código, pero repetible y creíble. Riesgo: que el arnés mienta; se mitiga con verificación independiente en MongoDB y con más de una fuente por afirmación.
- **B. Envolver `casos.py` y `pantallas.py` con IDs.** Más rápido, pero esas pruebas no unen pantalla, API y base de datos en una misma corrida.
- **C. Protocolo manual con videos.** Menor esfuerzo, pero la pauta dice que un video apoya y no sustituye, y no permite repetir ni calcular indicadores.

## Diseño

### Identificadores
R (requisito), F (flujo), CA (criterio de aceptación), P (prueba), RUN (ejecución), E (evidencia), INC (incidencia). Los requisitos y servicios de la Unidad 2 se conservan: R1 a R14 del caso (escritos R01 a R14) y S01 a S44. Se agregan requisitos transversales: R15 acceso protegido y propiedad del recurso, R16 integridad de precios y pagos, R17 comportamiento ante dependencia caída, R18 agregación GraphQL con permisos y límites, R19 interfaz responsiva.

### Línea base y versión final
- **Línea base:** el commit `ce243f3` (rama `logs-de-seguridad`), estado al comenzar la Unidad 3, con sus problemas conocidos (inventario en el expediente).
- **Versión final:** un commit identificado (y una etiqueta Git) en `main`, sobre el que se ejecutan las corridas finales. Si el arnés encuentra fallos, se corrigen, se genera una versión nueva y se repiten las pruebas afectadas; los resultados de la línea base se conservan.

### Estructura de archivos
```
docs/unidad3/
  informe.md              informe (con PDF generado); incluye ficha del entorno,
                          inventario de flujos con riesgo, indicadores, matriz de
                          conclusiones y amenazas a la validez
  trazabilidad.csv        matriz editable (también tabla en el informe)
  incidencias.md          registro de incidencias
  protocolos/             una ficha por prueba (generadas desde los datos)
  bitacora.md             incrementos, incidencias, cambios y aportes
  evidencias/RUNxx/       evidencias numeradas (E001, E002, ...) y el registro de
                          esa corrida (registro.json y registro.md)
  registro-ejecuciones.md consolidado de todas las corridas (lo genera el arnés)
  indice-evidencias.md    IDs, rutas y qué prueba cada una
  responsive-manual.md    protocolo manual de interfaz responsiva
  defensa.md              guion de defensa y cadena probatoria por conclusión
pruebas/u3/               el arnés (ejecutar.py, fichas, recolectores, indicadores)
```

### Ficha de prueba (campos)
Identificación (P, flujo, requisito, criterio); precondiciones (versión, cuenta y rol, estado de datos, dependencias); procedimiento (pasos, entradas, preparación de fallos); resultado esperado (interfaz, contrato, autorización, efecto en datos); verificación (evidencias y cómo se vinculan); restauración.

### Arnés
Un comando ejecuta una corrida: `python pruebas/u3/ejecutar.py --run RUN01`.
1. **Estado inicial controlado:** `docker compose down -v` y `up -d`, espera a que todo esté sano, registra el commit, la fecha con zona horaria, el navegador y el viewport.
2. **Ejecución por prueba** con Playwright (Chromium; escritorio 1280×900 y móvil emulado 390×812, declarado como emulación) y llamadas httpx cuando la prueba lo exige (por ejemplo, alterar un precio, o consultar con otra cuenta).
3. **Recolección por prueba**, vinculada por el `X-Request-Id`: captura de pantalla; solicitudes y respuestas observadas con una lista permitida de cabeceras (nunca cookies, `Authorization` ni `Set-Cookie`); logs de cada contenedor de esa petición (reutiliza la lógica de `seguir_peticion.py`); y **verificación independiente en MongoDB** con `mongosh` dentro del contenedor.
4. **Resultado observado registrado antes de interpretarlo**, y estado final: aprobada, fallida, bloqueada o no ejecutada (con motivo). Los casos de rechazo previstos cuentan como aprobados cuando el sistema rechaza correctamente.
5. **Restauración** entre pruebas cuando una prueba cambia datos que otra necesita.
6. **Registro** `registro-ejecuciones.json` y `.md` con todas las corridas, incluidas las fallidas y las intermitentes.

### Recorridos críticos y escenarios (pruebas distintas)
- **J1 Compra completa** (inventory, orders, clients, payments; cambio persistente): P01 éxito en escritorio; P02 éxito en móvil; P03 rechazo por precio o monto alterado y notificación sin firma; P04 rechazo por falta de stock (con restauración); P05 límite: doble envío y notificación repetida (idempotencia); P06 recuperación: anular un pedido pagado devuelve el pago y el stock.
- **J2 Consultar un pedido** (lectura y acceso protegido, agregación GraphQL): P07 pedido propio (interfaz, API, GraphQL y base de datos coinciden; sigue ahí en una sesión nueva); P08 pedido ajeno (404 y GraphQL `null`); P09 sin sesión; P10 sesión expirada (se reinicia el Auth Service, que guarda las sesiones en memoria, y se observa el mensaje y la redirección); P11 límite: consulta GraphQL que excede costo o paginación; P12 dependencia caída: se detiene `pagos` y la agregación devuelve un error parcial y no datos falsos completos; recuperación al reiniciar; P13 éxito en móvil.
- **J3 Cocina y despacho** (permisos y estados): P14 flujo completo con los roles correctos y actor en el historial; P15 rechazo por rol sin permiso (cocina despacha, despacho acepta, cliente al panel); P16 Vault inaccesible: respuesta controlada 503 y recuperación al reconectarlo.

### Regresión, contratos e inventario de flujos
- **Regresión:** antes de dar por buena una versión se ejecutan las 86 pruebas unitarias y los 23 casos de `casos.py --docker`. Cada caso se identifica como control de regresión (C01…) y se informa por separado de las pruebas P.
- **Contratos frontend–backend:** un verificador compara las llamadas que hace el JavaScript del frontend con la matriz de rutas del gateway (ruta, verbo) y, durante las corridas, comprueba en cada respuesta observada los campos y tipos que la pantalla necesita. Las diferencias se registran como incidencias o como decisiones de contrato.
- **Inventario de flujos:** F01 a F18 a partir de las pantallas de la Unidad 2 (catálogo, registro y verificación, ingreso, mis datos, armar y carrito, crear pedido, pago, seguimiento, mis pedidos, boleta, anular, cocina, despacho, caja y reportes, productos, clientes, usuarios, salida), con riesgo y prioridad. Los no críticos se cubren con los controles de regresión y las pantallas, no con las pruebas profundas.

### Incidencias
Registro con ID, ejecución y evidencia de origen, impacto, causa (confirmada o hipótesis), corrección, versión, nueva ejecución, resultado de regresión y estado final. Se incluyen las incidencias reales ya ocurridas, con su commit: captura "Entregado" duplicada, Vault sellado al reiniciar (servicios en bucle de reinicio) y la falta de enlace al carrito después de agregar un producto; más las que descubra el arnés. Si el arnés no halla nada nuevo, se acredita la búsqueda por escenarios de rechazo, fallo controlado y regresión.

### Indicadores (se calculan desde el registro)
- Cobertura del diseño = requisitos con criterios y pruebas definidos / requisitos en alcance.
- Ejecución del plan = pruebas distintas aprobadas o fallidas / pruebas distintas planificadas (bloqueadas y no ejecutadas, aparte).
- Aprobación observada = pruebas distintas aprobadas / pruebas distintas ejecutadas.
- Logro demostrado = requisitos con criterios cumplidos con evidencia suficiente / requisitos en alcance (un requisito parcial no cuenta).
Pruebas distintas y repeticiones se cuentan por separado. La regla para consolidar repeticiones o resultados intermitentes se fija antes de ejecutar.

### Informe y entregables
El informe sigue las etapas de la pauta: caso y alcance, línea base, criterios y protocolos, integración incremental, resultados y evidencias, incidencias y correcciones, indicadores, conclusiones por flujo y global, amenazas a la validez (un solo desarrollador que también prueba, datos sintéticos, emulación móvil, dobles de prueba, entorno local), y las decisiones sobre analítica y gRPC. Además: matriz de trazabilidad (requisito, flujo, pantalla, rol, servicio o integración, criterio, prueba, ejecución, evidencia, conclusión), paquete de evidencias con índice, scripts y protocolo de reproducción, bitácora (reconstruida desde el historial de Git, con fechas y commits), y guion de defensa. Las conclusiones se clasifican en demostradas, parcialmente demostradas o no demostradas, con el límite de validez y el riesgo pendiente.

El README del repositorio apunta al expediente y explica cómo reproducir las pruebas.

## Versiones y Git

- Se trabaja en una rama nueva `unidad-3`, creada desde `logs-de-seguridad` (que aún no está en `main`). El arnés y los documentos se confirman ahí.
- La **línea base** (`ce243f3`) se ejecuta desde un `git worktree` de ese commit con el mismo arnés, que recibe la carpeta del sistema bajo prueba (`--sistema`). Se corre aparte y en secuencia, deteniendo antes el otro despliegue (los puertos 8080 y 9000 son fijos).
- La **versión final** es un commit identificado de la rama `unidad-3` con una etiqueta anotada `u3-final`. Quien fusiona a `main` es el estudiante (así se hizo en la Unidad 2); no se fusiona ni se reescribe historial desde el arnés. La etiqueta se empuja a `origin` solo si los permisos lo permiten; si no, se deja local y se informa.
- Si el arnés no encuentra nada que corregir, línea base y versión final tienen **el mismo código**: se declara tal cual, las corridas se cuentan como repeticiones de una misma versión y no como evolución, y la evolución respecto de la línea base se explica con el historial de cambios anteriores (incidencias reales ya corregidas).

## Política si un escenario encuentra un comportamiento que no existe

Se verificó en el código que los comportamientos que suponen los escenarios existen: anular un pedido pagado devuelve pago y stock (prueba unitaria y caso 10.6), los límites de GraphQL (caso 8.2), el error parcial de GraphQL cuando pagos falla (la pantalla del pedido muestra "No pudimos consultar los pagos en este momento"), el 503 con Vault inaccesible (caso 10.7) y el manejo de sesión perdida en el frontend (`alPerderSesion`). Si aun así un escenario falla porque falta una conducta:
1. Se registra primero como incidencia, con su evidencia de origen, sin tocar el criterio.
2. Se corrige solo si el arreglo es pequeño (del orden de una o dos horas) y pertenece a la integración; en total no más de unas 6 de las 20 horas. Después se repiten la prueba y sus controles de regresión.
3. Si no se corrige, la conclusión queda como parcialmente demostrada o no demostrada, con el riesgo pendiente. El criterio de aceptación nunca se cambia para transformar un fallo en aprobación; si se cambia por un error del propio criterio, se documenta el motivo y se repiten las pruebas afectadas.

## Decisiones que tomé yo (se pueden cambiar)
- El expediente vive en `docs/unidad3/` y el README solo lo enlaza.
- El arnés es Python con Playwright, httpx, `docker compose` y `mongosh` dentro del contenedor de Mongo.
- Estado inicial controlado = `down -v` y `up -d` (sin reconstruir imágenes), por ser simple y creíble aunque lento (unos 2 a 3 minutos por reinicio).
- Se fijan al menos dos corridas finales independientes (RUN01 y RUN02) más la corrida de la línea base; el número exacto de corridas adicionales lo decide el constructor según el tiempo.
- El informe se entrega en Markdown y en PDF.
- La rama de trabajo es `unidad-3`, con la etiqueta `u3-final`; el estudiante fusiona a `main`.
- La línea base se ejecuta desde un `git worktree` del commit `ce243f3`.
- Tope de unas 6 horas de cambios al código de la aplicación, con la política de incidencias descrita arriba.

## Queda al constructor
- Formato exacto de las fichas y del registro de ejecuciones, y la estructura interna del arnés.
- Cómo generar el PDF (el conversor Markdown a LaTeX de la Unidad 2 ya no existe; puede usarse impresión a PDF desde Chromium o reescribir el conversor). Antes de instalar cualquier paquete nuevo hay que pedir permiso.
- Los valores concretos de las pruebas (datos ficticios, importes, cuentas) y los textos de cada criterio de aceptación.
- La regla de consolidación de repeticiones, siempre que se fije antes de ejecutar.
