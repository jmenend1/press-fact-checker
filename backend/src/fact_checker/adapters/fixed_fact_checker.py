from datetime import date
from decimal import Decimal

from fact_checker.application.ports import Clock
from fact_checker.domain.claim import Claim, ClaimType, Period
from fact_checker.domain.evidence import Evidence, EvidenceKind
from fact_checker.domain.report import Report, VerdictProposal
from fact_checker.domain.verdict import Confidence, Verdict


class FixedFactChecker:
    """Devuelve siempre la ficha del caso guía. El hito 6 lo sustituye por el workflow de ADK."""

    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    def check(self, text: str) -> tuple[Report, ...]:
        evidence = Evidence(
            evidence_id="epa-2024-q4",
            kind=EvidenceKind.OFFICIAL_DATA,
            source="INE, Encuesta de Población Activa, cuarto trimestre de 2024",
            url="https://www.ine.es/dyngs/Prensa/es/EPA4T24.htm",
            retrieved_at=self._clock.now(),
        )
        claim = Claim(
            literal_text="El paro juvenil bajó un 10 % en 2024",
            type=ClaimType.CHANGE,
            indicator="paro juvenil",
            claimed_value=Decimal("-10"),
            precision=Decimal("1"),
            period=Period(date(2024, 1, 1), date(2024, 12, 31)),
            baseline_period=Period(date(2023, 1, 1), date(2023, 12, 31)),
            territory="ES",
            ambiguous_fields=frozenset({"indicator", "magnitude", "period"}),
        )
        proposal = VerdictProposal(
            verdict=Verdict.MOSTLY_TRUE,
            confidence=Confidence.LOW,
            justification=(
                "Baja en las lecturas del cuarto trimestre, pero el 10 % solo cuadra "
                "en el número de parados. Faltan las medias anuales."
            ),
            citations=(evidence.evidence_id,),
        )
        return (Report(claim=claim, proposal=proposal, evidence=(evidence,)),)
