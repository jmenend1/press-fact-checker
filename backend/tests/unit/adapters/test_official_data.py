from datetime import date
from decimal import Decimal as D

import pytest

from fact_checker.adapters.indicator_catalog import YamlIndicatorCatalog
from fact_checker.adapters.official_data import (
    CorruptSnapshot,
    FileSnapshotStore,
    InMemorySource,
    SnapshotSource,
    build_official_source,
)
from fact_checker.application.ports import Observation, OfficialData, UnknownIndicator
from fact_checker.domain.claim import Period
from fact_checker.domain.evidence import Evidence, EvidenceKind
from fact_checker.domain.periods import quarter, year
from tests.official_sources import NOW, FixedClock, http_client, ine_fixtures

DATA = OfficialData(
    indicator_id="unemployed",
    territory="ES",
    unit="personas",
    observations=tuple(Observation(period=quarter(2024, n), value=D(n)) for n in (1, 2, 3, 4)),
    evidence=Evidence(
        evidence_id="unemployed-ES",
        kind=EvidenceKind.OFFICIAL_DATA,
        source="INE, EPA. Parados",
        url="https://www.ine.es/jaxiT3/Tabla.htm?t=65332",
        retrieved_at=NOW,
    ),
    request_urls=("https://servicios.ine.es/datos",),
)


def test_memory_returns_only_the_requested_period():
    source = InMemorySource([DATA])
    second_half = Period(date(2024, 7, 1), date(2024, 12, 31))
    data = source.get_data("unemployed", second_half, "ES")
    assert [o.value for o in data.observations] == [3, 4]
    assert source.get_data("unemployed", year(2020), "ES") is None
    assert source.get_data("unemployed", year(2024), "EU") is None


def test_every_query_leaves_a_copy_that_can_be_read_back(tmp_path):
    store = FileSnapshotStore(tmp_path / "snapshots")
    data = SnapshotSource(InMemorySource([DATA]), store).get_data("unemployed", year(2024), "ES")

    assert store.load(data.evidence.fingerprint) == DATA
    assert data.evidence.evidence_id == f"unemployed-ES-{data.evidence.fingerprint[:8]}"
    assert (data.evidence.url, data.evidence.retrieved_at) == (DATA.evidence.url, NOW)


def test_the_same_copy_is_saved_once(tmp_path):
    store = FileSnapshotStore(tmp_path)
    assert store.save(DATA) == store.save(DATA)
    assert len(list(tmp_path.iterdir())) == 1


def test_without_data_there_is_no_copy(tmp_path):
    source = SnapshotSource(InMemorySource(), FileSnapshotStore(tmp_path))
    assert source.get_data("unemployed", year(2024), "ES") is None
    assert list(tmp_path.iterdir()) == []


def test_an_altered_copy_is_detected(tmp_path):
    store = FileSnapshotStore(tmp_path)
    fingerprint = store.save(DATA)
    path = tmp_path / f"{fingerprint}.json"
    path.write_text(path.read_text().replace("personas", "hogares"))
    with pytest.raises(CorruptSnapshot):
        store.load(fingerprint)


def test_an_unknown_copy_does_not_exist(tmp_path):
    assert FileSnapshotStore(tmp_path).load("0" * 64) is None


@pytest.mark.parametrize("fingerprint", ["", "../../etc/passwd", "ABC", "0" * 63 + "/"])
def test_a_fingerprint_cannot_be_a_path(tmp_path, fingerprint):
    with pytest.raises(ValueError):
        FileSnapshotStore(tmp_path).load(fingerprint)


def test_each_indicator_goes_to_its_source(tmp_path):
    hosts = []

    def record(request):
        hosts.append(request.url.host)
        return ine_fixtures(request)

    source = build_official_source(
        YamlIndicatorCatalog.default(),
        http_client(record),
        FixedClock(),
        FileSnapshotStore(tmp_path),
    )
    assert source.get_data("unemployment_rate_under_25", year(2024), "ES") is not None
    with pytest.raises(Exception, match="404"):
        source.get_data("hicp_annual_rate", year(2024), "ES")
    assert hosts == ["servicios.ine.es", "ec.europa.eu"]
    with pytest.raises(UnknownIndicator):
        source.get_data("missing", year(2024), "ES")
