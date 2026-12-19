# Asistente de verificación de datos (fact-checking) para redacciones

TFM del máster de desarrollo con IA de BIG School. Sistema que ayuda a periodistas a verificar afirmaciones cuantitativas: extrae las afirmaciones comprobables de un texto, busca evidencias en fuentes fiables y propone un veredicto razonado y citado. **El veredicto final lo decide siempre el periodista.**

**Stack:** Python (FastAPI) · Vue.js · Google ADK · MCP · RAG (OpenSearch) · PostgreSQL · Docker Compose · TDD

---

## Puesta en marcha

Solo hace falta Docker con Compose.

```sh
scripts/up.sh
```

La primera vez crea `.env` con contraseñas aleatorias. Después, la aplicación está en http://localhost:8080 y también se puede levantar con `docker compose up`. Es el único puerto publicado, y solo en el propio equipo.

De momento es un esqueleto: muestra una ficha fija que recorre frontend, API y base de datos.

Para preparar la búsqueda en el [corpus](docs/corpus.md), con la aplicación levantada:

```sh
scripts/index-corpus.sh
```

Y para buscar en él desde la terminal (`--year` es opcional):

```sh
scripts/search-corpus.sh "quién cuenta como parado" --year 2024
```

### Desarrollo

Con [uv](https://docs.astral.sh/uv/) y Node 24:

| Qué | Dónde | Comando |
|---|---|---|
| Tests del backend | `backend/` | `uv run pytest` |
| Estilo, tipos y capas | `backend/` | `uv run ruff check . && uv run mypy && uv run lint-imports` |
| Series oficiales, con conexión | `backend/` | `uv run pytest -m live` |
| Tests del frontend | `frontend/` | `npm ci --ignore-scripts && npm test` |
| Estilo y tipos | `frontend/` | `npm run lint && npm run typecheck` |
| Esqueleto y aislamiento, con todo levantado | raíz | `scripts/check-deployment.sh` |
| Evaluación de la búsqueda, con el corpus indexado | raíz | `docker compose run --rm corpus-evaluation` |
| Tests de integración | raíz | `docker compose -f compose.yaml -f compose.test.yaml run --build --rm tests` |

Cada ciclo de TDD deja un commit por paso: `test:` (rojo), `feat:` (verde) y `refactor:`. Los *pull requests* se fusionan con un *merge commit*, sin agrupar commits.

Las decisiones de arquitectura están en [docs/adr/](docs/adr/) y las dependencias, en el [registro de componentes](docs/registro-de-componentes.md).

---

## 1. Objetivo y alcance

- **Problema:** verificar una afirmación consume mucho tiempo (localizar la fuente primaria, comparar cifras, comprobar si ya se verificó, documentar el proceso).
- **Solución:** un sistema que recibe un texto y devuelve fichas de verificación por afirmación, con evidencias citadas, veredicto propuesto y nivel de confianza.
- **Alcance recomendado:** afirmaciones **cuantitativas y comprobables con datos abiertos** (por ejemplo, «el paro juvenil bajó un 10 % en 2024»). Son las más fáciles de evaluar de forma objetiva y evitan zonas grises de opinión.

## 2. Flujo de uso

1. El periodista pega un texto o una URL.
2. El sistema extrae y resalta las afirmaciones verificables.
3. Para cada una, el agente busca evidencias (datos oficiales, verificaciones previas, hemeroteca).
4. Se genera una ficha con veredicto, confianza, evidencias a favor y en contra, y lo que no se pudo comprobar.
5. El periodista revisa, edita, acepta o descarta, y la decisión queda registrada.

## 3. Arquitectura

```
Vue.js (Pinia + SSE)
      │
FastAPI ── ADK Runner ── Agente(s) ADK ── (cliente MCP) ──► Servidor MCP
      │                                                       ├─ datos oficiales (INE, Eurostat…)
      │                                                       ├─ búsqueda RAG (OpenSearch)
      │                                                       └─ registro de veredictos
      ▼
PostgreSQL (fichas, decisiones, auditoría)
```

Todo se despliega con `docker compose`: `frontend`, `api`, `mcp-server`, `opensearch` y `postgres`.

## 4. RAG

**Corpus (fuentes abiertas):**
- Verificaciones previas y artículos de referencia de uso legítimo.
- Notas metodológicas de estadísticas oficiales (qué mide cada indicador y cómo se define), útiles para detectar afirmaciones engañosas por definición.
- Hemeroteca simulada, si se quiere imitar el archivo de un periódico.

**Recuperación:**
- Troceado por unidades con sentido (párrafo o sección), conservando metadatos: fuente, fecha, tipo y fiabilidad.
- **Búsqueda híbrida** (BM25 + vectorial), porque en verificación importan tanto los números, nombres y fechas exactos como la semántica.
- Filtros por fecha, para comparar cada afirmación con datos de su mismo periodo.
- Cada fragmento lleva un identificador para poder citarlo con exactitud.

## 5. Servidor MCP

| Herramienta | Función |
|---|---|
| `search_evidence(query, filters)` | Búsqueda RAG; devuelve fragmentos con fuente y fecha |
| `get_official_data(indicator, period, territory)` | Obtiene una serie desde una API de datos abiertos (INE, Eurostat) |
| `compare_figures(claimed, official, tolerance, unit)` | Comparación determinista con normalización de unidades y redondeos |
| `search_previous_fact_checks(claim)` | Detecta si el caso ya se verificó |
| `record_verdict(report)` | Persiste la ficha y la decisión humana |

**Principio de diseño:** todo lo que pueda hacerse con código determinista (comparar cifras, normalizar fechas) va en el MCP y no en el LLM. Reduce errores y facilita el TDD.

## 6. Agentes con Google ADK

Pipeline orquestado con un `SequentialAgent` y estado compartido de sesión:

- **`ExtractorAgent`:** devuelve la lista estructurada de afirmaciones (esquema Pydantic): texto, tipo, entidades y periodo.
- **`ResearcherAgent`:** uno por afirmación, en paralelo (`ParallelAgent`); planifica consultas y usa las herramientas MCP.
- **`JudgeAgent`:** propone veredicto, confianza y justificación, citando identificadores de evidencia concretos.
- **`WriterAgent`:** compone la ficha final legible.

**Puntos de diseño con valor académico:**
- **Abstención:** poder responder «no verificable con las fuentes disponibles».
- **Escala de veredictos documentada:** *Cierto, Mayormente cierto, Engañoso, Falso, No verificable*.
- **Callbacks de ADK** que validan que cada cita corresponde a una evidencia realmente recuperada (anti-alucinación de citas).

## 7. Frontend (Vue.js)

- Texto con afirmaciones resaltadas por color según el veredicto.
- Panel lateral con la ficha: evidencias a favor y en contra, fuentes enlazadas, confianza y razonamiento.
- Progreso en tiempo real (SSE) mientras trabaja el agente.
- Aceptar, corregir o rechazar la propuesta; la decisión se guarda.
- Historial de verificaciones y exportación de la ficha.
- Pinia para el estado, Vitest para tests unitarios y Playwright para pruebas de extremo a extremo.

## 8. TDD

Separar lo determinista de lo no determinista:

| Capa | Estrategia de test |
|---|---|
| Parsers, normalización, `compare_figures` | Tests unitarios clásicos, muy numerosos |
| Herramientas MCP | Tests de contrato (esquemas) con APIs externas simuladas |
| Recuperación RAG | Índice de prueba con fixtures; la consulta debe devolver el fragmento esperado |
| Agentes ADK | Modelo simulado con respuestas fijas para probar flujo, llamadas a herramientas y errores |
| Calidad del LLM real | Conjunto de evaluación aparte, como métrica y no como test pass/fail |
| Frontend | Vitest + Playwright |

En la memoria se puede mostrar la evolución rojo-verde-refactor con commits claros y la cobertura alcanzada.

## 9. Evaluación

Crear un **conjunto de oro** de 60 a 100 afirmaciones con veredicto verificado manualmente y medir:

- **Extracción:** precisión, exhaustividad y F1.
- **Recuperación:** recall@k de la evidencia correcta.
- **Veredicto:** exactitud y F1 macro por clase.
- **Fidelidad de las citas:** porcentaje de afirmaciones respaldadas realmente por el fragmento citado.
- **Abstención:** si el sistema se abstiene cuando debe y solo entonces.
- **Coste y latencia** por ficha.

Comparativas posibles: LLM solo vs. RAG, con o sin herramienta de comparación determinista, recuperación vectorial vs. híbrida. Datasets como FEVER o las tareas CheckThat! de CLEF sirven de referencia metodológica, aunque conviene crear un conjunto propio en español.

## 10. Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| Alucinación de citas | Validación automática de que cada cita existe en lo recuperado |
| Inyección de instrucciones vía documentos o páginas web | Tratar el contenido recuperado como datos, no como instrucciones; tests específicos |
| Fuentes desactualizadas o sesgadas | Metadatos de fecha y fiabilidad visibles en la ficha |
| Exceso de confianza | Mostrar siempre la confianza; revisión humana obligatoria |
| Derechos de autor | Limitarse a fuentes abiertas o material propio |

## 11. Plan de trabajo

1. **Cimientos:** esqueleto del proyecto, contenedores, CI con tests y TDD en los componentes deterministas.
2. **Datos y RAG:** corpus, indexación, búsqueda híbrida y su evaluación.
3. **Servidor MCP:** herramientas con contratos y tests.
4. **Agentes ADK:** primero extractor y juez, después el pipeline completo.
5. **Frontend:** vistas principales y flujo de revisión humana.
6. **Evaluación y ajuste:** conjunto de oro, métricas y comparativa de configuraciones.
7. **Memoria y defensa.**

**MVP realista:** extracción + búsqueda en datos oficiales + veredicto con citas + interfaz de revisión. Verificaciones previas, historial y exportación quedan como extras.

## 12. Estructura sugerida de la memoria

Introducción y motivación → estado del arte (fact-checking automatizado, RAG, agentes) → requisitos → arquitectura → implementación con TDD → evaluación y resultados → ética, límites y trabajo futuro.

