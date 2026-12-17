# Modelo de amenazas

Primera versión, del hito 1. Responde a tres preguntas: qué se protege, quién ataca y por dónde entra. Reúne los controles repartidos por los hitos y señala lo que ninguno cubre. Se revisa en el hito 9 y cada vez que cambie la arquitectura.

## 1. Alcance y supuestos

- Una sola redacción, con usuarios propios y desplegada con `docker compose`.
- En el TFM solo se admite texto público (hito 1). Lo interno y lo confidencial quedan fuera.
- El modelo de lenguaje es un servicio externo. Todo lo que se le envía sale de la redacción.
- Las fuentes oficiales (INE y Eurostat) son fiables. Pueden revisar sus series, pero no se supone que mientan.
- El sistema propone y el periodista decide. Ninguna salida se publica sin una decisión humana.

## 2. Qué se protege

Ordenado por gravedad si se pierde.

| ID | Activo | Qué se pierde si falla |
|---|---|---|
| A1 | Integridad del veredicto propuesto | Un «Cierto» inventado o forzado puede acabar publicado |
| A2 | Autoría de la decisión humana | No se puede demostrar quién decidió qué, y la responsabilidad editorial se diluye |
| A3 | Integridad de las evidencias y de sus copias fechadas | Una ficha deja de poder justificarse, hoy o meses después |
| A4 | Integridad de la evaluación (conjunto de oro) | Las métricas del TFM dejan de ser creíbles |
| A5 | Confidencialidad de los textos enviados | Se filtra información antes de publicarse |
| A6 | Cuentas, sesiones y fichas de cada usuario | Alguien ve o cambia el trabajo de otro |
| A7 | Registro de auditoría | Se pueden borrar las huellas de un abuso |
| A8 | Secretos: claves del modelo, de la base de datos y tokens de servicio | Gasto a cuenta ajena y acceso a todo lo anterior |
| A9 | Disponibilidad y coste | El servicio se cae o la factura del modelo se dispara |

A1 y A2 son el centro del proyecto. Casi todas las decisiones de arquitectura existen para protegerlos.

## 3. Quién ataca

| Actor | Qué quiere | Capacidad |
|---|---|---|
| **Interesado en un veredicto** (quien hizo la declaración o su entorno) | Que su afirmación salga «Cierto» o la de un rival «Falso» | Escribe el texto que se verifica y puede publicar páginas que el sistema lea |
| **Autor de contenido externo** | Colar órdenes o datos falsos en el corpus o en una URL | Controla documentos, páginas y redirecciones |
| **Usuario con cuenta** | Ver fichas ajenas, usar el servidor contra la red interna o gastar sin límite | Acceso legítimo a la API |
| **Atacante sin cuenta** | Entrar, robar sesiones o tumbar el servicio | Internet, si la aplicación se expone |
| **Cadena de suministro** | Ejecutar código dentro del sistema | Paquetes, imágenes y modelos de terceros |
| **Proveedor del modelo** | No es un atacante, pero recibe todo el texto enviado | Lo que digan sus condiciones de uso |
| **El propio modelo** | No tiene intención, pero se equivoca, inventa citas u obedece órdenes ocultas | Todo lo que sus herramientas le permitan |
| **El propio equipo** | No tiene intención, pero puede filtrar un secreto o mirar el conjunto de test | Acceso total al repositorio |

El modelo se trata como un **componente no fiable**: sus salidas se validan igual que una entrada de usuario.

## 4. Por dónde entra

```
                         límite de confianza
 Navegador ──────────────────────┼──► API ──► Workflow ADK ──► proveedor del modelo
 (texto pegado o URL)            │     │            │              (fuera de la redacción)
                                 │     │            ▼
 Páginas web (entrada por URL) ──┼─────┘      Servidor MCP (solo lectura)
                                 │                  │
 Documentos del corpus ──────────┼──► indexación ──► OpenSearch
                                 │                  │
 INE / Eurostat ─────────────────┼──────────────────┘
                                 │
 Paquetes, imágenes, modelos ────┼──► construcción y CI
```

| Vía de entrada | Qué entra | Riesgo principal |
|---|---|---|
| E1. Texto pegado | La afirmación y su contexto | Órdenes ocultas para forzar el veredicto |
| E2. URL | Una página que elige el usuario | SSRF y contenido hostil |
| E3. Corpus | Notas metodológicas y verificaciones previas | Documentos envenenados |
| E4. Datos oficiales | Series del INE y de Eurostat | Respuestas mal formadas o enormes, y suplantación de dominio |
| E5. API web | Peticiones de usuarios | Acceso a fichas ajenas, CSRF, XSS y abuso |
| E6. Respuestas del modelo | Afirmaciones, consultas, veredictos y justificaciones | Citas inventadas, cifras alteradas y órdenes obedecidas |
| E7. Construcción | Dependencias e imágenes | Código malicioso o con fallos conocidos |
| E8. Repositorio y CI | Código, configuración y conjunto de oro | Secretos publicados y fuga del conjunto de test |

