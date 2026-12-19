import traceback

import pytest

from fact_checker.api.settings import ConfigurationError, load_settings

VARIABLES = {
    "POSTGRES_HOST": "postgres",
    "POSTGRES_DB": "fact_checker",
    "POSTGRES_USER": "fact_checker",
    "POSTGRES_PASSWORD": "not-a-real-password",
}


@pytest.fixture(autouse=True)
def environment(monkeypatch):
    for name, value in VARIABLES.items():
        monkeypatch.setenv(name, value)


@pytest.mark.parametrize("name", VARIABLES)
def test_missing_variable_is_named_in_the_error(monkeypatch, name):
    monkeypatch.delenv(name)
    with pytest.raises(ConfigurationError, match=name):
        load_settings()


def test_empty_variable_counts_as_missing(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "")
    with pytest.raises(ConfigurationError, match="POSTGRES_PASSWORD"):
        load_settings()


def test_secrets_are_hidden_when_printing_settings():
    settings = load_settings()
    assert VARIABLES["POSTGRES_PASSWORD"] not in f"{settings} {settings!r}"
    assert settings.postgres_password.get_secret_value() == VARIABLES["POSTGRES_PASSWORD"]


def test_secrets_are_hidden_in_the_error_of_another_variable(monkeypatch):
    monkeypatch.delenv("POSTGRES_HOST")
    with pytest.raises(ConfigurationError) as error:
        load_settings()
    assert VARIABLES["POSTGRES_PASSWORD"] not in "".join(traceback.format_exception(error.value))
