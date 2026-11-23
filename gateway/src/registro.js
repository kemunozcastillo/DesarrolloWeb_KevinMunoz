/**
 * Eventos de seguridad del gateway.
 *
 * Cada línea lleva el X-Request-Id de la petición entre corchetes: es el mismo
 * identificador que ven el Auth Service y los servicios, así se puede seguir
 * una sola petición por todos los contenedores con
 *   docker compose logs gateway auth pedidos | grep <id>
 *
 * Nunca llevan cuerpos, correos ni el valor de un secreto: solo qué se hizo,
 * con quién y con qué resultado.
 */
export function evento(config, id, tipo, texto) {
  if (!config?.registrarAccesos) return;
  console.log(`[${id ?? "-"}] ${tipo.padEnd(8)} ${texto}`);
}
