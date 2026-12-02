from __future__ import annotations

from typing import Any

from .config import Settings

class ApiNotConfiguredError(RuntimeError):
    pass

class ValidationApiClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def validate(self, brief: dict[str, Any]) -> Any:
        if not self.settings.is_api_configured:
            raise ApiNotConfiguredError("VALIDATION_API_BASE_URL is not set (URL not received yet).")
        raise NotImplementedError("Waiting for API documentation.")

