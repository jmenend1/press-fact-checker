# Hito 1. Definir qué se verifica y cómo se decide

**Depende de:** nada · **MVP:** sí

## Objetivo

Dejar por escrito las reglas editoriales del sistema antes de programar: qué afirmaciones acepta, qué significa cada veredicto y con qué casos se medirá. Si dos personas no llegan al mismo veredicto con estas reglas, un agente tampoco lo hará.

## Puntos del hito

### 1.1 Delimitar las afirmaciones verificables

| Tipo | Ejemplo | ¿Entra? |
|---|---|---|
| Valor puntual | «Hay 2,6 millones de parados» | Sí |
| Variación | «El paro juvenil bajó un 10 % en 2024», «el precio no paró de subir» | Sí |
| Comparación | «Madrid tiene menos paro que la media» | Sí |
| Récord o posición | «La tasa más baja desde 2008» | Sí, si la serie cubre el periodo |
| Predicción | «El paro bajará al 8 % en 2028» | No |
| Causa | «El paro bajó gracias a la reforma» | No. Se verifica solo la parte numérica |
| Opinión | «Es un dato excelente» | No |

Una frase con varias afirmaciones se separa: «el paro es del 10 %, el más bajo desde 2008» son dos, un valor y un récord. Si se verifica la parte numérica de una frase causal, la ficha avisa de que la causa no se ha comprobado.

### 1.2 Definir los campos de una afirmación

`literal_text`, `type`, `indicator`, `claimed_value`, `precision`, `qualifier`, `magnitude`, `period`, `baseline_period`, `territory`, `population`, `comparison_target`, `relation`, `ambiguous_fields`, `text_date` y `speaker`.

Campos que conviene precisar:

- `precision`: unidad de la última cifra que dijo la persona. En «2,6 millones» es 100.000; en «10 %», 1.
- `qualifier`: matiz de la cifra («casi», «más de», «menos de», «unos»).
- `comparison_target`: con qué se compara, por ejemplo «la media nacional».
- `relation`: sentido de la comparación o del récord («menos que», «la más baja») o de una variación sin cifra («subió», «no paró de subir»).
- `ambiguous_fields`: campos que el texto no aclara.
- `text_date`: fecha del texto. Sirve para resolver expresiones como «el último trimestre».

No todos los tipos necesitan lo mismo:

| Tipo | Campos propios obligatorios |
|---|---|
| Valor puntual | `claimed_value`, `precision` |
| Variación | `baseline_period` y, además, `claimed_value` con `precision` o, si no hay cifra, `relation` |
| Comparación | `comparison_target`, `relation`. La cifra es opcional |
| Récord o posición | `baseline_period` (desde cuándo), `relation`. La cifra es opcional |

Si el texto no dice el periodo de partida, la afirmación no se rechaza: `baseline_period` se marca como ambiguo. Ocurre a menudo, como en «tenemos 38.000 parados más». Sin los demás campos de la tabla no hay nada que comparar y la afirmación se rechaza.

La **magnitud** se anota siempre y separa lo que más se confunde:

- valor absoluto (personas, euros);
- tasa (%);
- variación relativa (%);
- diferencia en puntos porcentuales;
- veces: el dato final dividido entre el inicial.

Las **veces** se anotan como se dicen: «multiplicar por ocho» y «ocho veces más» son 8; «el doble», 2, todas con precisión 1; «la mitad» es 0,5, con precisión 0,1. No se convierten en porcentaje.

En una variación sin cifra, la magnitud no es ambigua: el sentido es el mismo en todas.

Si el texto no aclara un campo, se marca como **ambiguo**. No se rellena por intuición. Un campo ambiguo no lleva por sí solo a «No verificable»: si el catálogo permite enumerar las lecturas razonables, se comparan todas (punto 1.4).

### 1.3 Fijar la escala de veredictos

