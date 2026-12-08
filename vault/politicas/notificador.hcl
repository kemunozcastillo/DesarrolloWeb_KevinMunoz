# Notificador: solo su usuario del broker ActiveMQ (solo puede consumir las colas).
# Cualquier otra lectura responde 403.

path "secret/data/poke-fresh/activemq/notificador" {
  capabilities = ["read"]
}
