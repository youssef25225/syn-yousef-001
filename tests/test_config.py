from summ_validation.config import get_settings

def test_defaults_without_env(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for k in ("VALIDATION_API_BASE_URL", "VALIDATION_API_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    s = get_settings()
    assert s.base_url == ""
    assert not s.is_api_configured
    assert s.path == "/validate"

