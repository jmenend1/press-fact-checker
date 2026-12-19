# ADR-005. Búsqueda híbrida con normalización y `multilingual-e5-small`

**Estado:** aceptada · **Fecha:** 19 de diciembre de 2026

## Contexto

La búsqueda en el corpus combina palabras y vectores. Hay que elegir el modelo de vectores, que se ejecuta en local, y la forma de fusionar las dos listas. El portátil de la defensa tiene que poder con todo.

## Opciones

Medidas con las [40 preguntas](../../evaluation/data/retrieval-questions.yaml) sobre los 1.736 fragmentos del [corpus](../corpus.md).

**recall@5**

| Configuración | `multilingual-e5-small` | `multilingual-e5-base` | `bge-m3` |
|---|---|---|---|
| Solo palabras | 0,825 | 0,825 | 0,825 |
| Solo vectores | 0,750 | 0,750 | 0,875 |
| RRF | 0,850 | 0,800 | 0,875 |
| **Normalización** | **0,850** | 0,850 | 0,925 |

**MRR**

| Configuración | `multilingual-e5-small` | `multilingual-e5-base` | `bge-m3` |
|---|---|---|---|
| Solo palabras | 0,690 | 0,690 | 0,690 |
| Solo vectores | 0,613 | 0,663 | 0,748 |
| RRF | 0,679 | 0,688 | 0,756 |
| **Normalización** | **0,709** | 0,708 | 0,768 |

**Coste**

| | `multilingual-e5-small` | `multilingual-e5-base` | `bge-m3` |
|---|---|---|---|
| Tamaño del modelo | 0,47 GB | 1,11 GB | 2,27 GB |
| Vector de una consulta, con 4 núcleos | 6 ms | 12 ms | 36 ms |
| Indexar el corpus, con 16 núcleos | 29 s | Sin medir | 5 min 44 s |

## Decisión

**`multilingual-e5-small` y normalización** (`min_max` y media aritmética, sin pesos ajustados).

- Supera el 0,80 que pide el hito.
- La normalización queda por delante en los tres modelos. Con el elegido empata con RRF en `recall@5`, pero coloca la respuesta más arriba.
- `bge-m3` acierta 3 preguntas más de 40 (eran 2 antes de revisar las respuestas). Es poca diferencia para una muestra tan pequeña y no compensa un modelo casi cinco veces mayor. Si la búsqueda se queda corta al evaluar el sistema completo (hito 9), es la primera alternativa.

## Consecuencias

- El modelo va dentro de la imagen del indexador, con la revisión fijada y su huella comprobada. No se descarga nada al ejecutar.
- Cambiar de modelo obliga a reindexar. El nombre del índice depende del modelo, así que los vectores de dos modelos no se mezclan.
- Con 40 preguntas, cada una vale 2,5 puntos de `recall@5`. La tabla sirve para descartar opciones, no para ordenar las que están cerca.
- El `MRR` cambia en torno a 0,01 de una carga a otra con los mismos vectores: con `multilingual-e5-small`, entre 0,709 y 0,722 con normalización y entre 0,675 y 0,679 con RRF. OpenSearch desempata por el orden interno de los documentos, que depende de cómo una sus segmentos. El `recall@5` no cambió en ninguna de las cargas en que se comparó. No se fuerza un orden fijo: mueve un puesto en alguna pregunta y no cambia la decisión.
- La búsqueda solo por palabras ya llega a 0,825: en este corpus, la mejora de la híbrida es pequeña.
- ONNX Runtime envía datos de uso a Microsoft si no se le indica lo contrario. Se desactiva en el código, con un test que lo comprueba, y los contenedores no tienen salida a Internet.
