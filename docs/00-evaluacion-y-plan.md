# Evaluación del README y plan de hitos

Asistente de verificación de datos para redacciones · TFM
Revisión del 15 de diciembre de 2026

Nomenclatura: el código usa identificadores en inglés, como el README actualizado. La interfaz, los textos para el periodista y la escala de veredictos van en español.

## 1. Valoración general

El proyecto está bien elegido y es defendible. Acierta en cuatro decisiones que suelen faltar en un TFM de este tipo:

- limita el alcance a afirmaciones cuantitativas, que se pueden evaluar de forma objetiva;
- saca del LLM todo lo que puede resolver el código;
- contempla la abstención como respuesta válida;
- deja la decisión final al periodista.

Cubre además los requisitos del máster: MCP, Google ADK, RAG, TDD y contenedores.

Lo que falta es concreción en tres puntos: cómo se llega a cada veredicto, cómo se protege el sistema y cuándo se considera terminada cada fase. Los hitos resuelven eso.

## 2. Cambios que hay que hacer antes de programar

Están ordenados por impacto.

| # | Qué dice el README | Problema | Cambio propuesto | Hito |
|---|---|---|---|---|
| 1 | Pipeline con `SequentialAgent` y `ParallelAgent` | Ambas clases están marcadas como obsoletas en ADK 2.x y se eliminarán en una versión futura | Usar `Workflow`, con nodos y aristas | 6 |
| 2 | `record_verdict` es una herramienta MCP | El agente podría escribir la «decisión humana». Rompe el principio central del proyecto | Sacarla del MCP. Solo la API guarda decisiones, con un usuario autenticado | 5 y 7 |
| 3 | `get_official_data(indicator, period, territory)` | Da por resuelto lo más difícil: pasar de «paro juvenil» al código exacto de una serie | Catálogo curado de 15 a 20 indicadores, con definición, unidad y trampas habituales | 3 |
| 4 | `compare_figures` recibe cifra, tolerancia y unidad | No distingue porcentaje de puntos porcentuales, ni tasa de número absoluto | Añadir la magnitud al modelo y comparar todas las lecturas razonables | 1 y 3 |
| 5 | Se valida que cada cita exista | Que una cita exista no significa que respalde la afirmación | Validar también que la cifra y el periodo aparezcan en la evidencia, y medir el respaldo | 6 y 9 |
| 6 | «Mostrar siempre la confianza» mitiga el exceso de confianza | Un porcentaje inventado por el LLM lo agrava | Confianza alta, media o baja, calculada con reglas visibles. Evidencias antes que veredicto | 1, 6 y 8 |
| 7 | Cinco veredictos sin reglas de decisión | «Engañoso» y «Mayormente cierto» se solapan. Dos personas no etiquetarían igual | Definición operativa y matriz de veredictos admisibles | 1 |
| 8 | Filtro RAG por fecha | Un dato de 2024 se publica en 2025. Con una sola fecha se pierde la evidencia correcta | Guardar dos fechas: periodo de referencia y publicación | 4 |
| 9 | Conjunto de oro de 60 a 100 afirmaciones | Con cinco clases quedan muy pocas por clase y se afina sobre los mismos casos que se evalúan | 120 afirmaciones: 40 de desarrollo y 80 de test reservadas | 1, 3 y 9 |
| 10 | `WriterAgent` compone la ficha | Un LLM que reescribe puede alterar una cifra ya validada | Sustituirlo por una plantilla determinista | 6 |
| 11 | El texto puede llegar por URL | El servidor descargaría direcciones que elige el usuario (SSRF) | Lista de controles y tests específicos | 7 |
| 12 | Afirmaciones coloreadas según el veredicto | El color por sí solo no es accesible | Color, icono y texto | 8 |
| 13 | Riesgos sin autenticación, permisos ni auditoría | No hay modelo de amenazas | Controles en cada hito y prueba de ataque al final | Todos |
| 14 | Plan sin esfuerzo ni criterios de aceptación | No se sabe cuándo una fase está acabada | Estimación y criterios en cada hito | Todos |

### El ejemplo del README demuestra el problema

«El paro juvenil bajó un 10 % en 2024» parece una afirmación sencilla. Con datos de la EPA para menores de 25 años a cierre de 2024, admite al menos tres lecturas:

| Lectura | Dato | ¿Cuadra con «un 10 %»? |
|---|---|---|
| Número de parados | 46.600 menos, hasta 434.400: **-9,7 %** | Sí, al redondear |
| Tasa de paro, variación relativa | De 28,5 % a 24,9 %: **-12,6 %** | No |
| Tasa de paro, diferencia | **-3,6 puntos** | No |

Y aún queda una cuarta duda: si «en 2024» compara cuartos trimestres o medias anuales. El valor del sistema está en enseñar estas lecturas, no en devolver «Cierto». Este ejemplo sirve como caso guía de todo el proyecto y como demo de la defensa.

*Los datos proceden de elDiario.es, que cita la EPA. La tasa del 28,5 % y el -12,6 % están calculados a partir de esas cifras redondeadas. En el hito 3 se confirman con la serie del INE.*

## 3. Arquitectura revisada

```
                    Navegador (Vue 3 + Pinia)
                         │  HTTPS, cookie de sesión, SSE
                         ▼
   ┌───────────────── API (FastAPI) ──────────────────┐
   │  autenticación · casos de uso · decisión humana  │
   │                                                  │
   │  ADK Workflow                                    │
   │  extraer → separar → verificar ×N → componer     │
   │                      (investigador + juez        │
   │                       + validador de citas)      │
   └───────┬──────────────────────────────┬───────────┘
           │ SQL                          │ MCP (solo lectura)
           ▼                              ▼
      PostgreSQL                   Servidor MCP
   fichas, decisiones,         ┌──────────┼───────────┐
   auditoría, sesiones         ▼          ▼           ▼
                          Comparador   OpenSearch   INE / Eurostat
                          (código)     (RAG)        (con copia fechada)
```