| Veredicto | Regla operativa |
|---|---|
| **Cierto** | La afirmación coincide con el dato oficial, con el redondeo que usó quien habla, en la lectura que fija el texto o en todas las razonables. No falta contexto relevante |
| **Mayormente cierto** | La cifra se desvía poco, solo cuadra en alguna lectura o le falta un matiz, pero la conclusión no cambia |
| **Engañoso** | La cifra cuadra o se acerca en alguna lectura, pero la definición, la base de comparación o el periodo elegidos llevan a una conclusión equivocada |
| **Falso** | El dato oficial contradice la afirmación en todas las lecturas razonables |
| **No verificable** | No hay dato oficial comparable, o la afirmación es tan ambigua que no se pueden enumerar sus lecturas |

En el código, los valores de `Verdict` van en inglés y la interfaz muestra la etiqueta en español: `TRUE`, `MOSTLY_TRUE`, `MISLEADING`, `FALSE` y `UNVERIFIABLE`, en el mismo orden de la tabla.

### 1.4 Crear la matriz de veredictos admisibles

El código compara la cifra y limita lo que el agente puede proponer.

**Paso 1. Enumerar las lecturas.** Son razonables el indicador identificado y sus lecturas alternativas del catálogo, para el periodo y el territorio de la afirmación. Si el texto nombra el indicador, la magnitud y el periodo sin ambigüedad («la tasa de paro del cuarto trimestre»), esa es la **lectura fijada**. Si no, ninguna es la principal: ni el código ni el agente eligen una.

**Paso 2. Comparar cada lectura.** Primero se comprueba si la cifra es compatible, es decir, si el dato oficial redondea a lo declarado: la diferencia no supera la mitad de la precisión. En valores absolutos y en veces, la precisión que se aplica no pasa del 10 % de la cifra dicha. Sin ese tope, 600.000 «redondearía» a «un millón». Si no es compatible, se considera cercana cuando tiene el mismo signo (en veces, si está al mismo lado de 1) y la diferencia no supera este margen:

> margen = el mayor entre el **mínimo de la magnitud** y la **precisión declarada**, esta última con un tope del 10 % del dato oficial

| Magnitud | Mínimo del margen |
|---|---|
| Valor absoluto | 2 % del dato oficial |
| Tasa | 0,2 puntos |
| Variación relativa | 0,3 puntos |
| Diferencia en puntos porcentuales | 0,2 puntos |
| Veces | 2 % del dato oficial |

Son valores iniciales. Se ajustan con los casos de desarrollo, nunca con los de test. Ejemplos con cifras ilustrativas:

| Declarado | Oficial | Margen | Resultado |
|---|---|---|---|
| «bajó un 10 %» | 9,7 % | — | Compatible: redondea a 10 |
| «bajó un 9 %» | 9,7 % | 0,97 puntos | Cercana |
| «subió un 2,0 %» | 2,2 % | 0,3 puntos | Cercana |
| «2,5 millones» | 2,6 millones | 100.000 | Cercana |
| «49 millones» | 47 millones | 1 millón | Incompatible |
| «un millón» | 1,04 millones | — | Compatible: con el tope, la precisión es 100.000 |
| «un millón» | 600.000 | 60.000 | Incompatible |
| «el doble» | 1,85 veces | 0,185 veces | Cercana |
| «el doble» | 1,6 veces | 0,16 veces | Incompatible |

Casos especiales:

- **«Casi» y «menos de»:** compatible si el dato queda por debajo de la cifra. Con «casi», además, dentro del margen.
- **«Más de»:** compatible si el dato supera la cifra.
- **«Unos»:** lo cercano cuenta como compatible.
- **Comparaciones y récords sin cifra:** compatible si el orden o la posición se cumple en los datos oficiales e incompatible si no. Un empate con los decimales publicados es «cercana». Si la serie no cubre todo el periodo, no hay dato comparable.
- **Variaciones sin cifra («subió», «bajó»):** compatible si el dato final se mueve en ese sentido respecto al de partida, «cercana» si no varía con los decimales publicados e incompatible si va en sentido contrario.
- **Variaciones sin interrupción («no paró de subir»):** además, cada dato del periodo se compara con el del mismo momento del año anterior. Es compatible si todos van en ese sentido y «cercana» si el total lo cumple, pero algún año no.

