# Protocolo manual de interfaz responsiva (R19)

Complementa las pruebas automáticas. Las corridas automáticas usan **emulación** de móvil en Chromium (390×812, escala 2, táctil; declarado así en cada registro): comprueban datos, estados y desborde horizontal, pero no sustituyen el uso en un teléfono real. Este protocolo se hace a mano, en el navegador real, y deja sus propios resultados anotados.

## Preparación

1. Sistema levantado con `docker compose up -d`, todo en `ok` en `https://localhost:8080/api/salud`.
2. **Escritorio:** Chrome o Edge a pantalla completa (ancho ≥ 1280 px), abierto en `https://localhost:8080`.
3. **Móvil:** dos variantes, se anota cuál se usó.
   - *Teléfono real* en la misma red, abriendo `https://<IP del equipo>:8080` y aceptando la advertencia del certificado de prueba (el certificado lo firma una CA local, no pública).
   - *Emulación del navegador* (DevTools, barra de dispositivos, iPhone 12 o equivalente de ~390 px), recargando la página después de elegir el dispositivo.
4. Cuenta de demostración de cliente (documentada en el README; datos ficticios).

## Pantallas y criterio

Para cada pantalla se mira en escritorio y en móvil. **Criterio común (CM):**

- (a) no hay desplazamiento horizontal de la página;
- (b) el texto se lee sin ampliar y nada queda cortado u oculto detrás de otro elemento;
- (c) cada botón o enlace se puede tocar sin acertar a otro (área táctil cómoda);
- (d) los mensajes de error y de éxito se ven completos;
- (e) la acción principal de la pantalla se puede completar.

| # | Pantalla | Ruta | Acción a completar | Qué mirar además |
|---|---|---|---|---|
| 1 | Menú | `#/menu` | Abrir un producto | Las tarjetas no se superponen; la etiqueta «Agotado hoy» se ve |
| 2 | Arma tu bowl | `#/arma-tu-bowl` | Elegir base, proteína, salsa y dos toppings | El resumen con el precio sigue visible; las opciones agotadas se distinguen |
| 3 | Promociones | `#/promo` | Armar una promoción y agregarla | Se entiende qué falta elegir |
| 4 | Carrito | `#/carrito` | Cambiar cantidad y continuar al pago | Los botones − y + se tocan sin error |
| 5 | Confirmar pedido | `#/checkout` | Elegir retiro y confirmar | El mensaje de «sin stock» se lee completo (se puede provocar con el protocolo P04) |
| 6 | Pago | `#/pago/<pedido>` | Ir a la pasarela | El botón «Pagar» es visible sin desplazarse mucho |
| 7 | Pasarela simulada | `https://localhost:9000/pagar/…` | Aprobar el pago | Es una página aparte: se revisa que no desborde |
| 8 | Pedido | `#/orden/<pedido>` | Ver estado y pagos; anular si corresponde | La línea de tiempo no se corta; el diálogo de anulación cabe en pantalla |
| 9 | Mis pedidos | `#/mis-pedidos` | Abrir un pedido | La lista se lee en una columna |
| 10 | Ingreso y registro | `#/ingresar`, `#/registro` | Ingresar; ver un error de validación | Los errores aparecen junto al campo |
| 11 | Cocina y despacho (escritorio) | `#/admin/cocina`, `#/admin/despacho` | Aceptar y despachar un pedido | Solo escritorio: es herramienta de puesto de trabajo |

## Hoja de resultados

Se completa una fila por pantalla y dispositivo. Valores: **C** cumple, **N** no cumple (se anota qué literal del criterio falla), **—** no se pudo probar.

- Fecha y hora: ____________  Persona que ejecuta: Kevin Muñoz
- Versión probada (commit y etiqueta): ____________
- Escritorio: navegador y versión ____________  tamaño de ventana ____________
- Móvil: ☐ teléfono real (modelo y navegador: ____________)  ☐ emulación (dispositivo: ____________)

| # | Pantalla | Escritorio | Móvil | Observaciones (qué literal falla, captura asociada) |
|---|---|---|---|---|
| 1 | Menú | | | |
| 2 | Arma tu bowl | | | |
| 3 | Promociones | | | |
| 4 | Carrito | | | |
| 5 | Confirmar pedido | | | |
| 6 | Pago | | | |
| 7 | Pasarela simulada | | | |
| 8 | Pedido | | | |
| 9 | Mis pedidos | | | |
| 10 | Ingreso y registro | | | |
| 11 | Cocina y despacho | | n/a | |

Las capturas que respalden un resultado se guardan en `docs/unidad3/evidencias/manual/` con el nombre `M-<pantalla>-<escritorio|movil>.png` y se agregan al índice de evidencias.

## Cómo se usa en las conclusiones

Un resultado de este protocolo **no** se mezcla con los indicadores de las corridas automáticas. Sirve para sostener o limitar la conclusión sobre R19: si no se ejecuta en un teléfono real, la conclusión queda como «parcialmente demostrada» y el informe lo dice en sus límites.
