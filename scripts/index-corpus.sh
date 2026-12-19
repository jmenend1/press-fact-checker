#!/bin/sh
# Reconstruye el índice del corpus desde cero, con la aplicación levantada.
# Si nada ha cambiado, no hace nada. Con --download vuelve a bajar antes las páginas oficiales.
set -eu
cd "$(dirname "$0")/.."

if [ "${1:-}" = --download ]; then
    # Fuera de Docker: cambia ficheros del repositorio, que se revisan con «git diff»
    (cd backend && uv run python -m fact_checker.indexer download)
fi

docker compose run --rm --build corpus-users
docker compose run --rm corpus-indexer
