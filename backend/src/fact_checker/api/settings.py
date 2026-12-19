from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(Exception):
    pass


class Settings(BaseSettings):
    model_config = SettingsConfigDict(frozen=True, env_ignore_empty=True)

    postgres_host: str
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr


def load_settings() -> Settings:
    try:
        return Settings()  # type: ignore[call-arg]  # los valores vienen del entorno
    except ValidationError as error:
        names = ", ".join(str(e["loc"][0]).upper() for e in error.errors())
    # Fuera del «except»: el error original incluye los valores recibidos, también los secretos
    raise ConfigurationError(f"faltan variables de entorno o no son válidas: {names}")
