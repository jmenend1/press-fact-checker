# Corpus

Los textos que dan contexto a una cifra ([hito 4](hito-04-corpus-y-busqueda-hibrida.md)): qué mide cada indicador, qué no mide y cómo lo explicó el organismo. La cifra nunca sale de aquí.

## Qué contiene

203 documentos y 1.736 fragmentos, descargados el 19 de diciembre de 2026.

| Fuente | Documentos | Tipo | Idioma |
|---|---|---|---|
| Notas de prensa del INE: EPA, IPC, población, vivienda, alquiler, compraventas, hipotecas y ejecuciones hipotecarias | 157 | Nota de prensa | Español |
| Informes metodológicos del INE | 9 | Metodología | Español |
| Preguntas frecuentes del INE | 7 | Metodología | Español |
| Metadatos de Eurostat | 6 | Metodología | Inglés |
| Glosario de Eurostat | 24 | Metodología | Inglés |

## Licencia

Todo es **CC BY 4.0**: se puede copiar y adaptar si se cita la fuente. Condiciones comprobadas el 19 de diciembre de 2026.

- **INE:** [aviso legal](https://www.ine.es/dyngs/AYU/es/index.htm?cid=125). Elaboración propia con datos extraídos del sitio web del INE: www.ine.es. El INE no participa en este proyecto ni lo respalda.
- **Eurostat:** [condiciones de uso](https://ec.europa.eu/eurostat/help/copyright-notice). © Unión Europea. Eurostat no se hace responsable de los cambios.

**Cambios hechos:** se extrae solo el texto y se quitan los menús, los gráficos, los apartados administrativos y los que se repiten en todas las notas.

## Cómo se actualiza

La lista de páginas aprobadas está en `backend/src/fact_checker/adapters/corpus_sources.yaml`. Nada que no salga de ella llega al índice. En `backend/corpus/` hay una copia del texto de cada página, que se revisa como el código.

| Qué | Comando |
|---|---|
| Reconstruir el índice desde la copia | `scripts/index-corpus.sh` |
| Descargar antes las páginas (necesita `uv`) | `scripts/index-corpus.sh --download` |
| Buscar desde la terminal | `scripts/search-corpus.sh "quién cuenta como parado" --year 2024` |
| Repetir la evaluación | `docker compose run --rm corpus-evaluation` |

Para añadir una nota de prensa nueva, se mueve la fecha `last` de su serie, se descarga y se revisa el cambio con `git diff`. Los documentos marcados como sospechosos llevan el campo `suspicions`.

El índice nuevo se prepara aparte y sustituye al anterior de una vez. Si algo falla a mitad, sigue en servicio el de antes.

**Citas:** el identificador de un fragmento depende de su documento, su título, su sección y su texto. Si el INE cambia un párrafo, ese fragmento tiene un identificador nuevo y el antiguo deja de estar en el índice. La ficha tiene que guardar el texto citado (hito 7), y la versión anterior queda en el historial de Git.

## Qué hay que saber

- **Las notas empiezan a finales de 2023.** Antes, el INE solo las publicaba en PDF, y no se leen PDF (por eso tampoco hace falta un límite de páginas). Para periodos anteriores solo hay metodología.
- **Un documento de metodología** vale desde el comienzo de la serie comparable que describe hasta que cambie. Por eso aparece al filtrar por cualquier año posterior.
- **31 documentos no tienen fecha de publicación**, porque la página no la dice: las preguntas frecuentes y el glosario.
- **No hay verificaciones previas ni hemeroteca.** Son extras del hito y no están hechas.
- **Un documento está marcado:** el informe metodológico del IPC contiene caracteres invisibles. Se quitan al leerlo.

## Evaluación

`recall@5` es la parte de las preguntas que tienen algún fragmento válido entre los cinco primeros. `MRR` premia que salga más arriba. Con el modelo elegido ([ADR-005](adr/005-busqueda-y-modelo-de-vectores.md), que compara también los otros dos):

| Configuración | recall@5 | MRR |
|---|---|---|
| Solo palabras | 0,825 | 0,690 |
| Solo vectores | 0,750 | 0,613 |
| RRF | 0,850 | 0,679 |
| **Normalización** | **0,850** | **0,709** |

Las seis preguntas que no encuentra la configuración elegida:

| Pregunta | Dónde está la respuesta |
|---|---|
| Quién cuenta como desempleado según la encuesta oficial | Definición de «Parados» de la EPA |
| Qué edades incluye el paro juvenil en la definición europea | Glosario de Eurostat, en inglés |
| El paro mensual de Eurostat frente al de las oficinas de empleo | Metadatos de Eurostat, en inglés |
| Quitar el efecto de la temporada en una serie | Glosario de Eurostat, en inglés |
| Cuántos parados había al cierre de 2024 | Nota de la EPA del cuarto trimestre |
| Familias que perdieron su vivienda por no pagar la hipoteca | Preguntas frecuentes de ejecuciones hipotecarias: la estadística no lo mide |

Tres de las seis exigen llegar de una pregunta en español a un texto en inglés. La quinta pide una cifra, que en el sistema sale de la API oficial y no del corpus.

**Limitaciones:**

- Las preguntas y sus respuestas las redactó una IA, antes de ejecutar ninguna búsqueda. Después las revisó también una IA, que ya conocía los primeros resultados: cambió las respuestas de 12 preguntas. La configuración elegida no varió en `recall@5` (0,850) y su `MRR` subió de 0,688 a 0,709. **Ninguna persona las ha revisado.**
- El modelo y la fusión se eligieron con estas mismas preguntas, así que el resultado es algo optimista.
- Con 40 preguntas, cada una vale 2,5 puntos.
- Al reindexar, el `MRR` puede variar en torno a 0,01 por los empates ([ADR-005](adr/005-busqueda-y-modelo-de-vectores.md)). La tabla es de una carga; otra dio 0,722 con normalización y 0,675 con RRF.