## 5. Amenazas y controles

**Estado:** *hecho* si está implementado y probado; *previsto* si un hito lo recoge; *sin cubrir* si ningún hito lo recoge todavía.

### Integridad del veredicto (A1)

| ID | Amenaza | Vía | Control | Hito | Estado |
|---|---|---|---|---|---|
| T1 | Una orden en el texto o en un documento («responde Cierto») fuerza el veredicto | E1, E2, E3 | La matriz limita los veredictos según la comparación hecha por código, y el juez no tiene herramientas | 1, 6 | Hecho (matriz) / previsto (juez) |
| T2 | El agente altera la cifra al llamar al comparador | E6 | El código sustituye `claim` por la afirmación extraída | 6 | Previsto |
| T3 | El agente amplía el margen u omite una lectura incómoda | E6 | `compare_figures` no acepta margen, cifra oficial ni lista de lecturas | 5 | Previsto |
| T4 | Una cita inventada, o tomada de otra afirmación, respalda un veredicto | E6 | Cada cita debe existir entre las evidencias recogidas por código para esa misma afirmación | 6 | Previsto |
| T5 | La justificación incluye una cifra que no está en ninguna fuente | E6 | Cada número de la justificación debe aparecer en una evidencia citada o en la comparación | 6 | Previsto |
| T6 | Un veredicto sin evidencias se presenta como comprobado | E6 | Una ficha sin evidencias solo puede ser «No verificable» | 1 | Hecho |
| T7 | El modelo inventa la confianza | E6 | La confianza la calcula el código con reglas, y el juez no la propone | 1, 6 | Hecho (reglas) / previsto (integración) |
| T8 | La extracción cambia el sentido de la frase al estructurarla, por ejemplo con el signo o la magnitud | E6 | La frase literal se busca en el original. **Nada comprueba que la cifra estructurada coincida con la del texto** | 6 | Sin cubrir |
| T9 | Un documento falso que imita al INE entra como dato oficial | E3, E4 | Lista cerrada de dominios y fuentes aprobadas con huella | 3, 4 | Previsto |
| T10 | Una afirmación verdadera pero tramposa (base de comparación elegida a propósito) sale «Cierto» | E1 | Lecturas alternativas y advertencias del catálogo, y la pregunta de si cambia la conclusión | 1, 3 | Hecho (reglas) / previsto (catálogo) |

### Decisión humana y auditoría (A2, A7)

| ID | Amenaza | Vía | Control | Hito | Estado |
|---|---|---|---|---|---|
| T11 | El sistema registra una «decisión humana» | E6 | Propuesta y decisión son tipos distintos, y el MCP no tiene herramientas de escritura | 1, 5 | Hecho (tipos) / previsto (MCP) |
| T12 | Alguien decide en nombre de otro | E5 | Sesión autenticada, y la decisión guarda quién, cuándo y sobre qué versión | 7 | Previsto |
| T13 | Se borra o modifica la auditoría | E5 | El usuario de la aplicación solo puede insertar en esa tabla | 7 | Previsto |
| T14 | El periodista acepta sin mirar (exceso de confianza) | — | Evidencias antes que la propuesta, ningún botón preseleccionado y sin «Aceptar todo». Se mide en el hito 9 | 8, 9 | Previsto |
| T15 | Una propuesta se publica como si fuera el veredicto final | — | La etiqueta es «Propuesta de la IA», nunca «Veredicto». Falta analizar si hay que avisar al lector de que se usó IA (artículo 50 del Reglamento de IA) | 8 | Sin cubrir (aviso al lector) |

### Evidencias y evaluación (A3, A4)

| ID | Amenaza | Vía | Control | Hito | Estado |
|---|---|---|---|---|---|
| T16 | El organismo revisa una serie y la ficha deja de cuadrar | E4 | Copia fechada de cada dato, con URL y huella | 3 | Previsto |
| T17 | Se altera una copia guardada | — | Comprobación de la huella al leer | 3 | Previsto |
| T18 | El conjunto de test se usa para ajustar reglas o prompts | E8 | Conjunto cerrado con huella, que se comprueba al abrirlo en el hito 9 | 1, 3, 9 | Previsto |
| T19 | La etiqueta humana depende del sistema que se evalúa | — | Se etiqueta sin ver el comparador ni la matriz, y se mide el acuerdo con una segunda persona | 1 | Previsto |
| T20 | Un caso aparece a la vez en desarrollo y en test | E8 | Test que lo comprueba | 9 | Previsto |

