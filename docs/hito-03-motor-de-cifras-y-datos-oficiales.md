# Hito 3. Construir el motor de cifras y datos oficiales

**Depende de:** hito 2 · **Esfuerzo:** 35 h · **MVP:** sí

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

Se guarda la **precisión con la que habló la persona**. «10 %» admite 9,7; «10,0 %» no.

### 3.2 Interpretar periodos

«En 2024», «el último trimestre», «desde 2008» o «en el último año». Las expresiones relativas se resuelven con la fecha del texto, no con la de hoy.

### 3.3 Crear el catálogo de indicadores

Entre 15 y 20 indicadores de cuatro temas, en un fichero YAML revisado a mano:

```yaml
- id: unemployed_under_25
  name: Parados menores de 25 años
  synonyms: [paro juvenil, desempleo juvenil]
  source: INE
  operation: EPA
  series: PENDIENTE        # se toma de INEbase y se comprueba a mano
  magnitude: absolute_value
  unit: miles de personas
  frequency: quarterly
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

El comparador evalúa la lectura principal y las alternativas, y devuelve una tabla con todas. Código probado:

```python
def change(initial: Decimal, final: Decimal, magnitude: Magnitude) -> Decimal:
    if magnitude is Magnitude.POINT_DIFFERENCE:
        return final - initial
    if initial == 0:
        raise ValueError("variación relativa indefinida con base cero")
    return (final - initial) / initial * 100

def is_compatible(claimed: Decimal, official: Decimal) -> bool:
    """¿Redondea la cifra oficial a la declarada con la precisión que usó el hablante?"""
    step = Decimal(1).scaleb(claimed.as_tuple().exponent)
    return abs(claimed - official) <= step / 2
```

Se usa `Decimal` y no `float`, para que los redondeos sean exactos y explicables.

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

@pytest.mark.parametrize("claimed,expected", [
    ("-10", True), ("-9.7", True), ("-9", False), ("-10.0", False),
])
def test_rounding_follows_claimed_precision(claimed, expected):
    assert is_compatible(D(claimed), D("-9.69")) is expected
```

También hay que cubrir:

- separadores de miles y decimales, en formato español e inglés;
- números escritos con letras y matices como «casi» o «más de»;
- base cero, cifras negativas y cambios de signo;
- «bajó un 10 %» frente a «subió un -10 %»;
- comparación de trimestre con trimestre y de media anual con media anual;
- periodo que todavía no se ha publicado;
- **contrato:** respuestas reales del INE y Eurostat guardadas como ficheros de prueba;
- **propiedades** (`hypothesis`): formatear una cifra y volver a leerla devuelve la misma cifra.

Una vez por semana, un trabajo aparte llama a las API reales para detectar cambios de formato. No bloquea los cambios del día a día.

## UX/UI

La salida del comparador es lo que leerá el periodista, así que se diseña aquí:

- Tabla de lecturas: qué se compara, dato oficial, cifra declarada y si cuadra.
- Fórmula visible: «(434,4 − 481,0) / 481,0 = −9,7 %».
- Nombre oficial del indicador, enlace a la fuente, periodo y fecha de consulta.
- Advertencias del catálogo en una frase, junto al dato.
- Números siempre en formato español.

## Criterios de aceptación

- [ ] El caso «el paro juvenil bajó un 10 % en 2024» devuelve las tres lecturas con datos del INE.
- [ ] Al menos 15 indicadores, cada uno con su código comprobado a mano en INEbase.
- [ ] Cobertura del 95 % o más en el dominio.
- [ ] Todos los tests unitarios pasan sin conexión a Internet.
- [ ] Cada dato guardado incluye URL, fecha de consulta y huella.

## Riesgo principal

Encontrar el código correcto de cada serie lleva más tiempo que programar el conector. Empieza por cinco indicadores, cierra el flujo completo y amplía después.
