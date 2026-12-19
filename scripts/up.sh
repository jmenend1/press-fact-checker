#!/bin/sh
# Levanta la aplicación desde cero. La primera vez crea .env con contraseñas aleatorias.
set -eu
cd "$(dirname "$0")/.."

random_hex() { od -An -N24 -tx1 /dev/urandom | tr -d ' \n'; }

if [ ! -e .env ]; then
    umask 077
    sed -e "s/^POSTGRES_PASSWORD=$/&$(random_hex)/" \
        -e "s/^OPENSEARCH_PASSWORD=$/&Os_$(random_hex)/" .env.example > .env
fi

docker compose up --build --wait "$@"
