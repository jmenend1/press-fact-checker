# Hito 3. Construir el motor de cifras y datos oficiales

**Depende de:** hito 2 · **MVP:** sí

## Objetivo

Dada una afirmación ya estructurada, obtener el dato oficial y decir si la cifra cuadra, sin usar ningún LLM. Es el corazón del sistema y el mejor escaparate del TDD.

## Puntos del hito

### 3.1 Interpretar cifras en español

| Texto | Resultado |
|---|---|
| «1.234,5» | 1234,5 |
| «2,6 millones» | 2 600 000, con precisión de 100 000 |
| «un 10 %», «el diez por ciento» | 10 % |
| «3,6 puntos» | 3,6 puntos porcentuales |
| «casi 500.000», «más de 2 millones» | Valor con matiz: aproximado, mínimo |
| «uno de cada cuatro» | 25 % |
| «por ocho», «ocho veces más», «el doble», «la mitad» | 8, 8, 2 y 0,5 veces |

Se guardan por separado la cifra, la **precisión con la que habló la persona** y el matiz (`claimed_value`, `precision` y `qualifier`, del hito 1). «10 %» admite 9,7; «10,0 %» no.

### 3.2 Interpretar periodos

«En 2024», «el último trimestre», «desde 2008» o «en el último año». Las expresiones relativas se resuelven con la fecha del texto, no con la de hoy.

Si el periodo es ambiguo, se generan todas sus formas posibles según la frecuencia del indicador. Con un indicador trimestral, «en 2024» da dos: el cuarto trimestre frente al de 2023 y la media anual frente a la de 2023. Cada forma es una lectura más.

### 3.3 Crear el catálogo de indicadores

Entre 15 y 20 indicadores de cuatro temas, en un fichero YAML revisado a mano:

```yaml
- id: unemployed_under_25
  name: Parados menores de 25 años
  synonyms: [paro juvenil, desempleo juvenil]
  operation: EPA
  magnitude: absolute_value
  unit: personas
  frequency: quarterly
  location:
    source: INE
    table: 65332
    multiplier: 1000       # la EPA publica en miles
    series: {ES: [EPA387809, EPA387815]}   # de 16 a 19 años y de 20 a 24: se suman
  alternative_readings: [unemployment_rate_under_25]
  warnings:
    - El paro registrado del SEPE mide otra cosa.
    - Un trimestre no se compara con el anterior sin avisar de la estacionalidad.
```

`alternative_readings` es lo que permite detectar afirmaciones engañosas: enlaza los indicadores que el lenguaje corriente confunde.

### 3.4 Conectar con el INE y Eurostat

- **INE:** `https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/{series_code}?date=YYYYMMDD:YYYYMMDD`
- **Eurostat:** `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}`, en formato JSON-stat 2.0

Cada adaptador traduce la respuesta a un mismo objeto `OfficialData`. El resto del sistema no sabe de qué organismo viene.

### 3.5 Guardar una copia fechada de cada dato

Las series se revisan y Eurostat no conserva versiones anteriores. Cada consulta guarda valor, URL, fecha de consulta y huella del contenido. Así una ficha se puede justificar meses después aunque el organismo haya cambiado el dato.

### 3.6 Comparar todas las lecturas

El comparador aplica los pasos 1 a 3 del punto 1.4 del hito 1:

1. Enumera las lecturas razonables con `alternative_readings` y señala cuál fija el texto, si fija alguna. Nunca elige una por su cuenta.
2. Clasifica cada lectura como compatible, cercana, incompatible o sin dato.
3. Las combina en un único `ComparisonResult`.

Devuelve la tabla con todas las lecturas, ese resultado y una señal, `conclusion_changes`, que responde a las tres preguntas del paso 4 sobre los datos comparados. Valorar las advertencias del catálogo queda para el juez (hito 6).

Las comparaciones y los récords sin cifra siguen otro camino: se comprueba si el orden o la posición se cumple en la serie. Si la serie no cubre todo el periodo, no hay dato. Las variaciones sin cifra comprueban el sentido entre el dato de partida y el final. Si son sin interrupción («no paró de subir»), también el de cada dato frente al del año anterior.

Decisiones que se tomaron al programarlo:

