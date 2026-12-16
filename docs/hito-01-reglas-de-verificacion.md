# Hito 1. Definir qué se verifica y cómo se decide

**Depende de:** nada · **Esfuerzo:** 16 h · **MVP:** sí

## Objetivo

Dejar por escrito las reglas editoriales del sistema antes de programar: qué afirmaciones acepta, qué significa cada veredicto y con qué casos se medirá. Si dos personas no llegan al mismo veredicto con estas reglas, un agente tampoco lo hará.

## Puntos del hito

### 1.1 Delimitar las afirmaciones verificables

| Tipo | Ejemplo | ¿Entra? |
|---|---|---|
| Valor puntual | «Hay 2,6 millones de parados» | Sí |
| Variación | «El paro juvenil bajó un 10 % en 2024» | Sí |
| Comparación | «Madrid tiene menos paro que la media» | Sí |
| Récord o posición | «La tasa más baja desde 2008» | Sí, si la serie cubre el periodo |
| Predicción | «El paro bajará al 8 % en 2028» | No |
| Causa | «El paro bajó gracias a la reforma» | No. Se verifica solo la parte numérica |
| Opinión | «Es un dato excelente» | No |

### 1.2 Definir los campos de una afirmación

`literal_text`, `type`, `indicator`, `claimed_value`, `magnitude`, `period`, `baseline_period`, `territory`, `population` y `speaker`.

La **magnitud** es obligatoria y separa lo que más se confunde:

- valor absoluto (personas, euros);
- tasa (%);
- variación relativa (%);
- diferencia en puntos porcentuales.

Si el texto no aclara un campo, se marca como **ambiguo**. No se rellena por intuición.

### 1.3 Fijar la escala de veredictos

| Veredicto | Regla operativa |
|---|---|
| **Cierto** | La cifra coincide con el dato oficial, con el redondeo que usó quien habla, y no falta contexto relevante |
| **Mayormente cierto** | El sentido y el orden de magnitud son correctos. La cifra se desvía poco y la conclusión no cambia |
| **Engañoso** | La cifra existe, pero la definición, la base de comparación o el periodo elegidos llevan a una conclusión equivocada |
| **Falso** | El dato oficial contradice la afirmación en todas las lecturas razonables |
| **No verificable** | No hay dato oficial, o la afirmación es demasiado ambigua para elegir una lectura |

En el código, los valores de `Verdict` van en inglés y la interfaz muestra la etiqueta en español: `TRUE`, `MOSTLY_TRUE`, `MISLEADING`, `FALSE` y `UNVERIFIABLE`, en el mismo orden de la tabla.

### 1.4 Crear la matriz de veredictos admisibles

El código compara la cifra y limita lo que el agente puede proponer:

| Resultado de la comparación | Veredictos que el agente puede proponer |
|---|---|
| Compatible en la lectura principal | Cierto, Mayormente cierto, Engañoso |
| Cercana (dentro del margen) | Mayormente cierto, Engañoso |
| Solo compatible en otra lectura | Mayormente cierto, Engañoso |
| Incompatible en todas las lecturas | Falso |
| Sin dato comparable | No verificable |

«No verificable» siempre está permitido. Propuesta inicial para «cercana»: desviación relativa de hasta el 5 %. Se ajusta con los casos de desarrollo, nunca con los de test.

### 1.5 Definir la confianza con reglas

| Nivel | Condición |
|---|---|
| **Alta** | Indicador, periodo y territorio exactos, y una sola lectura razonable |
| **Media** | Hubo que elegir entre lecturas o transformar el dato |
| **Baja** | Solo hay evidencia textual, sin serie oficial |

No se muestra un porcentaje, porque nada garantiza que un «87 %» dicho por un LLM signifique algo.

### 1.6 Empezar el conjunto de oro

- 120 afirmaciones: **40 de desarrollo** y **80 de test**.
- Al menos 12 casos por veredicto en el test.
- Guardar por caso: texto, campos, veredicto, serie oficial, enlace, fecha de consulta y razonamiento.
- Una segunda persona etiqueta al menos 30 casos sin ver el primer veredicto. Se mide el acuerdo con la kappa de Cohen. Si queda por debajo de 0,6, se reescriben las reglas.
- El conjunto de test se cierra y no se consulta hasta el hito 9.

## Arquitectura

En este hito se define el **núcleo del dominio**, sin ninguna dependencia técnica:

```
domain/
├── claim.py          Claim, Magnitude, Period
├── evidence.py       Evidence (dato oficial o fragmento)
├── comparison.py     ComparisonResult
├── verdict.py        Verdict, Confidence, matriz de admisibles
└── report.py         Report, VerdictProposal, HumanDecision
```

Decisión clave: `VerdictProposal` (la hace el sistema) y `HumanDecision` (la toma el periodista) son **tipos distintos**. Nunca comparten campo ni tabla.

## Validaciones de seguridad

| Riesgo | Validación |
|---|---|
| Datos personales en el conjunto de oro | Solo declaraciones públicas. Se excluyen particulares |
| Material con derechos de autor | Se guarda la frase y el enlace, no el artículo completo |
| Texto sin publicar enviado a terceros | Clasificar las entradas: público, interno y confidencial. El TFM solo admite público |
| Amenazas no previstas | Primer modelo de amenazas: qué se protege, quién ataca y por dónde entra |

## Tests unitarios

Son los primeros del proyecto y se escriben antes que el código:

- Una afirmación sin magnitud se marca como ambigua.
- Un periodo con fin anterior al inicio se rechaza.
- La matriz no admite «Cierto» si la comparación es incompatible.
- «No verificable» se admite con cualquier resultado.
- Una ficha sin evidencias no puede tener confianza alta.
- Una `VerdictProposal` no se puede usar donde se espera una `HumanDecision`.

```python
@pytest.mark.parametrize("result", list(ComparisonResult))
def test_unverifiable_is_always_admissible(result):
    assert Verdict.UNVERIFIABLE in admissible_verdicts(result)

def test_incompatible_does_not_admit_true():
    admitted = admissible_verdicts(ComparisonResult.INCOMPATIBLE)
    assert Verdict.TRUE not in admitted
```

## UX/UI

- Hablar con dos o tres periodistas: cómo verifican hoy, cuánto tardan y qué les haría desconfiar.
- Dibujar el recorrido completo: pegar texto, revisar afirmaciones, leer evidencias y decidir.
- Redactar la frase que explica cada veredicto en lenguaje de redacción.
- Hacer un boceto en papel de la ficha y probar si se entiende sin explicaciones.

## Criterios de aceptación

- [ ] Guía de verificación con reglas y dos ejemplos por veredicto.
- [ ] Matriz de veredictos implementada y con tests en verde.
- [ ] 40 casos de desarrollo completos y al menos 20 de test recogidos.
- [ ] Acuerdo entre anotadores medido y documentado.
- [ ] Primera versión del modelo de amenazas.

## Riesgo principal

Querer cubrir demasiados temas. Es mejor verificar bien cuatro temas que regular todos.
