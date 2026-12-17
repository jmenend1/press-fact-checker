# Hito 8. Diseñar la interfaz de revisión del periodista

**Depende de:** contrato del hito 7 · **MVP:** sí

## Objetivo

Que un periodista con prisa entienda la evidencia y decida con criterio propio. La interfaz debe ahorrarle tiempo sin empujarle a aceptar lo que diga la máquina.

## Puntos del hito

### 8.1 Pantalla de entrada

Un cuadro de texto grande, un botón «Verificar» y un ejemplo que se carga con un clic. Incluye el aviso de no pegar información confidencial.

### 8.2 Pantalla de revisión

```
┌──────────────────────────────┬─────────────────────────────────────┐
│ TEXTO                        │ AFIRMACIÓN 1 DE 3                   │
│                              │ «El paro juvenil bajó un 10 %       │
│ El ministro aseguró que      │  en 2024»                           │
│ ▌el paro juvenil bajó un     │                                     │
│ ▌10 % en 2024▐ ① ◐           │ DATOS OFICIALES                     │
│ y que ▌la inflación…▐ ② ✓    │ Lectura          4.º trim.  Media   │
│                              │ Nº de parados    -9,7 % Sí  Sin dato│
│                              │ Tasa, variación  -12,6 % No Sin dato│
│                              │ Tasa, puntos     -3,6 pt No Sin dato│
│                              │ INE, EPA 2024 · consultado hoy      │
│                              │                                     │
│                              │ CONTEXTO                            │
│                              │ [1] Qué mide la EPA…                │
│                              │                                     │
│                              │ NO SE HA PODIDO COMPROBAR           │
│                              │ A qué indicador y periodo se refería│
│                              │ Las medias anuales de 2024          │
│                              │                                     │
│                              │ ─────────────────────────────────   │
│                              │ PROPUESTA DE LA IA                  │
│                              │ ◐ Mayormente cierto                 │
│                              │ Baja en las lecturas del 4.º        │
│                              │ trimestre, pero el 10 % solo cuadra │
│                              │ en el número de parados.            │
│                              │ Confianza baja: faltan las medias   │
│                              │ anuales.                            │
│                              │                                     │
│                              │ [Aceptar]  [Corregir]  [Descartar]  │
└──────────────────────────────┴─────────────────────────────────────┘
```

Cada lectura muestra el dato y si cuadra: «Sí», «Casi», «No» o «Sin dato». Si el periodo es ambiguo, hay una columna por cada forma del periodo. Si el texto fija una lectura, esa fila se señala. Si no, todas tienen el mismo peso visual. En comparaciones y récords sin cifra, la tabla muestra los valores que se comparan.

La propuesta es siempre uno de los cinco veredictos, sin condiciones del tipo «Cierto si…». Los matices van en el motivo.

### 8.3 Orden de la ficha

1. Afirmación literal.
2. Datos oficiales y cálculo.
3. Contexto a favor y en contra.
4. Lo que no se pudo comprobar. Si la frase atribuía una causa, se avisa aquí de que no se ha verificado.
5. Propuesta de la IA, con confianza y motivo. «No verificable» muestra solo el motivo.
6. Decisión.

**La propuesta va después de las evidencias, a propósito.** Si el veredicto aparece primero, la persona tiende a buscar solo lo que lo confirma.

### 8.4 Decisión sin atajos peligrosos

- Los tres botones tienen el mismo peso visual y ninguno viene preseleccionado.
- No existe «Aceptar todo».
- «Corregir» pide el nuevo veredicto y un motivo breve.
- Tras decidir, la ficha muestra quién decidió y permite rectificar.

### 8.5 Progreso y estados

Cada pantalla tiene diseñados todos sus estados: vacío, cargando, parcial, sin afirmaciones, abstención, error y sin conexión.

### 8.6 Historial y exportación *(extra)*

Lista con búsqueda y filtros. La exportación incluye evidencias, fecha de consulta y quién decidió, con las reglas del punto 8.9.

### 8.7 Prueba con personas

Entre 3 y 5 periodistas, 30 minutos cada uno y 3 afirmaciones, **una de ellas con una propuesta equivocada a propósito**. Se mide el tiempo, si encuentran la fuente y, sobre todo, si detectan el error. Es el dato más valioso para la memoria. Al terminar se les explica el ejercicio.

### 8.8 Avisar de que no se han abierto fuentes

Si el periodista acepta sin haber abierto ninguna fuente de la ficha, se le avisa antes de guardar: «No has abierto ninguna fuente de esta ficha». Puede continuar, pero queda registrado. El hito 9 mide con qué frecuencia ocurre.

### 8.9 Transparencia sobre el uso de IA

**Qué dice la norma.** El artículo 50.4 del Reglamento de IA, aplicable desde el 2 de agosto de 2026, obliga a quien usa un sistema de IA que genera texto publicado para informar sobre asuntos de interés público a avisar de que el texto es artificial. Hay una excepción: no hace falta avisar si el texto ha pasado una revisión humana o un control editorial y una persona física o jurídica tiene la responsabilidad editorial de la publicación (considerando 134). Cuando hay que avisar, el aviso debe ser claro, distinguible y accesible, como tarde en el primer contacto con el contenido (artículo 50.5).

**Decisión.** El sistema se diseña para que siempre se cumpla la excepción. No se exige un aviso al lector, pero:

