# Bitácora de cambios

Generada del historial de git (`pruebas/u3/informes.py`). Las dos últimas columnas se completan a mano cuando el cambio altera un contrato.

| Fecha | Commit | Mensaje | Componentes y archivos | Diferencia de contrato | Siguiente acción |
|---|---|---|---|---|---|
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
