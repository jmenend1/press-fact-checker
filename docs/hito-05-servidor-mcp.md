# Hito 5. Exponer las herramientas en un servidor MCP

**Depende de:** hitos 3 y 4 · **MVP:** sí

## Objetivo

Ofrecer a los agentes un conjunto pequeño de herramientas bien descritas, que solo leen y que otro cliente MCP podría reutilizar sin cambios.

## Puntos del hito

### 5.1 Definir el catálogo de herramientas

| Herramienta | Devuelve |
|---|---|
| `search_indicator(text)` | Candidatos del catálogo, con su definición y advertencias |
| `get_official_data(indicator_id, period, territory)` | Valores, unidad, URL y fecha de consulta |
| `compare_figures(claim, indicator_id)` | Tabla de lecturas, `ComparisonResult` y señal `conclusion_changes` |
| `search_evidence(query, period, source_type)` | Hasta 5 fragmentos con identificador |
| `search_previous_fact_checks(claim)` | Casos parecidos ya publicados *(extra)* |

Cambios respecto al README:

- **Sale `record_verdict`.** Guardar la decisión es cosa del periodista, a través de la API.
- **Entra `search_indicator`.** Separa «entender a qué se refiere» de «pedir el dato».
- **`compare_figures` ya no recibe la cifra oficial.** La obtiene el servidor. Si la pasara el agente, podría copiarla mal.
- **`compare_figures` recibe la afirmación estructurada**, no valores sueltos. Las reglas del hito 1 necesitan más que la cifra y el periodo.

Campos de `claim`, con los nombres del hito 1:

| Campo | Contenido | Obligatorio |
|---|---|---|
| `type` | `point_value`, `change`, `comparison` o `record` | Sí |
| `claimed_value` | Decimal en texto, sin abreviar y con signo: `"2600000"`, `"-10"` | En valor puntual, y en variación si no hay `relation` |
| `precision` | Decimal en texto: `"100000"`, `"1"` | Si hay `claimed_value` |
| `qualifier` | `almost`, `more_than`, `less_than` o `about` | No |
| `magnitude` | `absolute_value`, `rate`, `relative_change`, `point_difference` o `ratio` (veces) | Sí, salvo que sea ambigua o sea una variación sin cifra |
| `period` | Periodo de la afirmación | Sí |
| `baseline_period` | Periodo de partida | En variación y récord, salvo que sea ambiguo |
| `territory` | Código del territorio | Sí |
| `comparison_target` | Código del territorio con el que se compara | En comparación |
| `relation` | `less_than`, `greater_than`, `lowest` o `highest`; en variación sin cifra, `rises`, `falls`, `keeps_rising` o `keeps_falling` | En comparación, récord y variación sin cifra |
| `ambiguous_fields` | Campos que el texto no aclara. Puede ir vacío | Sí |

- **Lectura fijada:** lo está si ni el indicador, ni `magnitude`, ni `period` aparecen en `ambiguous_fields`. Si no, se comparan `indicator_id`, sus lecturas alternativas y, si el periodo es ambiguo, cada una de sus formas (hito 3).
- **Qué no se puede pasar:** ni la cifra oficial, ni el margen, ni la lista de lecturas. Los pone el servidor, para que el agente no pueda ampliar el margen ni omitir una lectura.
- **Copia fiel:** el servidor no guarda estado y no puede saber si el agente ha cambiado la afirmación. El workflow del hito 6 sustituye `claim` por la que se extrajo antes de cada llamada.

Ejemplo con el caso guía:

```json
{
  "indicator_id": "unemployed_under_25",
  "claim": {
    "type": "change",
    "claimed_value": "-10",
    "precision": "1",
    "period": "2024",
    "baseline_period": "2023",
    "territory": "ES",
    "ambiguous_fields": ["indicator", "magnitude", "period"]
  }
}
```

Devuelve `status: ok` y las seis lecturas: tres indicadores o magnitudes, cada uno con el cuarto trimestre y con la media anual. El resultado es `PARTIAL`, porque el número de parados del cuarto trimestre cuadra y la tasa no. `conclusion_changes` depende de las medias anuales.

### 5.2 Escribir las descripciones pensando en el modelo

Cada descripción explica cuándo usar la herramienta, cuándo no y un ejemplo. Son parte del comportamiento del sistema, así que se versionan y se prueban.

### 5.3 Normalizar las respuestas

Todas tienen la misma forma: `status` (`ok`, `no_data`, `ambiguous` o `error`), `data`, `evidence` y `message`. «Sin datos» es una respuesta correcta, no un error.

En `compare_figures`, que haya varias lecturas no es `ambiguous`: se comparan todas y el estado es `ok`. Solo devuelve `no_data` si el resultado es `NO_DATA`, y la tabla indica qué lectura no tiene dato.

### 5.4 Asignar identificadores de evidencia

Cada dato o fragmento sale con un `evidence_id` que crea el servidor. Es la única forma válida de citar algo en el resto del sistema.

