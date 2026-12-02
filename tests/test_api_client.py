import pytest

from summ_validation.api_client import ApiNotConfiguredError, ValidationApiClient
from summ_validation.config import Settings

def test_client_refuses_without_url():
    s = Settings(base_url="", path="/validate", token="", timeout_seconds=1, log_level="INFO")
    with pytest.raises(ApiNotConfiguredError):
        ValidationApiClient(s).validate({})

@pytest.mark.live
@pytest.mark.skip(reason="Needs API docs and URL (not received).")
def test_live_validate():
    ...

