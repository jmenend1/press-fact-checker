from datetime import UTC, date, datetime
from decimal import Decimal as D

import httpx
import pytest

from fact_checker.adapters.indicator_catalog import YamlIndicatorCatalog
from fact_checker.adapters.official_data import (
    FileSnapshotStore,
    InMemorySource,
    build_official_source,
)
from fact_checker.application.check_figure import CheckFigure
from fact_checker.application.ports import Observation, OfficialData, UnknownIndicator
from fact_checker.domain.claim import Claim, ClaimType, Magnitude, Period, Relation
from fact_checker.domain.comparison import ComparisonResult
from fact_checker.domain.evidence import Evidence, EvidenceKind
from fact_checker.domain.periods import month, quarter, year
from fact_checker.domain.verdict import Verdict, admissible_verdicts
from tests.official_sources import FixedClock, http_client, ine_fixtures

CATALOG = YamlIndicatorCatalog.default()
GUIDE_CASE = Claim(
    literal_text="El paro juvenil bajó un 10 % en 2024",
    type=ClaimType.CHANGE,
    indicator="paro juvenil",
    claimed_value=D("-10"),
    precision=D("1"),
    period=year(2024),
    baseline_period=year(2023),
    territory="ES",
    ambiguous_fields=frozenset({"indicator", "magnitude", "period"}),
)


def official(tmp_path, handler) -> CheckFigure:
    source = build_official_source(
        CATALOG, http_client(handler), FixedClock(), FileSnapshotStore(tmp_path)
    )
    return CheckFigure(CATALOG, source)


def in_memory(indicator_id: str, territory: str, values: dict[Period, str]) -> OfficialData:
    return OfficialData(
        indicator_id=indicator_id,
        territory=territory,
        unit=CATALOG.get(indicator_id).unit,
        observations=tuple(Observation(period=p, value=D(v)) for p, v in values.items()),
        evidence=Evidence(
            evidence_id=f"{indicator_id}-{territory}",
            kind=EvidenceKind.OFFICIAL_DATA,
            source="INE",
            url="https://www.ine.es",
            retrieved_at=datetime(2026, 12, 19, tzinfo=UTC),
        ),
        request_urls=(),
    )


def test_guide_case_with_the_real_answers_of_ine(tmp_path):
    checked = official(tmp_path, ine_fixtures).execute(GUIDE_CASE, "unemployed_under_25")

    assert checked.comparison.result is ComparisonResult.PARTIAL
    assert [(row.matches, row.official, row.period) for row in checked.table] == [
        ("Sí", "−9,7 %", "4T 2024 frente a 4T 2023"),
        ("No", "−2,7 %", "media de 2024 frente a media de 2023"),
        ("No", "−12,7 %", "4T 2024 frente a 4T 2023"),
        ("No", "−3,6 puntos", "4T 2024 frente a 4T 2023"),
        ("No", "−7,6 %", "media de 2024 frente a media de 2023"),
        ("No", "−2,2 puntos", "media de 2024 frente a media de 2023"),
    ]
    assert checked.table[0].formula == "(434.400 − 481.000) / 481.000 = −9,7 %"
    assert checked.table[0].claimed == "−10"
    # La media de parados baja menos de la mitad de lo declarado
    assert checked.comparison.conclusion_changes
    assert Verdict.TRUE not in admissible_verdicts(checked.comparison.result)


def test_every_reading_cites_dated_evidence_with_a_fingerprint(tmp_path):
    checked = official(tmp_path, ine_fixtures).execute(GUIDE_CASE, "unemployed_under_25")
    known = {evidence.evidence_id for evidence in checked.evidence}
    assert len(known) == 2
    for row in checked.table:
        assert row.evidence_ids
        assert set(row.evidence_ids) <= known
        assert row.warnings
    for evidence in checked.evidence:
        assert evidence.url.startswith("https://www.ine.es/")
        assert FileSnapshotStore(tmp_path).load(evidence.fingerprint) is not None


