# Catálogo de indicadores

Los 20 indicadores del [hito 3](hito-03-motor-de-cifras-y-datos-oficiales.md), definidos en `backend/src/fact_checker/adapters/indicators.yaml`.

## Comprobación a mano

Los códigos salen de las tablas de la API del INE y de Eurostat. Una persona comprobó a mano los de esta tabla el 19 de diciembre de 2026. Al añadir o cambiar uno, se repiten estos pasos:

1. Abre la tabla y busca la serie por su nombre oficial.
2. Compara el último dato con el de esta página, consultado ese mismo día. La EPA se publica en miles.
3. Lee la definición y confirma que las advertencias del catálogo son correctas.
4. Marca la casilla con ☑.

| Indicador | Código | Nombre oficial o filtros | Último dato | Dónde mirarlo | Comprobado |
|---|---|---|---|---|---|
| `unemployed` | `EPA387800` | Total Nacional. Ambos sexos. Total. Parados. Valor absoluto. | 3T 2026: 2.591,2 | [tabla 65332](https://www.ine.es/jaxiT3/Tabla.htm?t=65332) | ☑ |
| `unemployment_rate` | `EPA452434` | Tasa de paro de la población. Ambos sexos. Total Nacional. Total. | 3T 2026: 10,18 | [tabla 65334](https://www.ine.es/jaxiT3/Tabla.htm?t=65334) | ☑ |
| `unemployed_under_25` | `EPA387809` | Total Nacional. Ambos sexos. De 16 a 19 años. Parados. Valor absoluto. | 3T 2026: 133 | [tabla 65332](https://www.ine.es/jaxiT3/Tabla.htm?t=65332) | ☑ |
| `unemployed_under_25` | `EPA387815` | Total Nacional. Ambos sexos. De 20 a 24 años. Parados. Valor absoluto. | 3T 2026: 354,1 | [tabla 65332](https://www.ine.es/jaxiT3/Tabla.htm?t=65332) | ☑ |
| `unemployment_rate_under_25` | `EPA452436` | Tasa de paro de la población. Ambos sexos. Total Nacional. Menores de 25 años. | 3T 2026: 23,33 | [tabla 65334](https://www.ine.es/jaxiT3/Tabla.htm?t=65334) | ☑ |
| `employed` | `EPA387796` | Total Nacional. Ambos sexos. Total. Ocupados. Valor absoluto. | 3T 2026: 22.852,6 | [tabla 65109](https://www.ine.es/jaxiT3/Tabla.htm?t=65109) | ☑ |
| `temporary_employment_rate` | `EPA450652` | Asalariados : Total. Ambos sexos. Total Nacional. Temporal: Total. Porcentaje. | 3T 2026: 15,4 | [tabla 65328](https://www.ine.es/jaxiT3/Tabla.htm?t=65328) | ☑ |
| `temporary_employees` | `EPA450651` | Asalariados : Total. Ambos sexos. Total Nacional. Temporal: Total. Valor absoluto. | 3T 2026: 3.024,1 | [tabla 65328](https://www.ine.es/jaxiT3/Tabla.htm?t=65328) | ☑ |
| `harmonised_unemployment_rate` | `une_rt_m` | freq=M, s_adj=SA, age=TOTAL, sex=T, unit=PC_ACT | — | [une_rt_m](https://ec.europa.eu/eurostat/databrowser/view/une_rt_m/default/table?lang=en) | ☑ |
| `cpi_index` | `IPC290751` | Nacional. Índice general. Índice. | 11/2026: 105,023 | [tabla 76125](https://www.ine.es/jaxiT3/Tabla.htm?t=76125) | ☑ |
| `cpi_annual_rate` | `IPC290750` | Nacional. Índice general. Variación anual. | 11/2026: 4 | [tabla 76136](https://www.ine.es/jaxiT3/Tabla.htm?t=76136) | ☑ |
| `core_cpi_annual_rate` | `IPC292510` | Nacional. Subyacente: General sin alimentos no elaborados ni productos energéticos. Variación anual. | 11/2026: 2,6 | [tabla 76130](https://www.ine.es/jaxiT3/Tabla.htm?t=76130) | ☑ |
| `food_cpi_index` | `IPC290755` | Nacional. Alimentos y bebidas no alcohólicas. Índice. | 11/2026: 103,188 | [tabla 76125](https://www.ine.es/jaxiT3/Tabla.htm?t=76125) | ☑ |
| `hicp_annual_rate` | `prc_hicp_minr` | freq=M, unit=RCH_A, coicop18=TOTAL | — | [prc_hicp_minr](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_minr/default/table?lang=en) | ☑ |
| `population` | `ECP320` | Total Nacional. Todas las edades. Total. Población. Número. | 4T 2026: 49.935.642 | [tabla 59583](https://www.ine.es/jaxiT3/Tabla.htm?t=59583) | ☑ |
| `foreign_nationals` | `ECP701` | Total Nacional. Extranjera. Todas las edades. Total. Población. Número. | 4T 2026: 7.518.237 | [tabla 59585](https://www.ine.es/jaxiT3/Tabla.htm?t=59585) | ☑ |
| `foreign_born` | `ECP5381` | Total Nacional. Extranjero. Todas las edades. Total. Población. Número. | 4T 2026: 10.433.091 | [tabla 59586](https://www.ine.es/jaxiT3/Tabla.htm?t=59586) | ☑ |
| `house_price_index` | `IPV1209` | Nacional. General. Índice. | 3T 2026: 114,039 | [tabla 80270](https://www.ine.es/jaxiT3/Tabla.htm?t=80270) | ☑ |
| `rent_price_index` | `IPVA4962` | Total Nacional. Total. Índice. | 2024: 122,92 | [tabla 59056](https://www.ine.es/jaxiT3/Tabla.htm?t=59056) | ☑ |
| `home_sales` | `ETDP1826` | Total Nacional. General. Compraventa. Número. | 10/2026: 52.172 | [tabla 6150](https://www.ine.es/jaxiT3/Tabla.htm?t=6150) | ☑ |
| `home_mortgages` | `HPT34618` | Viviendas. Número de hipotecas. Total Nacional. Base nueva. Mensual. | 10/2026: 41.626 | [tabla 13896](https://www.ine.es/jaxiT3/Tabla.htm?t=13896) | ☑ |

`unemployed`, `unemployment_rate`, `cpi_annual_rate` y `house_price_index` tienen además las series de las 17 comunidades, Ceuta y Melilla, de la misma tabla.

## Qué hay que saber

- **Hay series que el INE ya no actualiza.** Siguen respondiendo, pero con datos antiguos: `EPA815`, la tasa de paro anterior, termina en 2023. El trabajo semanal `official-sources.yml` avisa si una serie del catálogo deja de actualizarse.
- **Parados menores de 25 años:** la tabla no publica el total, así que se suman los de 16 a 19 años y los de 20 a 24.
- **Población:** cada dato es el del primer día del trimestre. Hasta 2020 solo hay dos al año. Si al año de partida le falta el último trimestre, se usa el último que tengan los dos años.

## Qué no cubre

El paro registrado, los afiliados a la Seguridad Social, la vivienda construida, el salario mínimo, el PIB y la inflación de la OCDE. Las afirmaciones sobre estos temas salen como «No verificable».
