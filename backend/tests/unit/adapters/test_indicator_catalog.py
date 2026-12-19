import pytest
import yaml

from fact_checker.adapters.indicator_catalog import YamlIndicatorCatalog
from fact_checker.application.ports import UnknownIndicator
from fact_checker.domain.indicator import Topic

CATALOG = YamlIndicatorCatalog.default()


def entry(**changes) -> dict:
    base = {
        "id": "some_indicator",
        "name": "Un indicador",
        "topic": "employment",
        "synonyms": ["algo"],
        "operation": "EPA",
        "magnitude": "absolute_value",
        "unit": "personas",
        "frequency": "quarterly",
        "location": {"source": "INE", "table": 1, "series": {"ES": ["EPA1"]}},
    }
    return base | changes


def load(*entries: dict) -> YamlIndicatorCatalog:
    return YamlIndicatorCatalog(yaml.safe_dump(list(entries)))


def test_the_catalog_covers_the_four_topics():
    assert 15 <= len(CATALOG.all()) <= 20
    assert {indicator.topic for indicator in CATALOG.all()} == set(Topic)


def test_alternative_readings_point_both_ways():
    # Si el habla confunde A con B, también confunde B con A
    for indicator in CATALOG.all():
        for other in indicator.alternative_readings:
            assert indicator.id in CATALOG.get(other).alternative_readings


def test_every_indicator_covers_spain_and_warns_about_something():
    for indicator in CATALOG.all():
        assert "ES" in indicator.territories
        assert indicator.warnings


def test_the_unemployed_under_25_are_the_sum_of_two_groups():
    assert CATALOG.get("unemployed_under_25").summed
    assert not CATALOG.get("unemployed").summed


def test_an_unknown_indicator_is_rejected():
    with pytest.raises(UnknownIndicator):
        CATALOG.get("../../etc/passwd")


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"extra": 1}, id="unknown-field"),
        pytest.param({"magnitude": "ratio"}, id="not-a-published-magnitude"),
        pytest.param({"magnitude": "rate", "aggregation": "sum"}, id="sum-of-percentages"),
        pytest.param({"alternative_readings": ["missing_one"]}, id="unknown-alternative"),
        pytest.param({"alternative_readings": ["some_indicator"]}, id="alternative-to-itself"),
        pytest.param(
            {"location": {"source": "INE", "table": 1, "series": {"ES": ["../x?a=b"]}}},
            id="code-that-changes-the-url",
        ),
        pytest.param(
            {"location": {"source": "INE", "table": 1, "series": {"ES": []}}}, id="no-series"
        ),
        pytest.param(
            {"location": {"source": "Banco", "table": 1, "series": {"ES": ["A1"]}}},
            id="unknown-source",
        ),
    ],
)
def test_an_invalid_entry_is_rejected(changes):
    with pytest.raises(ValueError):
        load(entry(**changes))


def test_repeated_identifiers_are_rejected():
    with pytest.raises(ValueError):
        load(entry(), entry())


def test_yaml_cannot_run_code():
    with pytest.raises(yaml.YAMLError):
        YamlIndicatorCatalog("!!python/object/apply:os.system ['true']")