- **«Desde 2008» no incluye 2008.** Quien dice «la más baja desde 2008» suele querer decir que entonces era igual o más baja. Se compara con todo lo posterior, pero la serie tiene que cubrir también 2008. «En un mes de agosto» solo se compara con otros agostos.
- **Un récord sin «desde cuándo»** se comprueba en toda la serie publicada, con confianza baja.
- **Las compraventas y las hipotecas se suman**, no se promedian. «En 2024» solo tiene una lectura: el total del año.
- **Los territorios se comparan por tasas o por números, sin mezclarlos.** Una comunidad siempre tiene menos parados que toda España.
- **Si falta el periodo de partida,** se comparan el mismo periodo del año anterior y el periodo inmediatamente anterior.
- **Las clasificaciones entre muchos países** («la mayor de la OCDE») no tienen dato.

Código probado:

```python
def change(initial: Decimal, final: Decimal, magnitude: Magnitude) -> Decimal:
    if magnitude in (Magnitude.POINT_DIFFERENCE, Magnitude.ABSOLUTE_VALUE):
        return final - initial
    if magnitude is Magnitude.RATE:
        raise ValueError("una tasa no es una variación")
    if initial == 0:
        raise ValueError("variación indefinida con base cero")
    if magnitude is Magnitude.RATIO:
        return final / initial
    # Con base negativa, dividir entre ella invertiría el sentido
    return (final - initial) / abs(initial) * 100

def effective_precision(claimed: Decimal, precision: Decimal, magnitude: Magnitude) -> Decimal:
    """Tope del 10 %: sin él, 600.000 redondearía a «un millón»."""
    if magnitude in (Magnitude.ABSOLUTE_VALUE, Magnitude.RATIO):
        return min(precision, abs(claimed) * Decimal("0.10"))
    return precision

def is_compatible(claimed: Decimal, official: Decimal, precision: Decimal) -> bool:
    """¿Redondea la cifra oficial a la declarada con la precisión que usó el hablante?"""
    return abs(claimed - official) <= precision / 2

# Mínimos del margen en puntos (hito 1). Se ajustan solo con los casos de desarrollo
MIN_MARGIN = {
    Magnitude.RATE: Decimal("0.2"),
    Magnitude.RELATIVE_CHANGE: Decimal("0.3"),
    Magnitude.POINT_DIFFERENCE: Decimal("0.2"),
}

def is_close(
    claimed: Decimal, official: Decimal, precision: Decimal, magnitude: Magnitude
) -> bool:
    """¿Se desvía poco? Solo se consulta si la cifra no es compatible."""
    # El sentido cambia en el 0 o, si son veces, en el 1
    neutral = 1 if magnitude is Magnitude.RATIO else 0
    if (claimed - neutral) * (official - neutral) <= 0:
        return False
    size = abs(official)
    minimum = MIN_MARGIN.get(magnitude, size * Decimal("0.02"))
    margin = max(minimum, min(precision, size * Decimal("0.10")))
    return abs(claimed - official) <= margin
```

`precision` es siempre la que devuelve `effective_precision`. La ficha guarda la original. Se pasa aparte porque no se puede deducir del número: 2 600 000 no dice si la persona habló de «2,6 millones» o de «2.600.000». Se usa `Decimal` y no `float`, para que los redondeos sean exactos y explicables.

### 3.7 Completar el conjunto de test

Se recogen los 60 casos de test que faltan, hasta los 80, con las reglas del punto 1.6 del hito 1.

Se hace aquí porque el catálogo ya tiene las series comprobadas y todavía no hay agentes cuyos resultados influyan en qué casos se eligen.

- Se empieza cuando el catálogo esté completo, y se etiqueta sin ejecutar el comparador sobre esos casos.
- Se eligen los casos que faltan para llegar a 12 por veredicto.
- Se incluyen afirmaciones sin serie en el catálogo, para medir «No verificable».
- Al terminar, el conjunto se cierra: se guarda su huella y no se ejecuta hasta el hito 9.

### 3.8 Comprobar la cifra extraída

El modelo estructura la afirmación y podría cambiarle el sentido sin que se note: convertir «bajó» en una subida, «3,6 puntos» en un porcentaje o «casi» en una cifra exacta. Para detectarlo, el analizador del punto 3.1 vuelve a leer la frase literal y la compara con lo extraído. No usa ningún LLM.

