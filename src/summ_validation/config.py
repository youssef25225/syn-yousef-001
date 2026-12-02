from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

def load_dotenv(path: Path = Path(".env")) -> None:
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())

@dataclass(frozen=True)
class Settings:
    base_url: str
    path: str
    token: str
    timeout_seconds: float
    log_level: str

    @property
    def is_api_configured(self) -> bool:
        return bool(self.base_url)

def get_settings() -> Settings:
    load_dotenv()
    return Settings(
        base_url=os.environ.get("VALIDATION_API_BASE_URL", ""),
        path=os.environ.get("VALIDATION_API_PATH", "/validate"),
        token=os.environ.get("VALIDATION_API_TOKEN", ""),
        timeout_seconds=float(os.environ.get("VALIDATION_API_TIMEOUT_SECONDS", "30")),
        log_level=os.environ.get("LOG_LEVEL", "INFO"),
    )

