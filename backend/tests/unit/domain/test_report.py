from datetime import UTC, datetime

import pytest

from fact_checker.domain.evidence import Evidence, EvidenceKind
from fact_checker.domain.report import (
    DecisionAction,
    HumanDecision,
    Report,
    VerdictProposal,
)
from fact_checker.domain.verdict import Confidence, Verdict

from .test_claim import guide_claim

OFFICIAL_DATA = Evidence(
    evidence_id="ev-1",
    kind=EvidenceKind.OFFICIAL_DATA,
    source="INE",
    url="https://www.ine.es/",
    retrieved_at=datetime(2026, 12, 17, tzinfo=UTC),
)


def proposal(verdict=Verdict.MOSTLY_TRUE, confidence=Confidence.MEDIUM) -> VerdictProposal:
    return VerdictProposal(verdict=verdict, confidence=confidence, justification="…")


def test_unverifiable_proposal_has_no_confidence():
    with pytest.raises(ValueError):
        proposal(Verdict.UNVERIFIABLE, Confidence.LOW)


def test_any_other_proposal_needs_a_confidence():
    with pytest.raises(ValueError):
        proposal(Verdict.TRUE, None)


def test_report_without_evidence_can_only_be_unverifiable():
    with pytest.raises(ValueError):
        Report(claim=guide_claim(), proposal=proposal(), evidence=())


def test_report_without_evidence_accepts_unverifiable():
    report = Report(claim=guide_claim(), proposal=proposal(Verdict.UNVERIFIABLE, None), evidence=())
    assert report.proposal.verdict is Verdict.UNVERIFIABLE


def test_proposal_and_decision_are_unrelated_types():
    assert not issubclass(VerdictProposal, HumanDecision)
    assert not issubclass(HumanDecision, VerdictProposal)


def test_a_proposal_cannot_be_recorded_as_the_human_decision():
    report = Report(claim=guide_claim(), proposal=proposal(), evidence=(OFFICIAL_DATA,))
    with pytest.raises(TypeError):
        report.with_decision(report.proposal)


def test_human_decision_is_recorded_without_touching_the_proposal():
    report = Report(claim=guide_claim(), proposal=proposal(), evidence=(OFFICIAL_DATA,))
    decision = HumanDecision(action=DecisionAction.ACCEPT, decided_by="journalist-1")
    decided = report.with_decision(decision)
    assert decided.decision == decision
    assert decided.proposal == report.proposal
    assert report.decision is None


def test_correction_requires_a_verdict_and_a_reason():
    with pytest.raises(ValueError):
        HumanDecision(
            action=DecisionAction.CORRECT, decided_by="journalist-1", verdict=Verdict.FALSE
        )
    with pytest.raises(ValueError):
        HumanDecision(
            action=DecisionAction.CORRECT,
            decided_by="journalist-1",
            reason="El dato es de otro periodo",
        )


def test_correction_may_choose_any_verdict():
    # La matriz limita al sistema, no al periodista
    decision = HumanDecision(
        action=DecisionAction.CORRECT,
        decided_by="journalist-1",
        verdict=Verdict.TRUE,
        reason="Habla del número de parados",
    )
    assert decision.verdict is Verdict.TRUE


@pytest.mark.parametrize("action", [DecisionAction.ACCEPT, DecisionAction.DISCARD])
def test_only_a_correction_carries_a_verdict(action):
    with pytest.raises(ValueError):
        HumanDecision(action=action, decided_by="journalist-1", verdict=Verdict.FALSE)
