#!/bin/sh
# Busca en el corpus, ya indexado, y muestra los cinco fragmentos más parecidos.
# Uso: scripts/search-corpus.sh "quién cuenta como parado" [--year 2024]
set -eu
cd "$(dirname "$0")/.."

docker compose build --quiet corpus-evaluation > /dev/null
docker compose run --rm corpus-evaluation search "$@"
