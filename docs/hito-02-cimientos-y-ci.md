# Hito 2. Montar los cimientos: repositorio, contenedores e integración continua

**Depende de:** hito 1 · **Esfuerzo:** 20 h · **MVP:** sí

## Objetivo

Que cualquiera pueda clonar el repositorio, ejecutar un comando y ver la aplicación arrancada con los tests en verde. A partir de aquí, ningún cambio entra sin pasar los controles automáticos.

## Puntos del hito

### 2.1 Organizar el repositorio

```
fact-checker/
├── backend/
│   ├── src/fact_checker/
│   │   ├── domain/           reglas puras (hito 1)
│   │   ├── application/      casos de uso y puertos
│   │   ├── adapters/         INE, OpenSearch, PostgreSQL, ADK
│   │   ├── api/              FastAPI
│   │   └── mcp_server/       servidor MCP
│   └── tests/{unit,contract,integration}/
├── frontend/                 Vue 3 + TypeScript
├── evaluation/               conjunto de oro y métricas
├── docs/adr/                 decisiones de arquitectura
└── compose.yaml
```

API y servidor MCP comparten código, pero son **dos procesos** con permisos distintos.

### 2.2 Contenerizar los servicios

| Servicio | Función | ¿Puerto publicado? |
|---|---|---|
| `frontend` | Sirve la web y redirige `/api` | Sí, el único |
| `api` | FastAPI y agentes | No |
| `mcp-server` | Herramientas de solo lectura | No |
| `opensearch` | Índice de búsqueda | No |
| `postgres` | Fichas, decisiones y auditoría | No |

Cada servicio lleva su comprobación de salud, y `api` espera a que sus dependencias estén listas.

### 2.3 Configurar la integración continua

En cada cambio, por este orden:

1. Formato y estilo (`ruff`, `eslint`).
2. Tipos (`mypy`, `vue-tsc`).
3. Tests unitarios y de contrato.
4. Cobertura mínima.
5. Escaneo de secretos, dependencias e imágenes.
6. Construcción de los contenedores.

Los tests de integración con OpenSearch y PostgreSQL van en un trabajo aparte, para que la respuesta rápida siga siendo rápida.

### 2.4 Fijar el método de TDD

- Un commit por paso: `test:` (rojo), `feat:` (verde) y `refactor:`.
- Los tests de `unit/` no usan red, disco ni reloj real.
- El historial de commits es la prueba de TDD que se enseñará en la memoria. No se agrupan commits al fusionar.

### 2.5 Registrar las decisiones de arquitectura

Un documento breve por decisión, con contexto, opciones, elección y consecuencias. Los primeros:

- ADR-001: arquitectura hexagonal.
- ADR-002: `Workflow` de ADK 2.x en lugar de `SequentialAgent`.
- ADR-003: el servidor MCP es de solo lectura.
- ADR-004: proveedor del modelo.

### 2.6 Entregar un «esqueleto andante»

Una petición que cruza todas las capas y devuelve una ficha fija. Sin inteligencia, pero con frontend, API y base de datos conectados.

## Arquitectura

Arquitectura hexagonal. Las dependencias apuntan siempre hacia dentro:

```
adapters ──► application ──► domain
(INE, ADK…)   (puertos)      (reglas)
```

Puertos que se declaran ahora y se implementan después:

| Puerto | Implementación en el TFM | Otras posibles |
|---|---|---|
| `OfficialDataSource` | INE, Eurostat | Banco de España |
| `EvidenceSearcher` | OpenSearch | Archivo propio de un periódico |
| `ReportRepository` | PostgreSQL | Memoria, para tests |
| `FactChecker` | Workflow de ADK | Doble con respuestas fijas |
| `Clock` | Hora del sistema | Hora fija, para tests |

Un test de arquitectura (`import-linter`) falla si `domain` importa algo de fuera.

## Validaciones de seguridad

| Control | Cómo se comprueba |
|---|---|
| Secretos fuera del repositorio | `gitleaks` en CI. Solo se versiona `.env.example` |
| Dependencias sin fallos conocidos | `pip-audit` y `npm audit`. Los críticos bloquean |
| Versiones reproducibles | Ficheros de bloqueo e imágenes fijadas por *digest* |
| Contenedores sin privilegios | Usuario no root, sistema de ficheros de solo lectura y sin capacidades extra |
| Red segmentada | `frontend` no alcanza `postgres` ni `opensearch` |
| OpenSearch protegido | Autenticación activada también en desarrollo |
| Cadena de suministro (OWASP LLM04:2026) | Registro de paquetes, modelos e imágenes con versión y licencia |

## Tests unitarios

- La configuración falla al arrancar si falta una variable obligatoria, y el error dice cuál.
- Ningún secreto aparece al imprimir la configuración.
- `/health` responde correctamente y `/ready` falla si la base de datos no contesta.
- El dominio no importa módulos externos.
- Frontend: la página principal se monta y muestra su título.

**Objetivo de cobertura:** 95 % en `domain`, 85 % en `application` y sin mínimo en adaptadores, que se prueban con contratos.

## UX/UI

- Crear el proyecto Vue con enrutado, Pinia y una página base.
- Definir los *tokens* de diseño: colores, tipografía, espacios y un par de color e icono por veredicto.
- Activar desde el primer día la revisión automática de accesibilidad (`axe`) en los tests.
- Diseñar las páginas de carga, error y vacío. Si se dejan para el final, no se hacen.

## Criterios de aceptación

- [ ] `docker compose up` levanta todo desde cero en un equipo limpio.
- [ ] La CI completa tarda menos de 10 minutos.
- [ ] El esqueleto andante funciona de punta a punta.
- [ ] Solo hay un puerto accesible desde fuera.
- [ ] Los cuatro primeros ADR están escritos.

## Riesgo principal

OpenSearch consume bastante memoria. Conviene limitarla en `compose.yaml` y comprobar pronto que el portátil de la defensa puede con todo.
