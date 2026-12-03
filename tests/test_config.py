import pytest

from summ_validation.config import get_settings


def _clear_config(monkeypatch):
    for key in (
        "VALIDATION_API_BASE_URL",
        "VALIDATION_API_PATH",
        "VALIDATION_API_TOKEN",
        "VALIDATION_API_TIMEOUT_SECONDS",
        "LOG_LEVEL",
    ):
        monkeypatch.delenv(key, raising=False)


def test_defaults_without_env(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    _clear_config(monkeypatch)
    settings = get_settings()
    assert settings.base_url == ""
    assert not settings.is_api_configured
    assert settings.path == "/validate"
    assert settings.timeout_seconds == 30
    assert settings.log_level == "INFO"


def test_valid_api_settings(monkeypatch):
    monkeypatch.setenv("VALIDATION_API_BASE_URL", "https://validator.example/v1/")
    monkeypatch.setenv("VALIDATION_API_PATH", "/validate")
    monkeypatch.setenv("VALIDATION_API_TOKEN", "secret")
    monkeypatch.setenv("VALIDATION_API_TIMEOUT_SECONDS", "2.5")
    monkeypatch.setenv("LOG_LEVEL", "warning")
    settings = get_settings()
    assert settings.base_url == "https://validator.example/v1"
    assert settings.path == "/validate"
    assert settings.timeout_seconds == 2.5
    assert settings.log_level == "WARNING"
    assert settings.is_api_configured


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf", "-inf", "invalid"])
def test_invalid_timeout(monkeypatch, value):
    monkeypatch.setenv("VALIDATION_API_TIMEOUT_SECONDS", value)
    with pytest.raises(ValueError, match="VALIDATION_API_TIMEOUT_SECONDS"):
        get_settings()


@pytest.mark.parametrize("value", ["ftp://example.com", "example.com", "https://", "https://host/path?q=1", "https://host/#fragment", "https://bad host"])
def test_invalid_base_url(monkeypatch, value):
    monkeypatch.setenv("VALIDATION_API_BASE_URL", value)
    with pytest.raises(ValueError, match="VALIDATION_API_BASE_URL"):
        get_settings()


@pytest.mark.parametrize("value", ["", "validate", "//other/path", "https://host/path", "/validate?x=1", "/validate#x", "/bad path"])
def test_invalid_api_path(monkeypatch, value):
    monkeypatch.setenv("VALIDATION_API_PATH", value)
    with pytest.raises(ValueError, match="VALIDATION_API_PATH"):
        get_settings()


@pytest.mark.parametrize("value", ["", "TRACE", "NOT_A_LEVEL"])
def test_invalid_log_level(monkeypatch, value):
    monkeypatch.setenv("LOG_LEVEL", value)
    with pytest.raises(ValueError, match="LOG_LEVEL"):
        get_settings()


def test_offline_mode_does_not_require_url_or_token(monkeypatch):
    _clear_config(monkeypatch)
    settings = get_settings()
    assert settings.base_url == ""
    assert settings.token == ""
    assert not settings.is_api_configured