### 5.5 Documentar el uso desde otros clientes

Una página que explica cómo conectar el servidor a otro cliente MCP. Demuestra en la defensa que el protocolo aporta algo frente a una función interna.

## Arquitectura

```
Agente ADK ──(Streamable HTTP, red interna)──► Servidor MCP
                                                  │
                                        capa fina, sin lógica
                                                  │
                                     casos de uso (hitos 3 y 4)
```

- Las herramientas tienen pocas líneas: validan, llaman al caso de uso y dan formato.
- Transporte **Streamable HTTP**. El transporte SSE antiguo de MCP está obsoleto. No hay que confundirlo con el SSE que usa la API para avisar al navegador, que es correcto.
- `search_evidence` usa `OpenSearchEvidenceSearcher` con el usuario de solo lectura. El servidor pasa a necesitar el modelo de vectores: hay que construirlo con los paquetes del corpus y subir su límite de memoria, hoy de 512 MB.
- El servidor no guarda estado entre llamadas, en línea con la especificación del 28 de julio de 2026.

Punto de partida comprobado con `mcp` 2.3.0:

```python
from mcp.server.mcpserver import MCPServer   # en la versión 1.x se llamaba FastMCP

mcp = MCPServer("fact-checker")

@mcp.tool()
def get_official_data(indicator_id: str, period: str, territory: str) -> dict:
    """Obtiene un dato oficial. Úsala después de search_indicator."""
    ...
```

## Validaciones de seguridad

| Riesgo | Validación |
|---|---|
| Exceso de permisos del agente (OWASP LLM03:2026) | Ninguna herramienta escribe. Un test recorre el catálogo y falla si aparece una no aprobada |
| Acceso desde fuera | Sin puerto publicado, con token de servicio y validación de las cabeceras `Host` y `Origin` |
| Token reutilizado de otro servicio | El servidor solo acepta tokens emitidos para él y no los reenvía |
| Parámetros maliciosos | Esquemas cerrados: listas de valores, longitudes máximas y rechazo de campos extra |
| Abuso o bucles | Límite de llamadas por verificación y tiempo máximo por herramienta |
| Contenido externo tomado como orden | Los fragmentos viajan en un campo `untrusted_content`, separado de los metadatos |
| Fugas en los errores | El mensaje al agente es genérico y el detalle va al registro interno |

Si algún día el servidor se abre a Internet, el token fijo no basta: habría que implantar la autorización OAuth que define MCP.

## Tests unitarios

**De contrato:**

- El catálogo contiene exactamente las herramientas aprobadas.
- El esquema de cada herramienta coincide con el guardado. Si cambia, el test obliga a revisarlo.
- Toda respuesta cumple el formato común.
- Todo dato devuelto lleva `evidence_id`, URL y fecha.

**De comportamiento:**

- Un indicador inexistente devuelve `no_data`, no una excepción.
- `search_indicator("paro juvenil")` devuelve `ambiguous`, con dos candidatos.
- `compare_figures` con el caso guía devuelve seis lecturas y `PARTIAL`.
- Si falta el dato de una lectura, la tabla la muestra como «sin dato» y el resultado no cambia a `COMPATIBLE`.
- Si faltan datos obligatorios para el tipo, como `precision` en una variación, devuelve `error` y dice cuál.
- Una comparación con `relation` y sin cifra es válida.
- Una variación sin cifra es válida con un sentido y se rechaza sin él.
- Un periodo no publicado devuelve `no_data` y explica el motivo.
- Una caída del INE devuelve `error` sin mostrar detalles internos.

**De seguridad:**

- Sin token, o con un token incorrecto, la petición se rechaza.
- Un `indicator_id` como `../../etc/passwd` o una URL se rechaza.
- `compare_figures` rechaza campos extra, como una cifra oficial o un margen.
- Superar el límite de llamadas corta la verificación.

```python
async def test_catalog_contains_only_approved_tools(mcp_client):
    names = {t.name for t in (await mcp_client.list_tools()).tools}
    assert names == APPROVED_TOOLS
```

## UX/UI

El servidor no tiene pantalla, pero condiciona lo que se puede mostrar:

- Cada herramienta tiene un texto de progreso en lenguaje normal: «Consultando la EPA en el INE…».
- El campo `message` se redacta para el periodista, no para un programador.
- El estado `ambiguous` incluye las opciones, para que la interfaz pueda preguntar «¿te refieres al número de parados o a la tasa?».

## Criterios de aceptación

- [ ] Las cuatro herramientas básicas funcionan desde el inspector de MCP.
- [ ] Un segundo cliente MCP puede usarlas sin tocar el código.
- [ ] Todos los tests de contrato y seguridad están en verde.
- [ ] El servidor no es accesible desde fuera de la red interna.
- [ ] Cada herramienta tiene descripción, ejemplo y texto de progreso.

## Riesgo principal

Meter lógica en las herramientas. Si un test de negocio necesita arrancar el servidor MCP, esa lógica está en el sitio equivocado.
