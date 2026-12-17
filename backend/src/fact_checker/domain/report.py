from dataclasses import dataclass, replace
from enum import StrEnum

from fact_checker.domain.claim import Claim
from fact_checker.domain.evidence import Evidence
from fact_checker.domain.verdict import Confidence, Verdict


@dataclass(frozen=True, kw_only=True)
class VerdictProposal:
    """Lo que propone el sistema. Nunca sustituye a la decisión del periodista."""

    verdict: Verdict
    confidence: Confidence | None
    justification: str
    citations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (self.verdict is Verdict.UNVERIFIABLE) != (self.confidence is None):
            raise ValueError("solo «No verificable» va sin confianza, y siempre sin ella")


class DecisionAction(StrEnum):
    ACCEPT = "accept"
    CORRECT = "correct"
    DISCARD = "discard"


@dataclass(frozen=True, kw_only=True)
class HumanDecision:
    """Lo que decide el periodista. Puede elegir cualquier veredicto."""

    action: DecisionAction
    decided_by: str
    verdict: Verdict | None = None
    reason: str | None = None

    def __post_init__(self) -> None:
        if self.action is DecisionAction.CORRECT:
            if self.verdict is None or not self.reason:
                raise ValueError("corregir exige un veredicto y un motivo")
        elif self.verdict is not None:
            raise ValueError("solo una corrección lleva veredicto")


@dataclass(frozen=True, kw_only=True)
class Report:
    claim: Claim
    proposal: VerdictProposal
    evidence: tuple[Evidence, ...]
    decision: HumanDecision | None = None

    def __post_init__(self) -> None:
        if not self.evidence and self.proposal.verdict is not Verdict.UNVERIFIABLE:
            raise ValueError("una ficha sin evidencias solo puede ser «No verificable»")
        if self.decision is not None and not isinstance(self.decision, HumanDecision):
            raise TypeError("la decisión tiene que ser una HumanDecision")

    def with_decision(self, decision: HumanDecision) -> "Report":
        return replace(self, decision=decision)
