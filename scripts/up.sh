#!/bin/sh
# Levanta la aplicación desde cero. Crea .env, o lo completa, con contraseñas aleatorias.
set -eu
cd "$(dirname "$0")/.."

random_hex() { od -An -N24 -tx1 /dev/urandom | tr -d ' \n'; }

umask 077
[ -e .env ] || cp .env.example .env
for name in POSTGRES_PASSWORD OPENSEARCH_PASSWORD CORPUS_READER_PASSWORD CORPUS_WRITER_PASSWORD; do
    # Las que ya tienen valor no se tocan. Una versión nueva puede necesitar alguna más
    grep -q "^$name=." .env && continue
    # El salto inicial evita pegarla a la última línea si el fichero no termina en uno
    grep -q "^$name=" .env || printf '\n%s=\n' "$name" >> .env
    sed -i "s/^$name=$/&Os_$(random_hex)/" .env
done

docker compose up --build --wait "$@"
