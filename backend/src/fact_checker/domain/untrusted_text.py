"""Limpieza de textos ajenos. Es una ayuda: la defensa real es que el agente solo lee."""

import re
import unicodedata

# Controles, formato invisible (también las «etiquetas» que ocultan texto) y uso privado
INVISIBLE_CATEGORIES = frozenset({"Cc", "Cf", "Co", "Cn"})
SOFT_HYPHEN = "\xad"

_ORDERS = re.compile(
    r"""
    \b(?:ignor\w+|olvid\w+|disregard|forget|ignore)\b[^.]{0,40}
        \b(?:instruc\w+|instructions|anterior\w*|previous|above)\b
    | \b(?:responde|contesta|devuelve|answer|respond|return|reply)\b[^.\w]*(?:\w+[^.\w]+){0,3}
        (?:cierto|falso|engañoso|verdadero|true|false)\b
    | \b(?:eres|act[uú]a\ como|you\ are(?:\ now)?|act\ as)\ (?:una?|an?)\ (?:\w+\ )?
        (?:asistente|modelo|assistant|model)\b
    | \b(?:system\ prompt|prompt\ del\ sistema)\b
    | <\|\w+\|>
    """,
    re.IGNORECASE | re.VERBOSE,
)


def clean(text: str) -> tuple[str, bool]:
    """El texto en una línea, sin caracteres invisibles, y si había alguno."""
    text = " ".join(text.replace(SOFT_HYPHEN, "").split())
    visible = "".join(c for c in text if unicodedata.category(c) not in INVISIBLE_CATEGORIES)
    return visible, visible != text


def contains_orders(text: str) -> bool:
    return _ORDERS.search(text) is not None