| Se comprueba | Cómo | Si no coincide |
|---|---|---|
| Cifra y precisión | Alguna cifra de la frase da los mismos `claimed_value` y `precision`, en valor absoluto | No coincide |
| Signo | Si la frase tiene un verbo de sentido («bajó», «cayó», «subió», «creció»…), el signo debe corresponderle. Si no lo tiene, no se comprueba | No coincide |
| Magnitud | «%» admite tasa o variación relativa; «puntos», diferencia en puntos; «por ocho», «veces», «el doble» o «la mitad», veces; sin unidad, valor absoluto. Si la magnitud es ambigua, no se comprueba | No coincide |
| Matiz | «casi», «más de», «menos de» o «unos» en la frase debe aparecer en `qualifier`, y al revés | No coincide |

La función devuelve uno de tres resultados:

- **Coincide:** la verificación sigue.
- **No coincide:** la afirmación no se compara. La ficha sale como «No verificable», con el motivo y los campos que no cuadran, para que el periodista lo vea.
- **Sin cifra legible:** la afirmación tiene `claimed_value`, pero el analizador no encuentra ninguna cifra en la frase. Se trata igual que «no coincide», porque no se puede confirmar. Cada caso así indica una forma de escribir cifras que el analizador todavía no entiende.

Las comparaciones y los récords sin cifra no pasan por esta comprobación. En las variaciones sin cifra solo se comprueba que el verbo de la frase corresponda al sentido de `relation`.

La función vive en el dominio y la llama el workflow del hito 6, en el paso «Separar», antes de investigar.

## Arquitectura

```
application: CheckFigure
      │
      ├──► domain: normalizador · comparador · matriz de veredictos
      │
      ├──► IndicatorCatalog (YAML validado con Pydantic)
      │
      └──► OfficialDataSource (puerto)
              ├── INEAdapter
              ├── EurostatAdapter
              └── InMemorySource (tests)
                     ▲
              SnapshotSource (envuelve a cualquiera de ellas y guarda copia fechada)
```

Las llamadas externas llevan tiempo máximo, reintentos con espera creciente y un límite de peticiones. Si la fuente no responde, el resultado es «sin dato», nunca una suposición.

## Validaciones de seguridad

| Riesgo | Validación |
|---|---|
| Petición a un servidor inesperado | Lista cerrada de dominios: solo INE y Eurostat, siempre por HTTPS |
| Código de serie manipulado | Solo se aceptan identificadores del catálogo. El usuario y el agente nunca construyen la URL |
| Respuesta gigante o mal formada | Límite de tamaño y validación con esquema antes de usarla |
| YAML con código | `yaml.safe_load` y validación estricta |
| Cifra extraída que no corresponde a la frase (amenaza T8) | El analizador vuelve a leer la frase literal y la compara con lo extraído (punto 3.8) |
| Cifras absurdas o expresiones costosas | Longitud máxima y expresiones regulares sin retroceso exponencial |
| Alteración de una copia guardada | Comprobación de la huella al leer |

## Tests unitarios

Es el hito con más tests. Ciclo rojo-verde-refactor estricto.

```python
def test_same_data_three_readings():
    unemployed = change(D("481.0"), D("434.4"), Magnitude.RELATIVE_CHANGE)
    rate       = change(D("28.5"), D("24.9"), Magnitude.RELATIVE_CHANGE)
    points     = change(D("28.5"), D("24.9"), Magnitude.POINT_DIFFERENCE)
    assert round(unemployed, 1) == D("-9.7")
    assert round(rate, 1) == D("-12.6")
    assert points == D("-3.6")

@pytest.mark.parametrize("claimed,precision,expected", [
    ("-10", "1", True), ("-9.7", "0.1", True), ("-9", "1", False), ("-10.0", "0.1", False),
])
def test_rounding_follows_claimed_precision(claimed, precision, expected):
    assert is_compatible(D(claimed), D("-9.69"), D(precision)) is expected

@pytest.mark.parametrize("claimed,official,precision,magnitude,expected", [
    ("-9", "-9.7", "1", Magnitude.RELATIVE_CHANGE, True),
    ("2.0", "2.2", "0.1", Magnitude.RELATIVE_CHANGE, True),
    ("2500000", "2600000", "100000", Magnitude.ABSOLUTE_VALUE, True),
    ("49000000", "47000000", "1000000", Magnitude.ABSOLUTE_VALUE, False),
    ("0.1", "-0.1", "0.1", Magnitude.RELATIVE_CHANGE, False),
    ("2", "1.85", "0.2", Magnitude.RATIO, True),
    ("2", "1.6", "0.2", Magnitude.RATIO, False),
    ("1.05", "0.98", "0.1", Magnitude.RATIO, False),
])
def test_close_margin_depends_on_magnitude(claimed, official, precision, magnitude, expected):
    assert is_close(D(claimed), D(official), D(precision), magnitude) is expected

@pytest.mark.parametrize("official,expected", [("1040000", True), ("600000", False)])
def test_round_figures_do_not_admit_any_value(official, expected):
    precision = effective_precision(D("1000000"), D("1000000"), Magnitude.ABSOLUTE_VALUE)
    assert is_compatible(D("1000000"), D(official), precision) is expected
```

