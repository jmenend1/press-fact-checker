# Registro de componentes

Paquetes directos, imágenes y modelos de terceros, con versión y licencia (OWASP LLM04:2026). Se actualiza al añadir o cambiar uno. Las versiones exactas de todas las dependencias, también las indirectas, están en `backend/uv.lock` y `frontend/package-lock.json`.

## Imágenes

Fijadas por *digest* en `compose.yaml`, los `Dockerfile` y la CI.

| Imagen | Versión | Uso | Licencia del programa principal |
|---|---|---|---|
| `python` | 3.13-slim | API y servidor MCP | PSF-2.0 |
| `ghcr.io/astral-sh/uv` | 0.14.0 | Construcción | MIT o Apache-2.0 |
| `node` | 24-slim | Construcción | MIT |
| `nginxinc/nginx-unprivileged` | 1.31.7-alpine-slim | Servir la web | BSD-2-Clause |
| `postgres` | 18.7-alpine | Base de datos | PostgreSQL |
| `opensearchproject/opensearch` | 3.10.1 | Búsqueda | Apache-2.0 |
| `aquasec/trivy` | 0.77.0 | CI | Apache-2.0 |
| `zricethezav/gitleaks` | 8.30.1 | CI | MIT |

## Python

| Paquete | Versión | Licencia |
|---|---|---|
| `fastapi` | 0.168.3 | MIT |
| `mcp` | 2.3.0 | MIT |
| `psycopg` | 3.3.10 | LGPL-3.0 |
| `pydantic` | 2.14.4 | MIT |
| `pydantic-settings` | 2.16.4 | MIT |
| `uvicorn` | 0.58.0 | BSD-3-Clause |
| `httpx` | 0.29.0 | BSD-3-Clause |
| `pyyaml` | 6.0.5 | MIT |
| `beautifulsoup4` *(corpus)* | 4.15.0 | MIT |
| `numpy` *(corpus)* | 2.5.5 | BSD-3-Clause |
| `onnxruntime` *(corpus)* | 1.32.0 | MIT |
| `tokenizers` *(corpus)* | 1.0.0 | Apache-2.0 |
| `hypothesis` *(desarrollo)* | 6.177.1 | MPL-2.0 |
| `import-linter` *(desarrollo)* | 2.18 | BSD-2-Clause |
| `mypy` *(desarrollo)* | 2.5.0 | MIT |
| `pytest` *(desarrollo)* | 9.2.0 | MIT |
| `pytest-cov` *(desarrollo)* | 7.1.0 | MIT |
| `ruff` *(desarrollo)* | 0.17.8 | MIT |
| `types-pyyaml` *(desarrollo)* | 6.0.12 | Apache-2.0 |

## Frontend

| Paquete | Versión | Licencia |
|---|---|---|
| `vue` | 3.5.48 | MIT |
| `vue-router` | 5.7.6 | MIT |
| `pinia` | 4.1.1 | MIT |
| `vite` *(desarrollo)* | 8.4.4 | MIT |
| `@vitejs/plugin-vue` *(desarrollo)* | 6.1.2 | MIT |
| `typescript` *(desarrollo)* | 6.0.3 | Apache-2.0 |
| `vue-tsc` *(desarrollo)* | 3.4.3 | MIT |
| `vitest`, `@vitest/coverage-v8` *(desarrollo)* | 5.1.2 | MIT |
| `@vue/test-utils` *(desarrollo)* | 2.6.0 | MIT |
| `jsdom` *(desarrollo)* | 31.3.0 | MIT |
| `axe-core` *(desarrollo)* | 4.14.1 | MPL-2.0 |
| `eslint` *(desarrollo)* | 10.17.0 | MIT |
| `eslint-plugin-vue` *(desarrollo)* | 10.13.0 | MIT |
| `typescript-eslint` *(desarrollo)* | 8.76.0 | MIT |
| `vue-eslint-parser` *(desarrollo)* | 10.5.1 | MIT |
| `@types/node` *(desarrollo)* | 24.19.5 | MIT |

TypeScript se queda en la 6.0 porque `typescript-eslint` 8.76 todavía no admite la 7.

## Modelos

| Modelo | Revisión | Uso | Licencia |
|---|---|---|---|
| [`intfloat/multilingual-e5-small`](https://huggingface.co/intfloat/multilingual-e5-small) | `614241f` | Vectores del corpus ([ADR-005](adr/005-busqueda-y-modelo-de-vectores.md)) | MIT |

Va en formato ONNX, que no ejecuta código al cargarse, y el `Dockerfile` comprueba su huella. El modelo de lenguaje se elige en el hito 6 (ADR-004).

Los paquetes *(corpus)* no están en la imagen de la API.