Reglas de la arquitectura:

1. **El dominio no conoce la tecnología.** Las reglas de veredicto y la aritmética no importan FastAPI, ADK ni OpenSearch (arquitectura hexagonal).
2. **El agente solo lee.** Ninguna herramienta que use un LLM escribe datos.
3. **El código recoge las evidencias.** Se guardan al volver de cada herramienta, no a partir de lo que diga el modelo.
4. **Todo dato oficial se guarda con su fecha de consulta.** Los organismos revisan sus series y Eurostat no conserva versiones anteriores.
5. **Las fuentes son intercambiables.** El corpus abierto del TFM y un futuro archivo propio de un periódico implementan la misma interfaz.

## 4. Hitos

| Hito | Título | Depende de | Esfuerzo | ¿En el MVP? |
|---|---|---|---|---|
| 1 | Definir qué se verifica y cómo se decide | — | 30 h | Sí |
| 2 | Montar los cimientos: repositorio, contenedores e integración continua | 1 | 20 h | Sí |
| 3 | Construir el motor de cifras y datos oficiales | 2 | 50 h | Sí |
| 4 | Indexar el corpus y montar la búsqueda híbrida | 2 | 30 h | Reducido |
| 5 | Exponer las herramientas en un servidor MCP | 3 y 4 | 20 h | Sí |
| 6 | Orquestar los agentes con Google ADK | 5 | 35 h | Sí |
| 7 | Crear la API, la persistencia y la auditoría | 2 y 6 | 28 h | Sí |
| 8 | Diseñar la interfaz de revisión del periodista | Contrato del 7 | 40 h | Sí |
| 9 | Evaluar la calidad y atacar el sistema | 6 y 7 | 30 h | Sí |
| 10 | Empaquetar, redactar la memoria y preparar la defensa | Todos | 30 h | Sí |
| | **Total** | | **313 h** | |

Las horas son una estimación orientativa para una persona con experiencia en Python. Incluyen unas 30 h para reunir y etiquetar los 120 casos del conjunto de oro, repartidas entre los hitos 1 y 3, pero no las del segundo anotador. Conviene recalibrarlas al acabar el hito 3.

**Camino crítico:** 1 → 2 → 3 → 5 → 6 → 7 → 9 → 10. El hito 8 puede empezar en cuanto esté cerrado el contrato de la API, con respuestas simuladas.

### Qué recortar si falta tiempo, por este orden

1. Historial, exportación y búsqueda de verificaciones previas.
2. Hemeroteca simulada: basta con las notas metodológicas.
3. Eurostat: el INE es suficiente para demostrar el flujo.
4. Entrada por URL: pegar texto cubre el caso de uso y elimina un riesgo.

**No recortar** el comparador, la validación de citas, la decisión humana auditada ni la evaluación. Son lo que distingue este TFM de un chatbot con RAG.

## 5. Requisitos del máster

| Requisito | Dónde se demuestra |
|---|---|
| Al menos un MCP | Hito 5 |
| Al menos un agente con Google ADK | Hito 6 |
| RAG | Hito 4 |
| TDD | Todos. El mejor ejemplo está en el hito 3 |
| Aplicación en contenedores | Hitos 2 y 10 |
| Backend en Python y frontend en Vue.js | Hitos 7 y 8 |

## 6. Decisiones que debes tomar tú

1. **Proveedor del modelo.** ADK encaja de forma natural con Gemini. Antes de enviar texto sin publicar, revisa las condiciones de uso de datos del plan contratado.
2. **Temas del catálogo de indicadores.** Propongo empleo, precios, población y vivienda.
3. **Fecha de entrega y horas semanales.** Con eso se puede convertir la tabla en un calendario.

## 7. Versiones comprobadas

Instaladas y probadas el 15 de diciembre de 2026 con Python 3.13:

| Paquete | Versión | Aviso |
|---|---|---|
| `google-adk` | 2.16.1 | `Workflow` sustituye a `SequentialAgent` y `ParallelAgent` |
| `mcp` | 2.3.0 | `FastMCP` ahora se llama `MCPServer`. Muchos tutoriales usan el nombre antiguo |
| `pydantic` | 2.14.4 | — |

Fija estas versiones en el fichero de bloqueo y no las subas a mitad de un hito.

## 8. Fuentes

- ADK 2.0, cambios y migración: https://adk.dev/2.0/adk-python/
- Especificación MCP, buenas prácticas de seguridad: https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices.md
- API JSON del INE: https://ine.es/dyngs/DAB/es/index.htm?cid=1100
- API de Eurostat: https://ec.europa.eu/eurostat/en/web/user-guides/data-browser/api-data-access/api-introduction
- Búsqueda híbrida con RRF en OpenSearch: https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/rrf/
- CheckThat! 2026, tarea 2 (afirmaciones numéricas, con datos en español): https://arxiv.org/html/2602.09516v1
- OWASP Top 10 para aplicaciones LLM 2026: https://genai.owasp.org/
- Artículo 50 del Reglamento de IA: https://artificialintelligenceact.eu/es/transparency-rules-article-50/
- Paro juvenil a cierre de 2024: https://www.eldiario.es/1_b71555
- Nota de prensa de la EPA, cuarto trimestre de 2024: https://www.ine.es/dyngs/Prensa/es/EPA4T24.htm
