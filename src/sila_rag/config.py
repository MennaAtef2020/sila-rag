"""Validated application settings for Sila_Rag.

Values come from environment variables, with a local ``.env`` file as the
default source. pydantic-settings validates them when the settings object is
created, so a wrong or missing value stops the process at startup instead of
failing later during a request.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal
from urllib.parse import quote_plus

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from the environment.

    Attributes:
        app_env: Deployment target this process runs in.
        log_level: Minimum level for application logs.
        postgres_host: Host name of the PostgreSQL server.
        postgres_port: Port the PostgreSQL server listens on.
        postgres_user: Database role used by the application.
        postgres_password: Password of that role. Never logged.
        postgres_db: Database name.
        redis_url: Connection URL of the Redis instance.
        redis_port: Host port mapped to Redis by Docker Compose.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["local", "dev", "test", "prod"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    postgres_host: str = "localhost"
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_user: str = "sila"
    postgres_password: SecretStr
    postgres_db: str = "sila_rag"

    redis_url: str = "redis://localhost:6379/0"
    redis_port: int = Field(default=6379, ge=1, le=65535)

    @field_validator("postgres_password")
    @classmethod
    def _password_long_enough(cls, value: SecretStr) -> SecretStr:
        """Reject empty or trivially short database passwords.

        Args:
            value: Password read from the environment.

        Returns:
            The password unchanged when it is long enough.

        Raises:
            ValueError: If the password is shorter than 8 characters.
        """
        if len(value.get_secret_value()) < 8:
            raise ValueError("POSTGRES_PASSWORD must be at least 8 characters long")
        return value

    @field_validator("redis_url")
    @classmethod
    def _redis_url_scheme(cls, value: str) -> str:
        """Check that the Redis URL uses a scheme the client supports.

        Args:
            value: URL read from the environment.

        Returns:
            The URL unchanged when its scheme is valid.

        Raises:
            ValueError: If the URL does not start with ``redis://`` or ``rediss://``.
        """
        if not value.startswith(("redis://", "rediss://")):
            raise ValueError("REDIS_URL must start with redis:// or rediss://")
        return value

    def build_database_url(self) -> str:
        """Build the libpq connection string for PostgreSQL.

        The password is URL-encoded, so characters such as ``@`` or ``:`` in a
        password do not break the connection string.

        Returns:
            A ``postgresql://`` connection string.
        """
        password = quote_plus(self.postgres_password.get_secret_value())
        return (
            f"postgresql://{self.postgres_user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    def safe_summary(self) -> dict[str, str]:
        """Return the settings that are safe to print or log.

        Returns:
            A mapping of setting names to values, with the password masked.
        """
        return {
            "app_env": self.app_env,
            "log_level": self.log_level,
            "postgres": (
                f"{self.postgres_user}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
            ),
            "postgres_password": "***",
            "redis_url": self.redis_url,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings object, created once.

    Returns:
        The validated settings for this process.

    Raises:
        pydantic.ValidationError: If a required variable is missing or invalid.
    """
    return Settings()