1. **Nada sale sin decisión humana.** Solo se exportan las afirmaciones aceptadas o corregidas. Las descartadas y las que no tienen decisión no salen.
2. **La responsabilidad editorial se puede identificar.** Cada ficha exportada lleva quién decidió, cuándo y el medio responsable, que se configura en la aplicación.
3. **La revisión es real.** Las decisiones no tienen atajos (punto 8.4) y aceptar sin abrir fuentes genera un aviso (punto 8.8). Una aprobación automática no cumpliría la excepción.
4. **Aviso voluntario.** La exportación puede incluir la línea «Verificación asistida por IA y revisada por la redacción». El medio la activa o la desactiva; viene activada por defecto, porque cuesta poco y da confianza al lector.
5. **Dentro de la aplicación**, todo texto generado se presenta como «Propuesta de la IA», con texto e icono.

**Límites.** Es un análisis para el TFM, no un asesoramiento jurídico. Antes de usarlo en un medio real conviene contrastarlo con las directrices de la Comisión sobre el artículo 50 y con el servicio jurídico del medio. El sistema tampoco puede impedir que alguien copie una propuesta a mano y la publique sin decidir. Eso queda en manos del medio y de sus normas internas.

## Arquitectura

```
frontend/src/
├── api/            cliente generado desde OpenAPI y conexión SSE
├── stores/         Pinia: session, factCheck
├── components/
│   ├── HighlightedText.vue
│   ├── ClaimReport.vue
│   ├── ReadingsTable.vue
│   ├── EvidenceItem.vue
│   ├── VerdictBadge.vue
│   └── DecisionPanel.vue
└── views/          SubmitView, ReviewView, HistoryView
```

- Vue 3, TypeScript estricto y Pinia.
- El estado se reconstruye siempre desde la API: al recargar no se pierde nada.
- Los componentes reciben datos y emiten eventos. Solo las vistas hablan con los almacenes.
- **Detalle técnico:** Python cuenta caracteres Unicode y JavaScript unidades UTF-16. Un emoji antes de la afirmación desplaza el resaltado. Hay que convertir las posiciones en un único punto, con su test.

## Validaciones de seguridad

| Riesgo | Validación |
|---|---|
| Código malicioso en textos o evidencias (XSS) | `v-html` prohibido con una regla de `eslint`. Todo se pinta como texto |
| Enlaces peligrosos | Solo `https:`, con `rel="noopener noreferrer"` y el dominio visible |
| Carga de recursos externos | Política CSP estricta, sin código en línea ni terceros |
| Suplantación por marcos | `frame-ancestors 'none'` |
| Sesión robada | Nada sensible en `localStorage`. La sesión va en una cookie `HttpOnly` |
| Datos tras cerrar sesión | Se vacían los almacenes y la caché |
| Instrucciones en la exportación | Se escapan Markdown y HTML al generar el fichero |

## Tests unitarios

**Componentes (Vitest):**

- `HighlightedText` marca la frase exacta, también con emojis, tildes y afirmaciones repetidas.
- `VerdictBadge` muestra siempre texto e icono, no solo color.
- `ClaimReport` sitúa las evidencias antes que la propuesta.
- `ClaimReport` no muestra confianza si la propuesta es «No verificable».
- `ReadingsTable` señala la lectura fijada y, si no la hay, no destaca ninguna.
- `DecisionPanel` no permite corregir sin motivo ni enviar dos veces.
- `DecisionPanel` avisa al aceptar sin haber abierto ninguna fuente, y permite continuar.
- La exportación de una afirmación corregida muestra el veredicto del periodista, no el de la propuesta.
- La exportación incluye quién decidió, cuándo y el medio, y la línea de aviso solo si está activada.
- Una evidencia con `<script>` se muestra como texto.
- El almacén ignora eventos repetidos y ordena los que llegan desordenados.

**Extremo a extremo (Playwright), con la API simulada:**

1. Pegar texto, ver el progreso, abrir una ficha y aceptar.
2. Corregir un veredicto y ver el cambio tras recargar.
3. Perder la conexión y recuperarla sin duplicar fichas.
4. Completar el flujo solo con el teclado.

**Accesibilidad:** `axe` sin errores graves en todas las vistas y estados.

## UX/UI

### Veredictos

| Veredicto | Icono | Color de referencia |
|---|---|---|
| Cierto | ✓ | Verde |
| Mayormente cierto | ◐ | Verde azulado |
| Engañoso | ! | Ámbar |
| Falso | ✕ | Rojo |
| No verificable | ? | Gris |

«No verificable» no se presenta como un fallo, sino como un resultado honesto.

### Accesibilidad (WCAG 2.2, nivel AA)

- Contraste de 4,5:1 en texto y de 3:1 en iconos y bordes.
- El color nunca es la única señal.
- Navegación completa con teclado y foco visible.
- El progreso se anuncia a los lectores de pantalla sin interrumpir.
- Uso correcto con zoom del 200 % y con animaciones reducidas.

### Lenguaje

- «Propuesta de la IA», nunca «Resultado» ni «Veredicto final».
- Frases cortas, sin jerga técnica: «fragmento del INE», no «chunk».
- Cifras en formato español y fechas completas.

### Adaptación

El uso principal es en escritorio. En móvil, el texto y la ficha se muestran en pestañas y se puede decidir, aunque no es la vista prioritaria.

## Criterios de aceptación

- [ ] El flujo completo funciona con la API real.
- [ ] Se puede usar entero con teclado y sin errores graves de `axe`.
- [ ] Desde la ficha se llega a la fuente original con un clic.
- [ ] Todos los estados del punto 8.5 están implementados.
- [ ] Ninguna afirmación sale de la aplicación sin una decisión humana que nombre a quien decidió.
- [ ] Prueba con usuarios hecha y con los tres cambios principales aplicados.

## Riesgo principal

Dedicar el tiempo a la apariencia y dejar los estados de error para el final. En una demo en directo, lo que se ve cuando algo falla importa más.
