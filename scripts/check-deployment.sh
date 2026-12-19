#!/bin/sh
# Comprueba, con la aplicación levantada, el esqueleto andante y el aislamiento de la red.
set -eu
cd "$(dirname "$0")/.."

fail() { echo "FALLO: $1" >&2; exit 1; }

address=$(docker compose port frontend 8080)
id=$(curl -fsS "http://$address/api/fact-checks" -H 'Content-Type: application/json' \
    -d '{"text": "El paro juvenil bajó un 10 % en 2024"}' | sed 's/.*"id":"\([^"]*\)".*/\1/')
curl -fsS "http://$address/api/fact-checks/$id" | grep -q '"MOSTLY_TRUE"' \
    || fail "la ficha no llega de punta a punta"

published=$(docker compose ps -q | xargs docker inspect \
    -f '{{range $port, $hosts := .NetworkSettings.Ports}}{{range $hosts}}{{.HostPort}} {{end}}{{end}}' | wc -w)
[ "$published" -eq 1 ] || fail "hay $published puertos publicados y solo puede haber uno"

# nc falla también si la herramienta no funciona: primero, un destino al que sí se llega
reaches() { docker compose exec -T frontend nc -z -w 2 "$1" "$2" 2>/dev/null; }
reaches api 8000 || fail "frontend no alcanza la API"
for target in "postgres 5432" "opensearch 9200" "mcp-server 8001"; do
    # shellcheck disable=SC2086
    if reaches $target; then fail "frontend alcanza $target"; fi
done

# También por IP, porque fuera de su red el nombre ni siquiera se resuelve
for service in postgres:5432 opensearch:9200; do
    for ip in $(docker compose ps -q "${service%:*}" | xargs docker inspect \
        -f '{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}'); do
        if reaches "$ip" "${service#*:}"; then fail "frontend alcanza $service por IP"; fi
    done
done

docker compose ps -q | while read -r container; do
    docker inspect -f '{{.Name}} {{.HostConfig.ReadonlyRootfs}} {{.HostConfig.CapDrop}}' "$container" \
        | grep -q ' true \[ALL\]$' || fail "un contenedor tiene privilegios de más"
    [ "$(docker exec "$container" id -u)" != 0 ] || fail "un contenedor corre como root"
done

echo "Todo correcto"
