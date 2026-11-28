Se distinguen cuatro tipos de registro (detalle completo en `incidencias.md`):

| Tipo | Cantidad | Qué son |
|---|---|---|
| Incidencias del sistema (INC) | 3, todas anteriores a las corridas oficiales | INC-01 captura «Entregado» duplicada en la galería de pantallas (corregida en la Unidad 2, `03594d1`); INC-02 el aviso de producto agregado no enlazaba al carrito (corregida en `ce243f3`, la línea base, y validada por P01 y P02 en RUN00-base, RUN01 y RUN02); INC-03 Vault vuelve sellado tras reiniciar el equipo (abierta, con mitigación operativa documentada) |
| Cambios de criterio (CC) | 2, hechos en los ensayos y antes de toda corrida oficial | CC-01 (CA15): el criterio esperaba 403 para un cliente que pide la cola de cocina, pero el servicio devuelve solo sus propios pedidos, que es el diseño y cumple R15; CC-02 (CA14): se precisó el formato del actor en el historial |
| Cambios de criterio (CC), tercero | CC-03 (CA08), tras la revisión final | La línea `PERMISO` del log no distingue una denegación de una operación permitida; el criterio ahora exige también la respuesta 404 (más estricto) |
| Hallazgos de la revisión final (RV) | 7, corregidos | Debilidades del expediente (no del sistema) que obligaron a repetir las corridas oficiales; ver la sección 4 de `incidencias.md` |
| Hallazgos de los ensayos (HE) | 6 | Errores de las propias pruebas (por ejemplo, esperar que bajara el stock de una salsa que no lleva control de stock) o del ejecutor (codificación de la consola de Windows). No son defectos del sistema |

**Las corridas oficiales no abrieron incidencias del sistema nuevas**: todas las pruebas y todos los controles aprobaron en las dos series. Las corridas sí se repitieron una vez, no por un fallo del sistema sino por las correcciones al arnés que pidió la revisión final. La búsqueda de defectos se acredita por escenarios: de las 16 pruebas, 5 son de éxito, 6 de rechazo (precio o firma alterados, falta de stock, pedido ajeno, sin sesión, sesión perdida, roles sin permiso), 2 de límite (idempotencia y límites de GraphQL) y 3 de recuperación (anular un pedido pagado, pagos caído y Vault desconectado); además de los 27 controles de regresión de la Unidad 2 en cada corrida.

**Corrección con validación posterior (para la defensa).** La corrección que se puede explicar de punta a punta es INC-02: el síntoma (el aviso al agregar un bowl no ofrecía ir al carrito), la causa (el aviso no tenía un enlace de acción), el cambio (`ce243f3`) y la validación posterior: P01 y P02 hacen clic en ese enlace para continuar, de modo que si volviera a faltar la prueba fallaría. La otra corrección, CC-01, es un cambio de criterio y no de código, y por eso se documenta como tal y no como una corrección del sistema.

**Riesgo pendiente.** INC-03 sigue abierta: tras reiniciar el equipo hay que ejecutar `docker compose up -d` para desbloquear Vault. P16 prueba la caída y la recuperación de Vault con el contenedor vivo, no el reinicio con pérdida de estado.
