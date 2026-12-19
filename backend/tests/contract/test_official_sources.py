"""Los adaptadores frente a respuestas reales del INE y Eurostat."""

from datetime import date
from decimal import Decimal as D

import pytest

from fact_checker.adapters.eurostat import EurostatAdapter
from fact_checker.adapters.indicator_catalog import (
    EurostatLocation,
    IneLocation,
    YamlIndicatorCatalog,
)
from fact_checker.adapters.ine import INEAdapter
from fact_checker.adapters.official_http import OfficialHttpClient
from fact_checker.application.ports import SourceUnavailable
from fact_checker.domain.claim import Period
from fact_checker.domain.periods import month, quarter, year
from tests.official_sources import NOW, FixedClock, fixture, http_client, ine_fixtures, serving

CATALOG = YamlIndicatorCatalog.default()
INDICATORS = {indicator.id: indicator for indicator in CATALOG.all()}
ANY_PERIOD = Period(date(2022, 1, 1), date(2024, 12, 31))


def ine(http: OfficialHttpClient) -> INEAdapter:
    locations = {k: v for k, v in CATALOG.locations().items() if isinstance(v, IneLocation)}
    return INEAdapter(http, FixedClock(), INDICATORS, locations)


def eurostat(http: OfficialHttpClient) -> EurostatAdapter:
    locations = {k: v for k, v in CATALOG.locations().items() if isinstance(v, EurostatLocation)}
    return EurostatAdapter(http, FixedClock(), INDICATORS, locations)


def values(data) -> dict[Period, D]:
    return {o.period: o.value for o in data.observations}


def test_ine_adds_up_the_age_groups_and_converts_thousands():
    data = ine(http_client(ine_fixtures)).get_data("unemployed_under_25", ANY_PERIOD, "ES")
    assert len(data.observations) == 12
    assert values(data)[quarter(2023, 4)] == 481_000
    assert values(data)[quarter(2024, 4)] == 434_400
    assert data.unit == "personas"


def test_ine_data_says_where_and_when_it_comes_from():
    data = ine(http_client(ine_fixtures)).get_data("unemployed_under_25", ANY_PERIOD, "ES")
    assert data.evidence.url == "https://www.ine.es/jaxiT3/Tabla.htm?t=65332"
    assert data.evidence.retrieved_at == NOW
    assert data.request_urls == tuple(
        f"https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/{code}?date=20220101:20241231"
        for code in ("EPA387809", "EPA387815")
    )


@pytest.mark.parametrize(
    "indicator_id,file,slot,value",
    [
        ("home_sales", "ine_ETDP1826.json", month(2025, 12), None),
        ("rent_price_index", "ine_IPVA4962.json", year(2024), D("122.92")),
    ],
)
def test_ine_periods_follow_the_frequency_of_the_series(indicator_id, file, slot, value):
    data = ine(serving(fixture(file))).get_data(indicator_id, ANY_PERIOD, "ES")
    assert slot in values(data)
    assert value is None or values(data)[slot] == value


def test_ine_series_without_dates_are_read():
    # Los datos más antiguos del IPC llegan sin el campo «Fecha»
    content = fixture("ine_IPC290750_without_dates.json")
    data = ine(serving(content)).get_data("cpi_annual_rate", ANY_PERIOD, "ES")
    assert values(data)[month(1962, 1)] == D("0.4")


def test_ine_without_data_returns_nothing():
    content = fixture("ine_empty.json")
    source = ine(serving(content))
    assert source.get_data("unemployment_rate_under_25", ANY_PERIOD, "ES") is None


@pytest.mark.parametrize("territory", ["EU", "ES-MD", "../ES"])
def test_a_territory_outside_the_catalog_is_never_requested(territory):
    def unreachable(_):
        pytest.fail("no debe salir ninguna petición")

    source = ine(http_client(unreachable))
    assert source.get_data("unemployed_under_25", ANY_PERIOD, territory) is None


SERIES = '{"COD": "EPA452436", "Data": [%s]}'


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(b"<!DOCTYPE html><h1>Aviso a usuarios</h1>", id="error-page"),
        pytest.param(b"{}", id="other-format"),
        pytest.param(fixture("ine_EPA387809.json"), id="another-series"),
        pytest.param(
            (SERIES % '{"Anyo": 2024, "FK_Periodo": 99, "Valor": 1}').encode(),
            id="unknown-period",
        ),
    ],
)
def test_an_unexpected_ine_answer_is_not_data(content):
    with pytest.raises(SourceUnavailable):
        ine(serving(content)).get_data("unemployment_rate_under_25", ANY_PERIOD, "ES")


def test_secret_and_empty_ine_values_are_left_out():
    rows = (
        '{"Anyo": 2024, "FK_Periodo": 19, "Valor": null},'
        '{"Anyo": 2024, "FK_Periodo": 20, "Valor": 5, "Secreto": true},'
        '{"Anyo": 2024, "FK_Periodo": 21, "Valor": 26.89}'
    )
    source = ine(serving((SERIES % rows).encode()))
    data = source.get_data("unemployment_rate_under_25", ANY_PERIOD, "ES")
    assert values(data) == {quarter(2024, 3): D("26.89")}


def test_eurostat_reads_json_stat():
    requested = []

    def answer(request):
        requested.append(request.url)
        return serving(fixture("eurostat_une_rt_m.json")).client.send(request)

    last_quarter = quarter(2024, 4)
    source = eurostat(http_client(answer))
    data = source.get_data("harmonised_unemployment_rate", last_quarter, "ES")
    assert list(values(data)) == [month(2024, 10), month(2024, 11), month(2024, 12)]
    assert all(5 < value < 20 for value in values(data).values())
    (url,) = requested
    assert dict(url.params) == {
        "freq": "M",
        "s_adj": "SA",
        "age": "TOTAL",
        "sex": "T",
        "unit": "PC_ACT",
        "geo": "ES",
        "sinceTimePeriod": "2024-10",
        "untilTimePeriod": "2024-12",
    }


def test_eurostat_without_data_returns_nothing():
    source = eurostat(serving(fixture("eurostat_empty.json")))
    assert source.get_data("harmonised_unemployment_rate", ANY_PERIOD, "ES") is None
    assert source.get_data("harmonised_unemployment_rate", ANY_PERIOD, "ES-MD") is None


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(fixture("eurostat_two_series.json"), id="two-series"),
        pytest.param(b'{"error": [{"status": 404}]}', id="error"),
        pytest.param(
            fixture("eurostat_une_rt_m.json").replace(b"2024-10", b"2024-W1"), id="unknown-period"
        ),
    ],
)
def test_an_unexpected_eurostat_answer_is_not_data(content):
    with pytest.raises(SourceUnavailable):
        eurostat(serving(content)).get_data("harmonised_unemployment_rate", ANY_PERIOD, "ES")