**Paso 3. Combinar las lecturas.** Se aplica la primera fila que se cumpla:

| `ComparisonResult` | Cuándo se da | Veredictos que el agente puede proponer |
|---|---|---|
| `NO_DATA` | Falta el dato de la lectura fijada. Sin lectura fijada: falta alguno y ninguna de las demás cuadra ni se acerca | No verificable |
| `COMPATIBLE` | Compatible en la lectura fijada o, si no la hay, en todas | Cierto, Mayormente cierto, Engañoso |
| `CLOSE` | Cercana en la lectura fijada o, si no la hay, todas son compatibles o cercanas | Mayormente cierto, Engañoso |
| `PARTIAL` | Compatible o cercana solo en alguna lectura | Mayormente cierto, Engañoso |
| `INCOMPATIBLE` | Incompatible en todas las lecturas con dato | Falso |

«No verificable» siempre está permitido.

**Paso 4. Elegir entre los admisibles.** La **conclusión cambia** si, en alguna lectura razonable o al aplicar una advertencia del catálogo, ocurre algo de esto:

1. Cambia el sentido: lo que se dice que baja, sube o no varía.
2. Se invierte el orden de la comparación o deja de cumplirse el récord.
3. El dato oficial, en la misma unidad que la cifra declarada, es más del doble o menos de la mitad.

Con esa respuesta se decide:

| ¿Cambia la conclusión? | Situación | Veredicto |
|---|---|---|
| Sí | `COMPATIBLE`, `CLOSE` o `PARTIAL` | Engañoso |
| No | `CLOSE` o `PARTIAL` | Mayormente cierto |
| No | `COMPATIBLE`, pero el texto omite una advertencia del catálogo que le afecta | Mayormente cierto |
| No | `COMPATIBLE`, sin advertencias omitidas | Cierto |

«Contexto relevante» significa exactamente eso: una advertencia del catálogo que afecta a la afirmación y que el texto no menciona.

**Caso guía.** «El paro juvenil bajó un 10 % en 2024» no fija la lectura: no aclara el indicador, la magnitud ni el periodo. «En 2024» puede comparar el cuarto trimestre con el de 2023 o la media anual con la de 2023. Por eso hay seis lecturas: número de parados, variación de la tasa y diferencia en puntos, cada una con los dos periodos.

- **Con los datos del cuarto trimestre:** cuadra en número de parados (-9,7 %), pero no en la tasa (-12,7 % o -3,6 puntos). El resultado es `PARTIAL`. El paro baja en las tres lecturas y, solo con ellas, la conclusión no cambiaría.
- **Con las medias anuales**, confirmadas en el hito 3 con las series del INE: el número de parados baja un 2,7 %, y la tasa, un 7,6 % o 2,2 puntos. Ninguna cuadra, y el 2,7 % es menos de la mitad del 10 % declarado. Por la regla 3 del paso 4, la conclusión cambia: **Engañoso**.
- **Confianza:** **media**, porque hay seis lecturas con dato y ninguna fijada.

### 1.5 Definir la confianza con reglas

Se aplica el nivel más bajo cuya condición se cumpla:

| Nivel | Condición |
|---|---|
| **Alta** | Indicador, periodo y territorio exactos, y una sola lectura razonable o fijada por el texto |
| **Media** | Hay varias lecturas sin una fijada, o hubo que agregar datos oficiales, por ejemplo para obtener una media anual |
| **Baja** | Falta el dato de alguna lectura razonable, o el dato oficial no coincide del todo en definición o población |

«No verificable» no lleva confianza: muestra el motivo. Si solo hay evidencia textual, sin serie oficial, el veredicto es «No verificable» y los textos se enseñan como contexto.

No se muestra un porcentaje, porque nada garantiza que un «87 %» dicho por un LLM signifique algo.

### 1.6 Empezar el conjunto de oro