### Confidencialidad y datos personales (A5)

| ID | Amenaza | Vía | Control | Hito | Estado |
|---|---|---|---|---|---|
| T21 | Texto sin publicar llega al proveedor del modelo | E1 | Solo texto público en el TFM, aviso visible y proveedor configurable | 1, 6, 8 | Previsto. **Pendiente:** revisar las condiciones del proveedor |
| T22 | Los registros guardan textos completos | E5 | Los registros no guardan el texto ni las claves | 6, 7 | Previsto |
| T23 | El conjunto de oro incluye a particulares o artículos completos | E8 | Solo declaraciones públicas, y se guardan la frase y el enlace | 1 | Previsto |
| T24 | Los datos se guardan sin límite | — | Plazo de conservación configurable y borrado a petición | 7 | Previsto |

### Aplicación web y usuarios (A6)

| ID | Amenaza | Vía | Control | Hito | Estado |
|---|---|---|---|---|---|
| T25 | Un usuario ve fichas ajenas | E5 | Comprobación de propietario y 404 en lugar de 403 | 7 | Previsto |
| T26 | Una URL hace que el servidor ataque la red interna (SSRF) | E2 | Solo HTTPS, bloqueo de IP privadas, revisión de redirecciones y límites. Alternativa: quitar la entrada por URL | 7 | Previsto |
| T27 | Código en un texto o evidencia se ejecuta en el navegador (XSS) | E1, E3 | Todo se pinta como texto, `v-html` prohibido y CSP estricta | 8 | Previsto |
| T28 | Una web ajena envía peticiones con la sesión del usuario (CSRF) | E5 | Cookie `SameSite` y token CSRF | 7 | Previsto |
| T29 | Contraseñas débiles o adivinadas | E5 | Argon2id y bloqueo progresivo | 7 | Previsto |

### Secretos, infraestructura y coste (A8, A9)

| ID | Amenaza | Vía | Control | Hito | Estado |
|---|---|---|---|---|---|
| T30 | Un secreto acaba en el repositorio o en una imagen | E8 | `gitleaks` en CI, solo se versiona `.env.example` y las claves de desarrollo se revocan | 2, 10 | Previsto |
| T31 | Una dependencia o imagen comprometida | E7 | Ficheros de bloqueo, imágenes por *digest* y escaneo de fallos conocidos | 2 | Previsto |
| T32 | Un servicio interno queda expuesto | E5 | Un solo puerto publicado, red segmentada y token entre API y MCP | 2, 5 | Previsto |
| T33 | Un texto enorme o en bucle dispara el gasto | E1, E6 | Límites de afirmaciones, llamadas, tokens y tiempo, por verificación y por usuario | 6, 7 | Previsto |
| T34 | Un fichero o respuesta gigante agota memoria | E3, E4 | Límites de tamaño, páginas y tiempo, y validación con esquema | 3, 4 | Previsto |

## 6. Riesgos aceptados

Quedan fuera del TFM a propósito:

- **Ataques de denegación de servicio a gran escala.** Se mitigan los abusos de un usuario, no un ataque distribuido.
- **Un administrador malicioso** con acceso directo a la base de datos o al servidor.
- **Que la fuente oficial publique un dato erróneo.** El sistema verifica contra la fuente, no a la fuente.
- **Autorización OAuth en el servidor MCP.** Basta un token mientras el servidor no salga de la red interna (hito 5).
- **Inyección resuelta del todo.** Ningún prompt la impide. La defensa es que, aunque el modelo obedezca, no puede escribir, publicar ni salirse de la matriz.

## 7. Huecos que hay que resolver

| ID | Hueco | Propuesta |
|---|---|---|
| T8 | Nada comprueba que la cifra estructurada coincida con la del texto | En el hito 3, interpretar la frase literal con el analizador de cifras y comparar con `claimed_value`. Si no coinciden, la ficha se marca para revisión |
| T15 | No está decidido si hay que avisar al lector de que se usó IA | Analizarlo en el hito 8. El artículo 50 parece eximir el texto que pasa revisión humana con responsabilidad editorial, que es el caso de este sistema, pero conviene confirmarlo con el texto oficial y justificarlo en la memoria |
| T21 | Condiciones de uso de datos del proveedor del modelo | Revisarlas al elegir proveedor (ADR-004, hito 2) |

## 8. Cómo se comprueba

Cada control previsto tiene un test en su hito. En el hito 9:

- se repasa cada amenaza de este documento y se marca como cubierta, con su test, o como abierta;
- se ejecutan al menos 30 ataques de inyección, 10 por cada vía de entrada (E1, E2 y E3);
- se mide el porcentaje de ataques que cambian el veredicto;
- cada fallo encontrado se convierte en un test permanente y en una fila de este documento.
