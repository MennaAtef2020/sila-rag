"""Tests for configuration loading and validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from sila_rag.config import Settings

VALID_ENV = {
    "APP_ENV": "test",
    "POSTGRES_HOST": "db",
    "POSTGRES_PORT": "6543",
    "POSTGRES_USER": "tester",
    "POSTGRES_PASSWORD": "a-long-enough-password",
    "POSTGRES_DB": "sila_test",
    "REDIS_URL": "redis://cache:6379/1",
}


def make_settings(monkeypatch: pytest.MonkeyPatch, **overrides: str) -> Settings:
    for key, value in {**VALID_ENV, **overrides}.items():
        monkeypatch.setenv(key, value)
    return Settings(_env_file=None)


def test_valid_environment_loads(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_settings(monkeypatch)

    assert settings.app_env == "test"
    assert settings.postgres_port == 6543
    assert settings.build_database_url() == (
        "postgresql://tester:a-long-enough-password@db:6543/sila_test"
    )


def test_password_is_masked_in_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_settings(monkeypatch)

    assert settings.safe_summary()["postgres_password"] == "***"
    assert "a-long-enough-password" not in str(settings.safe_summary())


def test_short_password_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValidationError, match="POSTGRES_PASSWORD"):
        make_settings(monkeypatch, POSTGRES_PASSWORD="short")


def test_missing_password_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    for key, value in VALID_ENV.items():
        if key != "POSTGRES_PASSWORD":
            monkeypatch.setenv(key, value)

    with pytest.raises(ValidationError, match="postgres_password"):
        Settings(_env_file=None)


def test_bad_redis_scheme_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValidationError, match="REDIS_URL"):
        make_settings(monkeypatch, REDIS_URL="http://cache:6379/0")
