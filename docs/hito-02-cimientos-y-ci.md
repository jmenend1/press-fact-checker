# Hito 2. Montar los cimientos: repositorio, contenedores e integración continua

**Depende de:** hito 1 · **MVP:** sí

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
- ADR-004: proveedor del modelo (punto 2.7).

### 2.6 Entregar un «esqueleto andante»

Una petición que cruza todas las capas y devuelve una ficha fija. Sin inteligencia, pero con frontend, API y base de datos conectados.

### 2.7 Revisar las condiciones del proveedor del modelo

El proveedor recibe todo el texto que se verifica, así que sus condiciones de uso de datos se revisan **antes del primer envío** y se recogen en el ADR-004, con el enlace y la fecha de las condiciones consultadas. El ADR responde a seis preguntas:

| Pregunta | Exigencia |
|---|---|
| ¿Usa las entradas y respuestas para entrenar o mejorar sus productos? | No |
| ¿Las pueden leer personas del proveedor? | No, salvo para investigar abusos |
| ¿Cuánto tiempo guarda los registros y para qué? | Plazo y finalidad por escrito |
| ¿Dónde se procesan y guardan? ¿Hay contrato de encargado del tratamiento? | Contrato de encargado firmado o aceptado |
| ¿Qué exige para ofrecer el sistema a usuarios del Espacio Económico Europeo? | Cumplirlo |
| ¿Qué funciones guardan datos aparte, como búsquedas integradas o ficheros subidos? | Desactivadas |

Si alguna respuesta no cumple, el proveedor se descarta o se limita a texto ya publicado. Aunque solo se envíen declaraciones públicas, las de cargos identificados son datos personales, así que el contrato de encargado hace falta igualmente.

**Punto de partida con Gemini**, revisado el 17 de diciembre de 2026 sobre las condiciones en vigor desde el 23 de marzo de 2026:

- **Plan gratuito:** fuera de Europa, Google usa las entradas para mejorar sus productos y pueden leerlas revisores. En el Espacio Económico Europeo, Suiza y el Reino Unido se aplican las condiciones de pago también al plan gratuito.
- **Plan de pago:** no se usan para mejorar productos. Google guarda registros «durante un tiempo limitado», sin plazo concreto, solo para detectar abusos y por obligaciones legales. Se tratan con su contrato de encargado del tratamiento, y pueden guardarse de forma transitoria en cualquier país donde Google tenga instalaciones.
- **Usuarios en Europa:** para ofrecer el sistema a usuarios del Espacio Económico Europeo solo se pueden usar los servicios de pago, es decir, un proyecto de Google Cloud con facturación activa. Hace falta como tarde para la prueba con periodistas del hito 8.
- **Búsqueda de Google integrada:** guarda entradas y resultados 30 días. No se activa; el sistema usa sus propias fuentes.

El [ADR-004](adr/004-proveedor-del-modelo.md) resuelve las dos dudas que quedaban: el plazo exacto de los registros y si se puede fijar la región donde se procesan los datos.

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
| Texto enviado al proveedor del modelo (amenaza T21) | ADR-004 con las seis preguntas del punto 2.7 respondidas antes del primer envío. La búsqueda integrada del proveedor está desactivada, y un test del hito 6 lo comprueba |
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

- [x] `docker compose up` levanta todo desde cero en un equipo limpio.
- [x] La CI completa tarda menos de 10 minutos.
- [x] El esqueleto andante funciona de punta a punta.
- [x] Solo hay un puerto accesible desde fuera.
- [x] Los cuatro primeros ADR están escritos. El ADR-004 responde a las seis preguntas del punto 2.7.

## Riesgo principal

OpenSearch consume bastante memoria. Conviene limitarla en `compose.yaml` y comprobar pronto que el portátil de la defensa puede con todo.
