#!/bin/sh
# Crea una CA de prueba y un certificado de servidor por cada componente.
#
#   /ca    volumen solo de este contenedor: aquí queda la clave PRIVADA de la CA.
#   /tls   volumen con UNA CARPETA POR COMPONENTE (/tls/<componente>/): ca.pem y,
#          si el componente tiene certificado, <componente>.crt y <componente>.key.
#
# Mínimo privilegio: cada contenedor monta SOLO su carpeta (subpath del volumen en
# docker-compose.yml) y ve únicamente su propia clave privada. Antes, todos montaban el
# volumen completo y cada servicio podía leer las claves de los demás.
#
# Es idempotente: lo que ya existe no se vuelve a crear (así un reinicio no
# invalida los certificados). Para renovarlos: docker compose down -v.
# Nada de esto se versiona; las claves nacen en el arranque.
set -eu

CA=/ca
TLS=/tls
# Un certificado por componente; cada uno vale para su nombre en la red de
# Docker, para localhost (healthchecks y navegador) y para 127.0.0.1.
COMPONENTES="gateway pasarela pagos auth graphql inventario clientes pedidos vault mongo activemq"
# Componentes que solo necesitan confiar en la CA (no sirven TLS): su carpeta lleva solo ca.pem.
SOLO_CA="notificador semilla vault-init"

if [ ! -f "$CA/ca.key" ] || [ ! -f "$TLS/ca.pem" ]; then
  echo "Creando la CA de prueba"
  openssl ecparam -name prime256v1 -genkey -noout -out "$CA/ca.key"
  openssl req -x509 -new -key "$CA/ca.key" -sha256 -days 3650 \
    -subj "/O=Poke Fresh/CN=Poke Fresh CA de prueba"     -addext "basicConstraints=critical,CA:TRUE,pathlen:0"     -addext "keyUsage=critical,keyCertSign,cRLSign"     -addext "subjectKeyIdentifier=hash"     -out "$TLS/ca.pem"
  # Si cambia la CA, los certificados anteriores ya no sirven.
  for carpeta in "$TLS"/*/; do [ -d "$carpeta" ] && rm -rf "$carpeta"; done
fi

for nombre in $COMPONENTES; do
  mkdir -p "$TLS/$nombre"
  [ -f "$TLS/$nombre/$nombre.crt" ] && continue
  echo "Certificado de $nombre"
  openssl ecparam -name prime256v1 -genkey -noout -out "$TLS/$nombre/$nombre.key"
  openssl req -new -key "$TLS/$nombre/$nombre.key" -subj "/O=Poke Fresh/CN=$nombre" -out "/tmp/$nombre.csr"
  cat > "/tmp/$nombre.ext" <<EXT
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid
extendedKeyUsage=serverAuth,clientAuth
subjectAltName=DNS:$nombre,DNS:localhost,IP:127.0.0.1
EXT
  openssl x509 -req -in "/tmp/$nombre.csr" -CA "$TLS/ca.pem" -CAkey "$CA/ca.key" -CAcreateserial \
    -CAserial /tmp/ca.srl -sha256 -days 825 -extfile "/tmp/$nombre.ext" -out "$TLS/$nombre/$nombre.crt" 2>/dev/null
done

# La CA es pública: cada carpeta lleva su copia para que el componente confíe en los demás.
for nombre in $COMPONENTES $SOLO_CA; do
  mkdir -p "$TLS/$nombre"
  cp "$TLS/ca.pem" "$TLS/$nombre/ca.pem"
done

# Mongo pide el certificado y la clave en un solo archivo.
cat "$TLS/mongo/mongo.crt" "$TLS/mongo/mongo.key" > "$TLS/mongo/mongo.pem"

# ActiveMQ (Java) lee un almacén PKCS12 protegido con una clave aleatoria que
# queda en un archivo de SU carpeta, no en el compose ni en el repositorio.
if [ ! -f "$TLS/activemq/activemq.p12" ]; then
  openssl rand -hex 16 > "$TLS/activemq/activemq.clave"
  openssl pkcs12 -export -in "$TLS/activemq/activemq.crt" -inkey "$TLS/activemq/activemq.key" -name activemq \
    -passout "file:$TLS/activemq/activemq.clave" -out "$TLS/activemq/activemq.p12"
fi

# Cada contenedor corre con su propio usuario (node, servicio, vault, mongo...):
# todos deben poder leer SU carpeta. Como cada uno solo monta la suya, que el archivo
# sea legible dentro de ella no expone nada a los demás componentes.
chmod 755 "$TLS" "$TLS"/*/
chmod 644 "$TLS"/ca.pem "$TLS"/*/*
echo "Certificados listos:"
ls -R "$TLS" | head -80
