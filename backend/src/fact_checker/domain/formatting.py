from decimal import ROUND_HALF_UP, Decimal

MINUS = "−"


def format_number(value: Decimal, decimals: int | None = None) -> str:
    """Formato español: punto de miles y coma decimal. Sin «decimals», no redondea."""
    if decimals is not None:
        # ROUND_HALF_UP es el redondeo que espera quien lee
        value = value.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    text = f"{abs(value):,f}".translate(str.maketrans(",.", ".,"))
    return f"{MINUS}{text}" if value < 0 else text
