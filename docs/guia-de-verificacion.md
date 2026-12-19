# Guía de verificación

Esta guía es para quien etiqueta el conjunto de oro. Explica, paso a paso, cómo llegar al veredicto de una afirmación. Las reglas vienen del [hito 1](hito-01-reglas-de-verificacion.md): si algo no coincide, manda el hito 1 y se corrige la guía.

## Antes de empezar

- Elige el veredicto sin ver ninguno anterior, ni tuyo ni de otra persona, y sin consultar a una IA ni los resultados del sistema.
- Si el texto no aclara un dato, márcalo como ambiguo. No lo rellenes por intuición.
- Si no sabes aplicar una regla, decide lo que puedas y apunta la duda. Las dudas sirven para mejorar la guía.
- Usa solo declaraciones públicas. Guarda la frase y el enlace, no el artículo completo.

## Paso 1. ¿Se puede verificar?

| Tipo | Ejemplo | ¿Entra? |
|---|---|---|
| Valor puntual | «Hay 2,6 millones de parados» | Sí |
| Variación | «El paro juvenil bajó un 10 % en 2024», «el precio no paró de subir» | Sí |
| Comparación | «Madrid tiene menos paro que la media» | Sí |
| Récord o posición | «La tasa más baja desde 2008» | Sí, si la serie cubre el periodo |
| Predicción | «El paro bajará al 8 % en 2028» | No |
| Causa | «El paro bajó gracias a la reforma» | Solo la parte numérica |
| Opinión | «Es un dato excelente» | No |

Si una frase contiene varias afirmaciones, sepáralas y etiqueta cada una. «El paro es del 10 %, el más bajo desde 2008» son dos: un valor y un récord.

## Paso 2. Anotar los datos de la afirmación

| Dato | Qué anotar |
|---|---|
| Tipo | Valor puntual, variación, comparación o récord |
| Indicador | Qué mide: tasa de paro, número de afiliados, IPC… |
| Cifra | La que se dice, con su signo: «bajó un 10 %» es -10 |
| Precisión | Unidad de la última cifra dicha: «10 %» es 1; «2,6 millones», 100.000 |
| Matiz | «casi», «más de», «menos de», «unos», si lo hay |
| Magnitud | Valor absoluto, tasa, variación relativa, diferencia en puntos o veces |
| Periodo y periodo de partida | De cuándo es el dato y con qué se compara |
| Territorio | España, una comunidad, una provincia… |
| Término y sentido de la comparación | En comparaciones y récords: con qué se compara y si es «más», «menos», «el más alto» o «el más bajo» |
| Sentido de una variación sin cifra | «Sube», «baja», «sube sin parar» o «baja sin parar» |
| Ambiguos | Qué datos no aclara el texto |

Las **veces** se anotan como se dicen, sin pasarlas a porcentaje: «multiplicar por ocho» y «ocho veces más» son 8; «el doble», 2, todas con precisión 1; «la mitad» es 0,5, con precisión 0,1. El dato oficial es el final dividido entre el inicial.

## Paso 3. Enumerar las lecturas

Una **lectura** es una forma razonable de entender la afirmación con un indicador concreto. «El paro juvenil bajó un 10 % en 2024» admite tres por el indicador y la magnitud: el número de parados, la variación de la tasa y la diferencia de la tasa en puntos.

El periodo también puede ser ambiguo y multiplica las lecturas. «En 2024» puede comparar el cuarto trimestre con el de 2023 o la media anual con la de 2023. En ese caso hay seis lecturas, y todas necesitan su dato oficial. Si te falta alguno, anótalo: la confianza baja (paso 8).

Si el texto nombra el indicador, la magnitud y el periodo sin dudas («la tasa de paro del cuarto trimestre»), esa es la **lectura fijada**. Si no, no hay lectura fijada y ninguna vale más que las otras. No elijas la que te parezca más probable.

## Paso 4. Comparar cada lectura

Para cada lectura, busca el dato oficial y clasifícalo:

- **Compatible:** el dato oficial, redondeado como lo dijo la persona, da la cifra declarada. «10 %» es compatible con 9,7. La diferencia no puede superar la mitad de la precisión.
- **Cercana:** no es compatible, pero tiene el mismo signo (en veces, está al mismo lado de 1) y la diferencia no supera el margen.
- **Incompatible:** ni compatible ni cercana.
- **Sin dato:** no hay dato oficial para esa lectura.

En valores absolutos y en veces, la precisión que se aplica no pasa del 10 % de la cifra dicha. «Un millón» se trata con precisión de 100.000: 1,04 millones es compatible, pero 600.000 no. Anota la precisión tal como se dijo y aplica el tope al comparar.

El margen es el mayor de dos valores:

