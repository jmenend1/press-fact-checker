# ADR-001. Arquitectura hexagonal

**Estado:** aceptada · **Fecha:** 19 de diciembre de 2026

## Contexto

Las reglas de veredicto son el centro del proyecto y tienen que poder probarse sin red, base de datos ni modelo. Las fuentes de datos y el proveedor del modelo pueden cambiar.

## Opciones

1. **Capas clásicas**, con la lógica sobre los modelos de la base de datos. Hay menos ficheros, pero las reglas dependen de la tecnología.
2. **Hexagonal.** El dominio no conoce nada de fuera y cada tecnología implementa un puerto.

## Decisión

Hexagonal: `api` y `mcp_server` → `adapters` → `application` → `domain`. Los puertos están en `application/ports.py`.

## Consecuencias

- El dominio se prueba en milisegundos y sin dobles.
- Cambiar una fuente o el proveedor del modelo afecta a un solo adaptador.
- Hay que traducir datos en las fronteras.
- Lo vigilan dos controles en la CI: `import-linter` comprueba el sentido de las capas, y `tests/contract/test_architecture.py`, que el dominio solo importe la biblioteca estándar.
