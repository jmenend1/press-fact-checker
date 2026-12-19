"""Llama a las API reales. Solo se ejecuta en el trabajo semanal, con «-m live»."""

from datetime import UTC, date, datetime, timedelta

import pytest

from fact_checker.adapters.indicator_catalog import YamlIndicatorCatalog
from fact_checker.adapters.official_data import FileSnapshotStore, build_official_source
from fact_checker.adapters.official_http import OfficialHttpClient
from fact_checker.adapters.system_clock import SystemClock
from fact_checker.domain.claim import Period
from fact_checker.domain.periods import Frequency

pytestmark = pytest.mark.live

CATALOG = YamlIndicatorCatalog.default()
# El INE deja de actualizar códigos sin retirarlos: EPA815 se quedó en 2023
MAX_AGE = {
    Frequency.MONTHLY: timedelta(days=150),
    Frequency.QUARTERLY: timedelta(days=270),
    Frequency.YEARLY: timedelta(days=950),
}


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    store = FileSnapshotStore(tmp_path_factory.mktemp("snapshots"))
    return build_official_source(CATALOG, OfficialHttpClient(), SystemClock(), store)


@pytest.mark.parametrize(
    "indicator,territory",
    [(i, t) for i in CATALOG.all() for t in sorted(i.territories)],
    ids=lambda value: value if isinstance(value, str) else value.id,
)
def test_every_series_is_still_published(source, indicator, territory):
    today = datetime.now(UTC).date()
    data = source.get_data(indicator.id, Period(date(2020, 1, 1), today), territory)
    assert data is not None
    assert today - data.observations[-1].period.end <= MAX_AGE[indicator.frequency]
