# ADR-002. `Workflow` de ADK 2.x en lugar de `SequentialAgent`

**Estado:** aceptada · **Fecha:** 19 de diciembre de 2026

## Contexto

El README proponía encadenar los agentes con `SequentialAgent` y `ParallelAgent`. En ADK 2.x ambas clases están obsoletas y se eliminarán.

## Opciones

1. **Mantener las clases obsoletas.** Hay más ejemplos publicados, pero obliga a migrar más adelante.
2. **`Workflow`**, con nodos y aristas. Permite mezclar agentes y funciones de código en el mismo grafo.
3. **Orquestar a mano**, sin ADK. No cumple el requisito del máster.

## Decisión

`Workflow`, con `google-adk` 2.16.1. La estructura se probó con modelos simulados el 15 de diciembre de 2026 (hito 6).

## Consecuencias

- Los pasos deterministas, como validar citas, son nodos de código y no agentes.
- Muchos tutoriales usan la versión anterior y no sirven de referencia.
- La dependencia se añade en el hito 6, con la versión fijada. No se actualiza a mitad de un hito.
