# Hito 4. Indexar el corpus y montar la búsqueda híbrida

**Depende de:** hito 2 · **MVP:** reducido (solo notas metodológicas)

## Objetivo

Encontrar el texto que da contexto a una cifra: cómo se define el indicador, qué no mide y si alguien ya verificó la misma afirmación. El RAG **no aporta la cifra**, que sale del hito 3. Aporta lo necesario para detectar que es engañosa.

## Puntos del hito

### 4.1 Seleccionar el corpus

| Fuente | Para qué sirve | Prioridad |
|---|---|---|
| Notas metodológicas del INE y Eurostat | Saber qué mide cada indicador | Alta |
| Notas de prensa oficiales | Contexto y lectura del propio organismo | Alta |
| Verificaciones publicadas, vía Google Fact Check Tools API | Detectar casos ya verificados | Extra |
| Hemeroteca simulada, con textos propios | Imitar el archivo de un periódico | Extra |

Objetivo: entre 100 y 300 documentos. Es mejor un corpus pequeño y revisado que uno grande sin control. Se anota la licencia de cada fuente.

### 4.2 Guardar dos fechas por documento

- `reference_period`: de cuándo habla el dato (2024).
- `published_at`: cuándo se publicó (28 de enero de 2025).

El filtro temporal usa el **periodo de referencia**. Con una sola fecha, buscar «2024» descartaría la nota de prensa que contiene el dato de cierre de 2024.

### 4.3 Trocear con criterio

- Por sección o párrafo, sin partir tablas ni definiciones.
- Cada fragmento conserva el título del documento y el de su sección.
- El identificador se calcula a partir del contenido. Reindexar no rompe las citas existentes.

### 4.4 Construir el índice

| Campo | Tipo | Uso |
|---|---|---|
| `text` | Texto con analizador español | Búsqueda por palabras |
| `text.exact` | Texto sin raíces | Siglas, nombres y cifras |
| `vector` | `knn_vector` | Búsqueda por significado |
| `source`, `type`, `reliability` | Palabra clave | Filtros |
| `period_start`, `period_end`, `published_at` | Fecha | Filtros |
| `url`, `license`, `content_hash` | Palabra clave | Trazabilidad |

### 4.5 Combinar las dos búsquedas

OpenSearch fusiona los resultados con RRF (*reciprocal rank fusion*), disponible desde la versión 2.19. Es un buen punto de partida porque no exige calibrar pesos. En las pruebas publicadas por OpenSearch rinde algo peor que la normalización de puntuaciones, así que se comparan ambas.

### 4.6 Medir la recuperación

Preparar 40 preguntas con su fragmento correcto y medir `recall@5` y `MRR` en cuatro configuraciones: solo palabras, solo vectores, RRF y normalización. Esta tabla va directa a la memoria.

## Arquitectura

```
INDEXACIÓN (orden manual, fuera de la API)
descargar → limpiar → trocear → validar → vectorizar → indexar

CONSULTA
afirmación → filtros (periodo, fuente) → palabras + vectores → RRF → 5 fragmentos
```

- El indexador es un proceso aparte, con un usuario de OpenSearch que puede escribir.
- El servidor MCP usa otro usuario, de **solo lectura**.
- Los vectores se calculan en Python con un modelo multilingüe abierto y local. Candidatos: `multilingual-e5` y `bge-m3`. La elección se decide con los datos del punto 4.6 y se registra en un ADR.
- La interfaz `EvidenceSearcher` permite cambiar el corpus abierto por el archivo de un medio sin tocar los agentes.

## Validaciones de seguridad

| Riesgo | Validación |
|---|---|
| Instrucciones ocultas en un documento (OWASP LLM01:2026) | Detectar y marcar texto invisible y patrones de órdenes al indexar. Es una ayuda, no una garantía: la defensa real es que el agente solo lee |
| Corpus envenenado (LLM05:2026) | Solo fuentes de una lista aprobada. Cada documento guarda origen y huella |
| Debilidades de vectores y accesos (LLM09:2026) | Usuarios separados para lectura y escritura |
| HTML malicioso | Se extrae texto plano. Nunca se guarda ni se muestra HTML original |
| Documentos trampa (PDF enormes, archivos comprimidos) | Límite de tamaño, páginas y tiempo de proceso |
| Inyección en la consulta | Consultas construidas con parámetros. No se admite la sintaxis libre `query_string` |

## Tests unitarios

**Sin OpenSearch:**

- El troceador no parte una tabla ni una definición.
- El mismo contenido produce siempre el mismo identificador.
- Cambiar una palabra cambia la huella.
- Un documento sin fuente, licencia o periodo se rechaza.
- La consulta generada incluye siempre el filtro de periodo.
- El texto invisible se elimina y el documento queda marcado.

**Con OpenSearch en contenedor y 20 documentos de prueba:**

- «paro registrado» encuentra la nota que lo distingue de la EPA.
- «desempleo de los jóvenes» encuentra un texto que dice «paro juvenil».
- «EPA» como sigla encuentra el documento correcto.
- Un dato de 2024 publicado en 2025 aparece al filtrar por 2024.
- El usuario de lectura no puede escribir en el índice.

## UX/UI

- Cada fragmento se muestra con fuente, tipo, periodo, fecha de publicación y fiabilidad.
- El fragmento se enseña con su contexto y enlaza al original. Una cita suelta se puede malinterpretar.
- La fiabilidad se explica con palabras: «fuente primaria», «verificador externo» o «prensa».
- Si una evidencia es antigua, se avisa junto a la fecha.
- Si no hay resultados, se dice qué se buscó y dónde.

Las pantallas se hacen en el hito 8. La búsqueda ya devuelve lo que necesitan: fuente, tipo, periodo, fechas, fiabilidad, enlace y los fragmentos vecinos.

## Criterios de aceptación

- [x] El corpus se reconstruye desde cero con un solo comando: `scripts/index-corpus.sh`.
- [x] `recall@5` de 0,80 o más en las 40 preguntas, o una explicación de por qué no se alcanza. Es de 0,850, con las preguntas pendientes de revisión humana.
- [x] Tabla comparativa de las cuatro configuraciones, en el [ADR-005](adr/005-busqueda-y-modelo-de-vectores.md).
- [x] Todos los documentos tienen licencia y origen anotados ([corpus](corpus.md)).
- [x] Reindexar dos veces no crea duplicados ni rompe citas.

## Riesgo principal

Dedicar semanas a afinar el RAG. La cifra la da la API oficial, así que un `recall@5` aceptable es suficiente para seguir.