1. el mínimo de la magnitud:

   | Magnitud | Mínimo |
   |---|---|
   | Valor absoluto | 2 % del dato oficial |
   | Tasa | 0,2 puntos |
   | Variación relativa | 0,3 puntos |
   | Diferencia en puntos | 0,2 puntos |
   | Veces | 2 % del dato oficial |

2. la precisión, con el tope anterior si se aplica y sin pasar del 10 % del dato oficial.

Con matices:

- **«Casi» y «menos de»:** compatible si el dato queda por debajo. Con «casi», además, dentro del margen.
- **«Más de»:** compatible si el dato supera la cifra.
- **«Unos»:** lo cercano cuenta como compatible.

En comparaciones y récords sin cifra, mira si el orden o la posición se cumple. Un empate con los decimales publicados cuenta como cercana. Si la serie no cubre todo el periodo, no hay dato.

En variaciones sin cifra:

- **«Subió» o «bajó»:** compara el dato final con el de partida. Es compatible si va en ese sentido, cercana si no varía con los decimales publicados e incompatible si va al revés.
- **«No paró de subir»:** compara además cada dato con el del mismo momento del año anterior. Es compatible si todos suben y cercana si el total sube, pero algún año no.

## Paso 5. Combinar las lecturas

Aplica la primera fila que se cumpla:

| Resultado | Cuándo | Veredictos posibles |
|---|---|---|
| Sin dato | Falta el dato de la lectura fijada. Sin lectura fijada: falta alguno y ninguna de las demás es compatible ni cercana | No verificable |
| Compatible | Compatible en la lectura fijada o, si no la hay, en todas | Cierto, Mayormente cierto, Engañoso |
| Cercana | Cercana en la lectura fijada o, si no la hay, todas son compatibles o cercanas | Mayormente cierto, Engañoso |
| Parcial | Compatible o cercana solo en alguna lectura | Mayormente cierto, Engañoso |
| Incompatible | Incompatible en todas las lecturas con dato | Falso |

«No verificable» siempre es posible.

## Paso 6. ¿Cambia la conclusión?

La conclusión cambia si, en alguna lectura o al aplicar una advertencia del indicador, pasa algo de esto:

1. Cambia el sentido: lo que se dice que baja, sube o no varía.
2. Se invierte el orden de la comparación o deja de cumplirse el récord.
3. El dato oficial, en la misma unidad que la cifra dicha, es más del doble o menos de la mitad.

Las **advertencias del indicador** son las trampas conocidas, como comparar un trimestre con el anterior sin tener en cuenta la estacionalidad. Mientras no exista el catálogo del hito 3, anota la advertencia que hayas aplicado.

## Paso 7. Elegir el veredicto

| ¿Cambia la conclusión? | Resultado | Veredicto |
|---|---|---|
| Sí | Compatible, cercana o parcial | Engañoso |
| No | Cercana o parcial | Mayormente cierto |
| No | Compatible, pero el texto omite una advertencia que le afecta | Mayormente cierto |
| No | Compatible, sin advertencias omitidas | Cierto |
| — | Incompatible | Falso |
| — | Sin dato, o no se pueden enumerar las lecturas | No verificable |

## Paso 8. Asignar la confianza

Se aplica el nivel más bajo que corresponda:

| Nivel | Cuándo |
|---|---|
| Alta | Indicador, periodo y territorio exactos, y una sola lectura o una lectura fijada |
| Media | Varias lecturas sin una fijada, o hubo que agregar datos, por ejemplo para calcular una media anual |
| Baja | Falta el dato de alguna lectura, o el dato oficial no coincide del todo en definición o población |

«No verificable» no lleva confianza. En su lugar, anota el motivo.

## Paso 9. Escribir el razonamiento

Una o dos frases que cualquier periodista entienda sin la guía, con las cifras y la fuente. Empieza por la frase del veredicto:

| Veredicto | Frase |
|---|---|
| Cierto | La cifra coincide con el dato oficial. |
| Mayormente cierto | La cifra es aproximada o le falta un matiz, pero la conclusión se mantiene. |
| Engañoso | El dato existe, pero tal como se presenta lleva a una conclusión equivocada. |
| Falso | Los datos oficiales dicen otra cosa. |
| No verificable | No hay datos oficiales para comprobarlo, o la frase no concreta lo suficiente. |

## Ejemplos

**Las cifras son inventadas.** Sirven para practicar las reglas y no son datos oficiales.

### Cierto

**1. «La tasa de paro se situó en el 11,4 % en el tercer trimestre.»**
Lectura fijada: tasa de paro. Dato oficial: 11,36 %, que redondeado a un decimal da 11,4. Compatible, sin advertencias omitidas.
**Cierto**, confianza alta. *La cifra coincide con el dato oficial: 11,36 % según la EPA.*

