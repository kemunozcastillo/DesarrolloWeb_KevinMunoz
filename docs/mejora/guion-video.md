# Guion del video de mejora (10 a 15 minutos)

Sigue la estructura de la rúbrica de recuperación. Los minutos son orientativos; la columna «Minuto» de `matriz-mejoras.md` se ajusta con lo que salga al grabar.

**Qué NO mostrar en pantalla:** el contenido de tokens, claves privadas, `credenciales.properties` ni `.env`. Todos los comandos de abajo muestran solo **nombres de archivos** y resultados; ninguno imprime un secreto. Si algo se imprime por error, cortar y repetir esa parte.

## Antes de grabar (5 minutos)

1. Dos terminales en la carpeta del proyecto y el navegador con https://localhost:8080 (aceptar la advertencia del certificado de prueba).
2. Dejar el sistema **mejorado** levantado y sano desde cero (así también se muestra que es reproducible):

   ```powershell
   git checkout mejora-backend
   docker compose down -v
   docker compose up -d --build
   curl.exe -sk https://localhost:8080/api/salud
   ```

3. Tener a mano `docs/mejora/evidencias/antes.md` (estado inicial) y `despues.md`.
4. Para la comparación de código, el estado anterior es la etiqueta `u3-final`.

## Parte 1. Identificación y diagnóstico (0:00 a 1:30)

- Decir: equipo (Kevin Muñoz Castillo), sección, caso 24 Poke Fresh, nota original **6,6** (93,75 de 100).
- Mostrar la retroalimentación (la imagen del PDF): fortalezas y las dos brechas.
- Explicar la priorización: **C5** (tokens y claves privadas en volúmenes compartidos, broker sin autenticación) y **C8** (radio de despacho por comuna, no por distancia). Son las únicas con puntaje pendiente (2,50 y 3,75) y las que la retroalimentación pide corregir; el resto ya estaba logrado.

## Parte 2. Decisiones y mejoras (1:30 a 5:00)

Mostrar el estado anterior contra el nuevo (editor o `git diff`):

```powershell
git diff u3-final --stat -- docker-compose.yml tls vault activemq servicios
```

1. **C5, montajes** (`docker-compose.yml`, `tls/generar.sh`, `vault/iniciar.js`): antes `tls:/run/tls:ro` y `tokens:/run/vault:ro` en todos los servicios; ahora cada servicio monta su carpeta con `subpath`. Explicar: el volumen sigue siendo uno, pero cada contenedor ve solo su subcarpeta.
2. **C5, broker** (`activemq/activemq.xml`, `vault/politicas/notificador.hcl`, `servicios/pedidos/eventos.py`, `servicios/notificador/main.py`): sin acceso anónimo; dos usuarios (pedidos publica, notificador consume) que genera `vault-init`; cada servicio lee el suyo de Vault con su token, ya no hay usuarios en el compose.
3. **C8** (`servicios/clientes/geografia.py`): geocodificador detrás de una interfaz, distancia haversine al local, regla de 3 km, sin ubicación no hay despacho. Decir con claridad que el geocodificador es un **doble de prueba declarado** (11 calles aproximadas) y que en producción se reemplaza por un proveedor sin cambiar la regla.
4. Relacionar cada cambio con la retroalimentación: «restringir montajes por servicio» y «distancia según regla del caso».

## Parte 3. Demostración funcional (5:00 a 10:30)

**3.1 Registro con aviso por distancia (5:00 a 5:45).** En el navegador, ir a «Crear cuenta» (`#/registro`), escribir `Av. Apoquindo 4500`, región Metropolitana, comuna Las Condes: aparece «Tu dirección está a 5,3 km del local, más allá de los 3 km…». Cambiar a `Av. Vitacura 1000`, Vitacura: «a 2,5 km: tiene despacho gratis» (comuna que antes se rechazaba).

**3.2 Aislamiento de montajes (6:00 a 7:15).**

```powershell
docker compose exec gateway ls /run/tls /run/vault
docker compose exec gateway sh -c "ls /run/tls/pagos.key /run/vault/pagos.token"
```

