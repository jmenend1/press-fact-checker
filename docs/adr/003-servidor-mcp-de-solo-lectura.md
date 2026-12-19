# ADR-003. El servidor MCP es de solo lectura

**Estado:** aceptada · **Fecha:** 19 de diciembre de 2026

## Contexto

El README incluía una herramienta `record_verdict` en el servidor MCP. Con ella, un agente podría guardar una «decisión humana», por error o por una orden oculta en un texto (amenaza T11).

## Opciones

1. **Herramienta de escritura con confirmación.** La seguridad depende de que el modelo respete la confirmación.
2. **Solo lectura.** Las decisiones se guardan únicamente a través de la API, con un usuario autenticado.

## Decisión

Solo lectura. API y servidor MCP comparten código, pero son dos procesos con permisos distintos. El servidor MCP no recibe la contraseña de PostgreSQL ni está en su red.

## Consecuencias

- Aunque el modelo obedezca una orden oculta, no puede escribir ni publicar.
- Un fallo en el servidor MCP no da acceso a fichas ni decisiones.
- Hay un contenedor más que mantener.
