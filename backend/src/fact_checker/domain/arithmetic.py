"""Aritmética del comparador (hito 1, punto 1.4, paso 2). Siempre con Decimal."""

from decimal import Decimal

from fact_checker.domain.claim import Magnitude, Qualifier
from fact_checker.domain.comparison import ReadingOutcome

PRECISION_CAP = Decimal("0.10")
RELATIVE_MINIMUM = Decimal("0.02")

# Mínimos del margen en puntos (hito 1). Se ajustan solo con los casos de desarrollo
MIN_MARGIN = {
    Magnitude.RATE: Decimal("0.2"),
    Magnitude.RELATIVE_CHANGE: Decimal("0.3"),
    Magnitude.POINT_DIFFERENCE: Decimal("0.2"),
}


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


def neutral(magnitude: Magnitude) -> int:
    """El valor sin variación: 1 en veces y 0 en lo demás."""
    return 1 if magnitude is Magnitude.RATIO else 0


def effective_precision(claimed: Decimal, precision: Decimal, magnitude: Magnitude) -> Decimal:
    """Tope del 10 %: sin él, 600.000 redondearía a «un millón»."""
    if magnitude in (Magnitude.ABSOLUTE_VALUE, Magnitude.RATIO):
        return min(precision, abs(claimed) * PRECISION_CAP)
    return precision


def is_compatible(claimed: Decimal, official: Decimal, precision: Decimal) -> bool:
    """¿Redondea la cifra oficial a la declarada con la precisión que usó el hablante?"""
    return abs(claimed - official) <= precision / 2


def is_close(claimed: Decimal, official: Decimal, precision: Decimal, magnitude: Magnitude) -> bool:
    """¿Se desvía poco? Solo se consulta si la cifra no es compatible."""
    center = neutral(magnitude)
    if (claimed - center) * (official - center) <= 0:
        return False
    size = abs(official)
    minimum = MIN_MARGIN.get(magnitude, size * RELATIVE_MINIMUM)
    margin = max(minimum, min(precision, size * PRECISION_CAP))
    return abs(claimed - official) <= margin


def classify(
    claimed: Decimal,
    official: Decimal,
    precision: Decimal,
    magnitude: Magnitude,
    qualifier: Qualifier | None = None,
) -> ReadingOutcome:
    """Compara una lectura con la precisión que dijo la persona y su matiz."""
    precision = effective_precision(claimed, precision, magnitude)
    rounds = is_compatible(claimed, official, precision)
    near = rounds or is_close(claimed, official, precision, magnitude)

    # «Bajó más de un 10 %» es -12, no -8: se compara el tamaño si el signo coincide
    same_side = magnitude is Magnitude.RATIO or claimed * official > 0
    below = same_side and abs(official) < abs(claimed)
    above = same_side and abs(official) > abs(claimed)
    compatible = {
        None: rounds,
        Qualifier.ABOUT: near,
        Qualifier.ALMOST: below and near,
        Qualifier.LESS_THAN: below,
        Qualifier.MORE_THAN: above,
    }[qualifier]
    if compatible:
        return ReadingOutcome.COMPATIBLE
    return ReadingOutcome.CLOSE if near else ReadingOutcome.INCOMPATIBLE