Esperado: el primero lista solo `ca.pem`, `gateway.crt`, `gateway.key` y `gateway.token`; el segundo responde «No such file or directory». Decir que antes se veían 26 archivos de TLS y 9 tokens (mostrar `antes.md`, filas C5.1 a C5.3).

**3.3 Broker autenticado (7:45 a 8:45).**

```powershell
docker compose exec pagos python -c "import stomp; c=stomp.Connection12([('activemq',61612)], reconnect_attempts_max=1, timeout=3); c.set_ssl(for_hosts=[('activemq',61612)], ca_certs='/run/tls/ca.pem'); c.connect(wait=True)"
docker compose logs activemq --tail 40 | findstr /i "invalid authorized"
```

Esperado: la conexión anónima falla y el log del broker muestra «User name [null] or password is invalid». Después ejecutar `python pruebas/mejora/verificar.py --etiqueta despues --solo c5` (muestra el control positivo: pedidos, con sus credenciales de Vault, sí publica; y el notificador no) y volver a mirar el log del broker: aparece «User notificador is not authorized to write to: queue://cocina».

**3.4 Despacho por distancia en el flujo real (9:00 a 10:30).** Ingresar como un cliente cuya dirección esté fuera de 3 km (por ejemplo, el que se registró en 3.1 con Apoquindo 4500, tras verificar el código que muestra la pantalla en modo demostración): en «Confirmar pedido» la opción de despacho aparece bloqueada con «a 5,3 km del local». Registrar otro con Vitacura 1000 y confirmar un pedido con despacho. Para el rechazo por API:

```powershell
python pruebas/mejora/verificar.py --etiqueta despues --solo c8
```

(Esto muestra los seis casos con su distancia y el código `FUERA_DE_RADIO` o `DIRECCION_NO_UBICABLE`.)

**3.5 Flujo de compra repetido (10:30 a 11:00).** Hacer una compra completa con la cuenta de demostración (`cliente@correo.cl`) y mostrar el log del notificador consumiendo la boleta:

```powershell
docker compose logs notificador --tail 5
```

## Parte 4. Validación mediante pruebas (11:00 a 13:00)

Para cada prueba decir: qué verifica, resultado esperado, obtenido y criterio.

```powershell
python pruebas/mejora/verificar.py --etiqueta despues
cd servicios; python -m pytest -q; cd ..
python pruebas/e2e/casos.py --docker --ca ca.pem
```

| Prueba | Verifica | Esperado | Obtenido | Criterio |
|---|---|---|---|---|
| `verificar.py` (C5.1 a C5.5) | Aislamiento de claves y tokens; broker | 0 archivos ajenos; broker rechaza | cumple | C5 |
| `verificar.py` (C8.1 a C8.6) | Despacho por distancia y direcciones no ubicables | 3 km exactos | 6 de 6 | C8 |
| `pytest` en `servicios` | Reglas, geografía, credenciales del broker | 59 pasan | 59 | C8, C9 |
| `casos.py --docker` | Regresión de los 23 casos de seguridad y negocio | 23 de 23 | 23 de 23 | C9 |

Mostrar `antes.md` junto a `despues.md`: de **1 de 11** a **12 de 12**.

## Parte 5. Conclusiones (13:00 a 14:00)

- **Lo logrado:** las dos brechas con puntaje pendiente, verificadas con la misma prueba antes y después, sin romper las 23 pruebas de punta a punta ni el flujo de compra.
- **Cómo evolucionó la arquitectura:** de volúmenes compartidos a montajes por servicio y de un broker abierto a uno con identidad y permisos por cola; el radio dejó de depender de la comuna.
- **Limitaciones pendientes:** el geocodificador es de demostración (en producción, un proveedor); permisos de archivo 644 dentro de cada carpeta (el aislamiento lo da el montaje); la clave del almacén de ActiveMQ no pasa por Vault.
- **Siguiente iteración:** geocodificación real, reemplazar los montajes por Docker secrets o Kubernetes, y pasar la clave del almacén del broker por Vault.

## Si algo falla durante la grabación

- Reiniciar limpio: `docker compose down -v` y `docker compose up -d --build`.
- El gateway limita los inicios de sesión (20 por minuto): si aparece «429», esperar un minuto.
- Tras reiniciar el equipo, Vault queda sellado: `docker compose up -d` lo vuelve a preparar.