**2. «La inflación de Madrid fue más baja que la de España en 2025.»**
«Inflación» admite dos lecturas: la variación de diciembre a diciembre (Madrid 2,1 %, España 2,5 %) y la media anual (Madrid 2,4 %, España 2,7 %). El orden se cumple en las dos: compatible.
**Cierto**, confianza media por haber dos lecturas. *La cifra coincide con el dato oficial: Madrid queda por debajo de España en las dos formas habituales de medir la inflación anual.*

### Mayormente cierto

**3. «Los afiliados a la Seguridad Social crecieron un 2,0 % en 2025.»**
Lectura fijada: variación anual de afiliados. Dato oficial: 2,2 %. No es compatible, porque con un decimal sería 2,2, pero entra en el margen de 0,3 puntos: cercana. La conclusión no cambia.
**Mayormente cierto**, confianza alta. *La cifra es aproximada, pero la conclusión se mantiene: los afiliados crecieron un 2,2 %.*

**4. «El paro bajó en 120.000 personas en el segundo trimestre.»**
Dato oficial: 121.500 parados menos que en el primer trimestre. Precisión de 10.000: compatible. Pero el segundo trimestre siempre baja por la temporada, y lo habitual es compararlo con el mismo trimestre del año anterior. Frente a ese trimestre, el paro bajó en 80.000 personas: el sentido no cambia.
**Mayormente cierto**, confianza alta. *La cifra es correcta, pero le falta un matiz: parte de la bajada es estacional. Respecto al año anterior también baja, en 80.000 personas.*

### Engañoso

**5. La misma frase del ejemplo 4, pero con otro dato frente al año anterior.**
Igual que antes, la cifra es compatible. Pero frente al segundo trimestre del año anterior, el paro subió en 30.000 personas: cambia el sentido.
**Engañoso**, confianza alta. *El dato existe, pero lleva a una conclusión equivocada: la bajada es estacional y, frente al año anterior, el paro subió en 30.000 personas.*

**6. «La tasa de paro bajó 10 puntos.»**
Lectura fijada: diferencia en puntos. Dato oficial: del 25 % al 22,5 %, es decir, 2,5 puntos. Incompatible. En la lectura alternativa, la variación relativa de la tasa es del -10 %: compatible. El resultado es parcial. En la misma unidad, 2,5 puntos es menos de la mitad de 10: la conclusión cambia.
**Engañoso**, confianza alta. *El dato existe, pero se presenta mal: la tasa bajó un 10 %, que son 2,5 puntos, no 10.*

### Falso

**7. «Los precios subieron un 3 % en el último año.»**
Dos lecturas: variación interanual del IPC (1,2 %) y media anual (1,5 %). Ninguna es compatible ni cercana: incompatible en todas.
**Falso**, confianza media por haber dos lecturas. *Los datos oficiales dicen otra cosa: los precios subieron entre un 1,2 % y un 1,5 %, según cómo se mida.*

**8. «La tasa de paro actual, del 10,5 %, es la más baja desde 2008.»**
Son dos afirmaciones. El valor es compatible y se etiqueta aparte. Para el récord, la serie muestra un 10,2 % en 2023, por debajo del actual: el récord no se cumple.
**Falso**, confianza alta. *Los datos oficiales dicen otra cosa: en 2023 la tasa fue del 10,2 %, más baja que la actual.*

### No verificable

**9. «El paro de los menores de 20 años bajó un 15 % en nuestro municipio.»**
No hay serie oficial para ese grupo de edad en un municipio: sin dato.
**No verificable**, sin confianza. *No hay datos oficiales para comprobarlo: la EPA no ofrece el paro por edad a escala municipal.*

**10. «Hemos creado más empleo que nunca.»**
No dice qué empleo (afiliados u ocupados), ni en qué periodo (un mes, un año, una legislatura), ni frente a qué. No se pueden enumerar las lecturas.
**No verificable**, sin confianza. *La frase no concreta lo suficiente. Habría que saber de qué empleo y de qué periodo habla.*

## Ficha de cada caso

| Campo | Contenido |
|---|---|
| Identificador | `dev-001`, `test-001`… |
| Texto | La frase literal |
| Enlace y fecha | Dónde se publicó y cuándo |
| Persona que habla | Solo cargos o personas públicas |
| Datos | Los del paso 2 |
| Lecturas | Para cada una: indicador, dato oficial, serie, enlace, fecha de consulta y clasificación |
| Advertencias aplicadas | Si las hay |
| Veredicto y confianza | Los de los pasos 7 y 8 |
| Razonamiento | El del paso 9 |
| Dudas | Reglas que no supiste aplicar |

## Primera prueba: 10 casos de desarrollo

Antes de seguir, etiqueta 10 casos de desarrollo para validar las reglas. Si en más de dos casos dudas entre dos veredictos, la regla se corrige antes de continuar.
