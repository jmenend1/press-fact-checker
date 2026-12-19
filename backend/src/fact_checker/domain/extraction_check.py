"""Vuelve a leer la frase y la compara con lo que extrajo el modelo (hito 3, punto 3.8)."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from fact_checker.domain.claim import DIRECTIONS, Claim, ClaimType, Magnitude, Relation
from fact_checker.domain.figures import (
    FigureUnit,
    LocatedFigure,
    Token,
    locate_figures,
    tokenize,
)


class CheckStatus(StrEnum):
    MATCH = "match"
    MISMATCH = "mismatch"
    # La afirmación tiene cifra, pero el analizador no encuentra ninguna en la frase
    NO_READABLE_FIGURE = "no_readable_figure"


@dataclass(frozen=True, kw_only=True)
class ExtractionCheck:
    status: CheckStatus
    # Campos que no cuadran, para enseñárselos al periodista
    mismatches: tuple[str, ...] = ()


_MAGNITUDES = {
    FigureUnit.NONE: {Magnitude.ABSOLUTE_VALUE},
    FigureUnit.PERCENT: {Magnitude.RATE, Magnitude.RELATIVE_CHANGE},
    FigureUnit.POINTS: {Magnitude.POINT_DIFFERENCE},
    FigureUnit.RATIO: {Magnitude.RATIO},
}

# Con tilde: «bajó» es un verbo y «bajo», casi nunca
_RISES = re.compile(
    r"sub(?:e|en|ió|ieron|iendo|ir|irá|irán|ido|ida|idas|imos|ía|ían)|crec\w+|aument\w+"
    r"|increment\w+|encarec\w+|encarez\w+|dispar(?:ó|a|an|aron|ado|ada|ados|adas|ar)|repunt\w+"
    r"|sum(?:ado|amos|aron|ó)|cread[oa]s?|creó|crearon|ganado|ganó"
)
_FALLS = re.compile(
    r"baj(?:ó|a|an|aron|ado|ada|adas|ar|ará|arán|ando|amos|aba|aban)"
    r"|ca(?:e|en|yó|yeron|ído|ída|ídas|er|erá|erán|yendo|ía|ían)|redu[cjz]\w+|redujo"
    r"|desc(?:iend|end|ens)\w+|disminu\w+|recort\w+|perd\w+|pierd\w+|destru\w+|desplom\w+"
    r"|abarat\w+|retroce\w+"
)
_NEGATIONS = {"no", "ni", "nunca", "tampoco"}
_STOPS = re.compile(r"par\w+|dej\w+|ces\w+")
_RISING = {Relation.RISES, Relation.KEEPS_RISING}


@dataclass(frozen=True)
class _Verb:
    index: int
    sign: int


def _direction_verbs(tokens: Sequence[Token]) -> tuple[_Verb, ...]:
    verbs = []
    for index, token in enumerate(tokens):
        sign = 1 if _RISES.fullmatch(token.text) else -1 if _FALLS.fullmatch(token.text) else 0
        before = [t.key for t in tokens[max(0, index - 4) : index]]
        # «La tasa más baja» es una posición, no un sentido
        if not sign or before[-1:] == ["mas"]:
            continue
        stopped = before[-1:] == ["de"] and _STOPS.fullmatch("".join(before[-2:-1])) is not None
        negated = not _NEGATIONS.isdisjoint(before if stopped else before[-3:])
        # «No paró de subir» sube. «No bajó» y «dejó de subir» no aclaran el sentido
        if stopped == negated:
            verbs.append(_Verb(index, sign))
    return tuple(verbs)


def _expected_sign(located: LocatedFigure, verbs: Sequence[_Verb]) -> int | None:
    """El signo escrito manda. Si no lo hay, el verbo anterior más cercano, o el siguiente."""
    if located.figure.value < 0:
        return -1
    if not verbs:
        return None
    before = [v for v in verbs if v.index < located.index]
    return (before[-1] if before else verbs[0]).sign


def _mismatches(claim: Claim, located: LocatedFigure, verbs: Sequence[_Verb]) -> tuple[str, ...]:
    figure = located.figure
    # Quien llama ya ha comprobado que hay cifra
    claimed = claim.claimed_value or 0
    wrong = []
    if abs(claimed) != abs(figure.value):
        wrong.append("claimed_value")
    if claim.precision != figure.precision:
        wrong.append("precision")
    # En un valor, el verbo no da el signo: «cayó hasta el 10 %». Las veces no tienen signo
    if claim.type is ClaimType.CHANGE and figure.unit is not FigureUnit.RATIO and claimed:
        sign = _expected_sign(located, verbs)
        if sign is not None and (claimed > 0) != (sign > 0):
            wrong.append("sign")
    if "magnitude" not in claim.ambiguous and claim.magnitude not in _MAGNITUDES[figure.unit]:
        wrong.append("magnitude")
    if claim.qualifier is not figure.qualifier:
        wrong.append("qualifier")
    return tuple(wrong)


def _check_direction(claim: Claim, verbs: Sequence[_Verb]) -> ExtractionCheck:
    expected = 1 if claim.relation in _RISING else -1
    if verbs and all(verb.sign != expected for verb in verbs):
        return ExtractionCheck(status=CheckStatus.MISMATCH, mismatches=("relation",))
    return ExtractionCheck(status=CheckStatus.MATCH)


def check_extraction(claim: Claim) -> ExtractionCheck:
    has_figure = claim.claimed_value is not None
    if not has_figure and claim.relation not in DIRECTIONS:
        return ExtractionCheck(status=CheckStatus.MATCH)
    try:
        tokens = tokenize(claim.literal_text)
    except ValueError:
        return ExtractionCheck(status=CheckStatus.NO_READABLE_FIGURE)
    verbs = _direction_verbs(tokens)
    if not has_figure:
        return _check_direction(claim, verbs)

    figures = locate_figures(tokens)
    if not figures:
        return ExtractionCheck(status=CheckStatus.NO_READABLE_FIGURE)
    # Basta con que una cifra cuadre entera; si ninguna lo hace, se explica la más parecida
    closest = min((_mismatches(claim, f, verbs) for f in figures), key=len)
    if closest:
        return ExtractionCheck(status=CheckStatus.MISMATCH, mismatches=closest)
    return ExtractionCheck(status=CheckStatus.MATCH)
