import logging

import pytest
from pydantic import ValidationError

from app.config import load_settings


def test_load_settings_reads_both_api_keys_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "fake-openai-key")
    monkeypatch.setenv("TAVILY_API_KEY", "fake-tavily-key")

    settings = load_settings()

    assert settings.openai_api_key.get_secret_value() == "fake-openai-key"
    assert settings.tavily_api_key.get_secret_value() == "fake-tavily-key"


def test_load_settings_with_empty_key_logs_setting_name_without_values(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("TAVILY_API_KEY", "fake-tavily-key")

    with caplog.at_level(logging.ERROR), pytest.raises(ValidationError):
        load_settings()

    assert caplog.record_tuples == [("app.config", logging.ERROR, "settings_invalid")]
    assert caplog.records[0].__dict__["invalid_settings"] == "openai_api_key"
    assert "fake-tavily-key" not in str(caplog.records[0].__dict__)


def test_load_settings_with_both_keys_empty_logs_both_setting_names(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("TAVILY_API_KEY", "")

    with caplog.at_level(logging.ERROR), pytest.raises(ValidationError):
        load_settings()

    assert (
        caplog.records[0].__dict__["invalid_settings"]
        == "openai_api_key,tavily_api_key"
    )