También hay que cubrir:

- separadores de miles y decimales, en formato español e inglés;
- números escritos con letras y matices como «casi» o «más de»;
- base cero, cifras negativas y cambios de signo;
- cada fila de `ComparisonResult` del hito 1, con y sin lectura fijada, y con alguna lectura sin dato;
- `conclusion_changes` cuando cambia el sentido, se invierte el orden o el dato es más del doble o menos de la mitad;
- comparaciones y récords sin cifra: se cumple, no se cumple, empate y serie incompleta;
- variaciones sin cifra: sube, baja, no varía y «no paró de subir» con un año de bajada;
- «bajó un 10 %» frente a «subió un -10 %»;
- comparación de trimestre con trimestre y de media anual con media anual;
- periodo que todavía no se ha publicado;
- comprobación de la cifra extraída (punto 3.8):
  - «bajó un 10 %» coincide con -10 y precisión 1, y no coincide con +10, con -1 ni con precisión 0,1;
  - «2,6 millones» coincide con 2 600 000 y precisión 100 000, y no con 260 000;
  - «3,6 puntos» no coincide con una variación relativa;
  - «casi 500.000» no coincide si falta el matiz;
  - con dos cifras en la frase, basta con que coincida una;
  - sin verbo de sentido, el signo no se comprueba;
  - «el precio no paró de subir» no coincide con una bajada;
  - «por ocho» no coincide con una variación relativa;
  - sin cifra legible, el resultado no es «coincide»;
- **contrato:** respuestas reales del INE y Eurostat guardadas como ficheros de prueba;
- **propiedades** (`hypothesis`): formatear una cifra y volver a leerla devuelve la misma cifra.

Una vez por semana, un trabajo aparte llama a las API reales para detectar cambios de formato. No bloquea los cambios del día a día.

## UX/UI

La salida del comparador es lo que leerá el periodista, así que se diseña aquí:

- Tabla de lecturas: qué se compara, dato oficial, cifra declarada y si cuadra («Sí», «Casi», «No» o «Sin dato»). Si el texto fija una lectura, se señala.
- Fórmula visible: «(434.400 − 481.000) / 481.000 = −9,7 %».
- Nombre oficial del indicador, enlace a la fuente, periodo y fecha de consulta.
- Advertencias del catálogo en una frase, junto al dato.
- Números siempre en formato español.

## Criterios de aceptación

- [x] El caso «el paro juvenil bajó un 10 % en 2024» devuelve las seis lecturas con datos del INE y el resultado `PARTIAL`. Las medias anuales confirman o corrigen el veredicto del caso guía del hito 1.
- [ ] Al menos 15 indicadores, cada uno con su código comprobado a mano en INEbase. Hay 20 y todos responden; falta la [comprobación a mano](catalogo-de-indicadores.md).
- [x] Cobertura del 95 % o más en el dominio.
- [x] Todos los tests unitarios pasan sin conexión a Internet.
- [x] Cada dato guardado incluye URL, fecha de consulta y huella.
- [x] La comprobación de la cifra extraída detecta los cambios de cifra, precisión, signo, magnitud y matiz.
- [ ] Conjunto de test completo y cerrado: 80 casos, al menos 12 por veredicto y huella guardada.

## Riesgo principal

Encontrar el código correcto de cada serie lleva más tiempo que programar el conector. Empieza por cinco indicadores, cierra el flujo completo y amplía después.