@pytest.mark.parametrize("status", [404, 503])
def test_if_the_source_does_not_answer_there_is_no_data(tmp_path, status):
    check = official(tmp_path, lambda _: httpx.Response(status))
    checked = check.execute(GUIDE_CASE, "unemployed_under_25")
    assert checked.comparison.result is ComparisonResult.NO_DATA
    assert {(row.matches, row.official, row.formula) for row in checked.table} == {
        ("Sin dato", "Sin dato", None)
    }
    assert checked.evidence == ()


def test_an_indicator_outside_the_catalog_is_rejected():
    with pytest.raises(UnknownIndicator):
        CheckFigure(CATALOG, InMemorySource()).execute(GUIDE_CASE, "https://example.com")


def test_comparison_between_territories():
    slot = quarter(2026, 3)
    source = InMemorySource(
        [
            in_memory("unemployment_rate", "ES-MD", {slot: "8.18"}),
            in_memory("unemployment_rate", "ES", {slot: "10.18"}),
        ]
    )
    claim = Claim(
        literal_text="Madrid tiene menos paro que la media",
        type=ClaimType.COMPARISON,
        indicator="tasa de paro",
        magnitude=Magnitude.RATE,
        period=slot,
        territory="ES-MD",
        comparison_target="ES",
        relation=Relation.LESS_THAN,
    )
    checked = CheckFigure(CATALOG, source).execute(claim, "unemployment_rate")
    (row,) = checked.table
    assert (row.matches, row.official, row.claimed) == ("Sí", "−2,0 puntos", "Sin cifra")
    assert row.fixed_by_text
    assert len(row.evidence_ids) == 2


def test_a_record_without_a_start_asks_for_the_whole_series():
    source = InMemorySource(
        [in_memory("unemployment_rate", "ES", {quarter(2002, 1): "11.55", quarter(2002, 2): "11"})]
    )
    claim = Claim(
        literal_text="récord histórico",
        type=ClaimType.RECORD,
        indicator="tasa de paro",
        magnitude=Magnitude.RATE,
        period=quarter(2002, 2),
        territory="ES",
        relation=Relation.LOWEST,
    )
    (row,) = CheckFigure(CATALOG, source).execute(claim, "unemployment_rate").table
    assert (row.matches, row.official, row.period) == ("Sí", "11 %", "2T 2002")


def value_claim(**fields) -> Claim:
    defaults = {
        "literal_text": "texto",
        "type": ClaimType.POINT_VALUE,
        "claimed_value": D("30"),
        "precision": D("1"),
        "magnitude": Magnitude.ABSOLUTE_VALUE,
        "territory": "ES",
    }
    return Claim(**(defaults | fields))


def test_periods_are_named_as_a_journalist_would():
    values = {month(2025, n): "10" for n in range(1, 13)}
    check = CheckFigure(CATALOG, InMemorySource([in_memory("home_sales", "ES", values)]))

    def period(claim: Claim) -> str:
        return check.execute(claim, "home_sales").table[0].period

    assert period(value_claim(period=month(2025, 3))) == "03/2025"
    assert period(value_claim(period=quarter(2025, 1))) == "total de 01/2025 a 03/2025"
    assert period(value_claim(period=year(2025))) == "total de 2025"


def test_a_ratio_shows_its_formula():
    values = {quarter(2023, 4): "100", quarter(2024, 4): "210"}
    check = CheckFigure(CATALOG, InMemorySource([in_memory("employed", "ES", values)]))
    claim = value_claim(
        type=ClaimType.CHANGE,
        claimed_value=D("2"),
        magnitude=Magnitude.RATIO,
        period=quarter(2024, 4),
        baseline_period=quarter(2023, 4),
    )
    assert check.execute(claim, "employed").table[0].formula == "210 / 100 = 2,1 veces"


def test_without_a_period_nothing_is_requested():
    checked = CheckFigure(CATALOG, InMemorySource()).execute(value_claim(), "employed")
    assert (checked.table, checked.comparison.result) == ((), ComparisonResult.NO_DATA)


def test_without_a_period_the_date_of_the_text_is_used():
    values = {quarter(2024, 4): "30"}
    check = CheckFigure(CATALOG, InMemorySource([in_memory("employed", "ES", values)]))
    checked = check.execute(value_claim(text_date=date(2025, 2, 4)), "employed")
    assert checked.comparison.result is ComparisonResult.COMPATIBLE
