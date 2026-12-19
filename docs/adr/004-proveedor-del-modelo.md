# ADR-004. Proveedor del modelo

**Estado:** aceptada · **Fecha:** 19 de diciembre de 2026

## Contexto

El proveedor recibe todo el texto que se verifica (amenaza T21). Aunque sean declaraciones públicas, las de cargos identificados son datos personales. Sus condiciones se revisan antes del primer envío.

## Opciones

1. **Gemini API** (Google AI Studio), con plan de pago.
2. **Gemini en Google Cloud** (la plataforma que se llamaba Vertex AI), con el punto de acceso `eu`.
3. **Modelo abierto en local.** Nada sale del equipo, pero el portátil de la defensa tendría que ejecutarlo junto a OpenSearch.

## Las seis preguntas

Condiciones consultadas el 19 de diciembre de 2026.

| Pregunta | Gemini API, de pago | Gemini en Google Cloud |
|---|---|---|
| ¿Usa los datos para entrenar o mejorar sus productos? | No [1] | No, sin permiso del cliente [3] |
| ¿Los pueden leer personas? | Solo empleados autorizados, si se detecta un posible abuso [2] | Igual [4] |
| ¿Cuánto tiempo guarda los registros y para qué? | Todas las peticiones, **55 días**, para detectar abusos y por obligación legal [2] | Solo las sospechosas, hasta **90 días**. En los modelos «Frontier», cualquiera, hasta 30 días [4] |
| ¿Dónde se procesan? ¿Hay contrato de encargado? | En cualquier país donde Google tenga instalaciones. Con contrato de encargado [1] | Con el punto de acceso `eu`, dentro de la Unión Europea [5]. Con contrato de encargado (CDPA) [3] |
| ¿Qué exige para usuarios del Espacio Económico Europeo? | Usar los servicios de pago [1] | Es un servicio de pago de Google Cloud. La restricción anterior es de las condiciones de Gemini API |
| ¿Qué funciones guardan datos aparte? | Búsqueda y mapas de Google, 30 días, e Interactions API [6] | Búsqueda de Google, 3 días; mapas, 30 días; Interactions API; y caché, hasta 24 horas [3] |

Las dos dudas del hito 2 quedan resueltas: Gemini API guarda los registros 55 días, y la región solo se puede fijar en Google Cloud.

## Decisión

**Gemini en Google Cloud, con el punto de acceso `eu`.** Es la única opción de las dos de Google que mantiene el procesamiento en la Unión Europea, y no registra por defecto todas las peticiones.

Configuración obligatoria:

- Un modelo de la familia Gemini 3 o posterior, porque los anteriores no funcionan con el punto de acceso `eu` [7]. Se descartan los marcados como «Frontier».
- Nunca el punto de acceso global, que puede procesar en cualquier país [5].
- Sin búsqueda ni mapas de Google. Un test del hito 6 lo comprueba.
- Sin Interactions API. Si hiciera falta, siempre con `store=false`, porque guarda las conversaciones por defecto [3].
- Caché desactivada en el proyecto [3].

## Consecuencias

- Hace falta un proyecto de Google Cloud con facturación activa antes del hito 6.
- El modelo concreto se elige en el hito 6, entre los disponibles en `eu`.
- Cambiar de proveedor afecta solo al adaptador de `FactChecker`.
- Las condiciones se vuelven a consultar antes de la prueba con periodistas (hito 8).

## Pendiente antes del primer envío

- [ ] Crear el proyecto de Google Cloud con facturación activa.
- [ ] Aceptar el contrato de encargado del tratamiento (CDPA).
- [ ] Desactivar la caché en el proyecto.

Es un análisis para el TFM, no un asesoramiento jurídico.

## Fuentes

1. Condiciones de Gemini API, en vigor desde el 23 de marzo de 2026: https://ai.google.dev/gemini-api/terms
2. Supervisión de abusos en Gemini API: https://ai.google.dev/gemini-api/docs/usage-policies
3. Retención de datos en Google Cloud: https://docs.cloud.google.com/gemini/platform/resources/zero-data-retention
4. Supervisión de abusos en Google Cloud: https://docs.cloud.google.com/gemini/platform/models/safety/abuse-monitoring
5. Residencia de datos: https://docs.cloud.google.com/gemini/platform/resources/data-residency
6. Retención de datos en Gemini API: https://ai.google.dev/gemini-api/docs/zdr
7. Funciones disponibles por punto de acceso: https://docs.cloud.google.com/gemini/platform/resources/supported-capabilities
