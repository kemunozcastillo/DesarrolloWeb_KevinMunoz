# Bitácora de cambios

Generada del historial de git (`pruebas/u3/informes.py`). Las dos últimas columnas se completan a mano cuando el cambio altera un contrato.

| Fecha | Commit | Mensaje | Componentes y archivos | Diferencia de contrato | Siguiente acción |
|---|---|---|---|---|---|
| 2026-11-08T17:54+01:00 | `8093c59` | Merge pull request #12 from kemunozcastillo/Evaluacion-2 |  |  |  |
| 2026-11-09T00:53+01:00 | `98ce030` | Merge pull request #13 from kemunozcastillo/tls |  |  |  |
| 2026-11-10T00:21+01:00 | `9067e2c` | Merge pull request #14 from kemunozcastillo/tls |  |  |  |
| 2026-11-28T09:56-03:00 | `7265c7f` | U3: diseño y plan | **raíz**: .gitignore<br>**docs**: 2026-11-28-expediente-u3.md, 2026-11-28-expediente-u3-design.md |  |  |
| 2026-11-28T09:56-03:00 | `67a8ce8` | U3: núcleo e indicadores con consolidación de repeticiones | **pruebas**: __init__.py, indicadores.py, nucleo.py, __init__.py (+1 más) |  |  |
| 2026-11-28T09:57-03:00 | `23fe1dd` | U3: almacén de evidencias con sanitizador | **pruebas**: evidencias.py, test_evidencias.py |  |  |
| 2026-11-28T09:58-03:00 | `7b36f0d` | U3: protocolo v1 (criterios y fichas, antes de ejecutar) | **docs**: P01.md, P02.md, P03.md, P04.md (+13 más)<br>**pruebas**: fichas.py, test_fichas.py |  |  |
| 2026-11-28T10:01-03:00 | `ef29c21` | U3: recolectores de red, logs y MongoDB | **pruebas**: recolectores.py, test_recolectores.py |  |  |
| 2026-11-28T10:03-03:00 | `9944e62` | U3: entorno reproducible y gestores de fallo con restauración | **pruebas**: entorno.py, test_entorno.py |  |  |
| 2026-11-28T10:05-03:00 | `5422155` | U3: contexto y ejecutor con registro por corrida | **pruebas**: contexto.py, ejecutar.py, entorno.py, test_ejecutar.py |  |  |
| 2026-11-28T10:13-03:00 | `a7d6625` | U3: recorrido J1 (compra) con verificación en MongoDB | **pruebas**: auxiliares.py, contexto.py, j1_compra.py, recolectores.py (+1 más) |  |  |
| 2026-11-28T10:18-03:00 | `ebc873e` | U3: recorrido J2 (consulta, permisos y GraphQL) | **pruebas**: fichas.py, j2_consulta.py, test_fichas.py |  |  |
| 2026-11-28T10:22-03:00 | `a643741` | U3: recorrido J3 y controles de regresión | **pruebas**: ejecutar.py, j1_compra.py, j3_cocina.py, regresion.py (+2 más) |  |  |
| 2026-11-28T10:25-03:00 | `1125370` | U3: verificador de contratos frontend y gateway | **docs**: contratos.md<br>**pruebas**: contratos.py, fichas.py, regresion.py, test_contratos.py (+1 más) |  |  |
| 2026-11-28T10:27-03:00 | `52a55c1` | U3: generadores del expediente | **pruebas**: fichas.py, informes.py, test_fichas.py, test_informes.py |  |  |
| 2026-11-28T10:31-03:00 | `42ca1c8` | U3: protocolo v2 (CA14 y CA15 corregidos antes de las corridas oficiales) y constructor del expediente | **docs**: P14.md, P15.md, README.md, responsive-manual.md<br>**pruebas**: construir.py, fichas.py, j1_compra.py, j3_cocina.py (+1 más) |  |  |
| 2026-11-28T10:33-03:00 | `6e37173` | U3: plantilla del informe y partes escritas a mano en el constructor | **docs**: informe.plantilla.md<br>**pruebas**: construir.py |  |  |
| 2026-11-28T10:39-03:00 | `ee83c8a` | U3: corrida de línea base RUN00-base (ce243f3) e incidencias | **docs**: E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png, E004-P01-captura-3-checkout.png (+133 más) |  |  |
| 2026-11-28T10:44-03:00 | `c21ee6a` | U3: corrida RUN01 de la versión final | **docs**: E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png, E004-P01-captura-3-checkout.png (+131 más) |  |  |
| 2026-11-28T10:50-03:00 | `1aee0cb` | U3: corrida RUN02 de la versión final, diagrama SVG y conversor a PDF | **docs**: diagrama-solicitudes.svg, E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png (+133 más)<br>**pruebas**: md_a_html.py, md_a_pdf.py, test_md_a_html.py |  |  |
| 2026-11-28T10:55-03:00 | `2585f68` | U3: informe, matrices y documentos de apoyo | **docs**: bitacora.md, defensa.md, diagrama-solicitudes.svg, indice-evidencias.md (+7 más)<br>**pruebas**: construir.py, informes.py, md_a_pdf.py, test_construir.py |  |  |
| 2026-11-28T10:55-03:00 | `3cd41ef` | U3: README con el expediente y la forma de reproducirlo; aclaración sobre qué cambió tras RUN02 | **raíz**: README.md<br>**docs**: bitacora.md, informe.md, informe.pdf, resultados.md |  |  |
| 2026-11-28T11:09-03:00 | `4373305` | U3: correcciones de la revisión final (indicador, restauración, comprobaciones), CA08 v2 y archivo de la serie 1 | **docs**: defensa.md, LEEME.md, E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png (+407 más)<br>**pruebas**: construir.py, ejecutar.py, entorno.py, fichas.py (+8 más) |  |  |
| 2026-11-28T11:15-03:00 | `a8085ff` | U3: serie 2, línea base RUN00-base (ce243f3) | **docs**: E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png, E004-P01-captura-3-checkout.png (+134 más) |  |  |
| 2026-11-28T11:21-03:00 | `4b95546` | U3: serie 2, RUN01 de la versión final | **docs**: E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png, E004-P01-captura-3-checkout.png (+134 más) |  |  |
| 2026-11-28T11:27-03:00 | `8731204` | U3: serie 2, RUN02 de la versión final | **docs**: E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png, E004-P01-captura-3-checkout.png (+134 más) |  |  |
| 2026-11-28T11:27-03:00 | `8bcd47e` | U3: documentos regenerados con la serie 2 y el indicador corregido | **docs**: bitacora.md, defensa.md, indice-evidencias.md, informe.md (+5 más) |  |  |
| 2026-11-28T16:12+01:00 | `811c48d` | Merge pull request #15 from kemunozcastillo/unidad-3 |  |  |  |
| 2026-12-07T21:16-03:00 | `01a7ca6` | Mejora: verificación antes/después de C5 y C8 y captura del estado inicial | **docs**: antes.json, antes.md<br>**pruebas**: verificar.py |  |  |
| 2026-12-07T21:19-03:00 | `1fd92fc` | C8: el despacho se decide por la distancia real al local (3 km), no por la comuna | **frontend**: formularios.js, geografia.js, checkout.js, paginas.js<br>**gateway**: rutas.js<br>**servicios/clientes**: ficha.py, geografia.py, main.py<br>**servicios/pedidos**: main.py<br>**servicios/scripts**: semilla.py<br>**servicios/tests**: test_geografia.py, test_pedidos_y_pagos.py |  |  |
| 2026-12-07T21:30-03:00 | `30d3471` | C5: mínimo privilegio en montajes y broker ActiveMQ autenticado | **activemq**: activemq.xml<br>**raíz**: docker-compose.yml<br>**docs**: despues.json, despues.md<br>**pruebas**: verificar.py<br>**servicios/comun**: config.py<br>**servicios/notificador**: main.py<br>**servicios/pedidos**: eventos.py<br>**servicios/tests**: test_broker_credenciales.py, test_notificador_credenciales.py<br>**tls**: generar.sh<br>**vault**: iniciar.js, notificador.hcl, pedidos.hcl |  |  |
| 2026-12-07T21:33-03:00 | `615fef0` | Mejora: matriz de mejoras, guion del video y README de la recuperación | **raíz**: README.md<br>**docs**: guion-video.md, matriz-mejoras.md, matriz-mejoras.pdf<br>**pruebas**: md_a_pdf.py |  |  |
| 2026-12-08T03:08+01:00 | `3cde405` | Merge pull request #16 from kemunozcastillo/mejora-backend |  |  |  |
| 2026-12-08T00:49-03:00 | `cfaab9c` | U3: protocolo v3 (P17 despacho por distancia, P18 mínimo privilegio, R20), escrito antes de ejecutar | **docs**: P17.md, P18.md, README.md<br>**pruebas**: construir.py, fichas.py, test_fichas.py |  |  |
| 2026-12-08T00:51-03:00 | `2d1a522` | U3: pruebas P17 y P18 en el arnés y archivo de la serie sin mejoras | **docs**: LEEME.md, E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png (+411 más)<br>**pruebas**: ejecutar.py, j1_compra.py, j4_aislamiento.py |  |  |
| 2026-12-08T00:57-03:00 | `e9b22b8` | U3: serie final, línea base RUN00-base (ce243f3) con P17 y P18 | **docs**: E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png, E004-P01-captura-3-checkout.png (+152 más) |  |  |
| 2026-12-08T01:03-03:00 | `6956cb5` | U3: serie final, RUN01 de la versión final | **docs**: E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png, E004-P01-captura-3-checkout.png (+152 más) |  |  |
| 2026-12-08T01:10-03:00 | `79cfc83` | U3: serie final, RUN02 de la versión final | **docs**: E001-P01-mongo-stock-antes.json, E002-P01-captura-1-bowl-armado.png, E003-P01-captura-2-carrito.png, E004-P01-captura-3-checkout.png (+152 más) |  |  |