- 120 afirmaciones: **40 de desarrollo** y **80 de test**.
- En este hito se recogen los 40 de desarrollo y 20 de test. Los 60 restantes se recogen en el hito 3 (punto 3.7).
- Al menos 12 casos por veredicto en el test.
- Guardar por caso: texto, campos, veredicto, serie oficial, enlace, fecha de consulta y razonamiento.
- Las etiquetas las pone una persona, nunca una IA: el sistema también la usa, y los errores compartidos no se verían. Se aplican las definiciones del punto 1.3 y las preguntas del paso 4 **sin ver el resultado del comparador ni de la matriz**. Si no, la evaluación premiaría a la configuración que usa la matriz.
- Hay un solo anotador. Al menos dos semanas después de la primera ronda, vuelve a etiquetar 30 casos **de desarrollo**, en otro orden y sin ver sus primeros veredictos. Se mide la constancia entre las dos rondas con la kappa de Cohen y se informa de su intervalo de confianza, que con 30 casos es amplio. Si queda por debajo de 0,6, se reescriben las reglas y se repite el etiquetado.
- **Limitación:** esto mide si una persona aplica las reglas siempre igual, no si otra llegaría al mismo veredicto. Se declara en la memoria. Si aparece una segunda persona, se mide también el acuerdo entre las dos.
- Los casos de test no se usan para ajustar reglas, márgenes ni prompts. El conjunto se cierra al completarse y no se ejecuta hasta el hito 9.

## Arquitectura

En este hito se define el **núcleo del dominio**, sin ninguna dependencia técnica:

```
domain/
├── claim.py          Claim, Magnitude, Period
├── evidence.py       Evidence (dato oficial o fragmento)
├── comparison.py     Reading, ComparisonResult
├── verdict.py        Verdict, Confidence, matriz de admisibles
└── report.py         Report, VerdictProposal, HumanDecision
```

Basta con un proyecto Python mínimo con `pytest`. El hito 2 lo integra en `backend/src/fact_checker/domain/`. La obtención de datos y el comparador completo llegan en el hito 3; aquí se fijan los tipos, la combinación de lecturas y la matriz.

Decisión clave: `VerdictProposal` (la hace el sistema) y `HumanDecision` (la toma el periodista) son **tipos distintos**. Nunca comparten campo ni tabla.

## Validaciones de seguridad

| Riesgo | Validación |
|---|---|
| Datos personales en el conjunto de oro | Solo declaraciones públicas. Se excluyen particulares |
| Material con derechos de autor | Se guarda la frase y el enlace, no el artículo completo |
| Texto sin publicar enviado a terceros | Clasificar las entradas: público, interno y confidencial. El TFM solo admite público |
| Amenazas no previstas | [Modelo de amenazas](modelo-de-amenazas.md): qué se protege, quién ataca y por dónde entra |

## Tests unitarios

Son los primeros del proyecto y se escriben antes que el código:

- Una afirmación sin magnitud se marca como ambigua, y eso no la convierte en «No verificable».
- Una comparación sin cifra es válida; sin `comparison_target`, no.
- Una variación sin cifra es válida si indica el sentido.
- Un periodo con fin anterior al inicio se rechaza.
- La matriz no admite «Cierto» si la comparación es incompatible.
- «No verificable» se admite con cualquier resultado y no lleva confianza.
- Sin lectura fijada, si unas lecturas cuadran y otras no, el resultado es `PARTIAL` y no admite «Cierto».
- Si falta el dato de la lectura fijada, el resultado es `NO_DATA`.
- Una ficha sin evidencias solo puede ser «No verificable».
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

- [x] [Guía de verificación](guia-de-verificacion.md) con reglas y dos ejemplos por veredicto.
- [x] Combinación de lecturas y matriz de veredictos implementadas y con tests en verde.
- [ ] 40 casos de desarrollo completos y al menos 20 de test recogidos.
- [ ] Constancia del anotador entre las dos rondas medida y documentada, con su limitación.
- [x] Primera versión del [modelo de amenazas](modelo-de-amenazas.md).

## Riesgo principal

Querer cubrir demasiados temas. Es mejor verificar bien cuatro temas que regular todos.
