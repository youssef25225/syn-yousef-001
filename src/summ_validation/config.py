from __future__ import annotations

import logging
import math
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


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


def _validate_base_url(value: str) -> str:
    if not value:
        return value
    if value != value.strip() or any(char.isspace() for char in value):
        raise ValueError("VALIDATION_API_BASE_URL must be a valid absolute HTTP(S) URL.")
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("VALIDATION_API_BASE_URL must be a valid absolute HTTP(S) URL.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("VALIDATION_API_BASE_URL must not contain credentials, a query, or a fragment.")
    try:
        parsed.port
    except ValueError as exc:
        raise ValueError("VALIDATION_API_BASE_URL contains an invalid port.") from exc
    return value.rstrip("/")


def _validate_path(value: str) -> str:
    parsed = urlsplit(value)
    if (
        not value
        or value != value.strip()
        or any(char.isspace() for char in value)
        or not value.startswith("/")
        or value.startswith("//")
        or parsed.scheme
        or parsed.netloc
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("VALIDATION_API_PATH must be an absolute URL path beginning with '/' and contain no query or fragment.")
    return value


def get_settings() -> Settings:
    load_dotenv()
    base_url = _validate_base_url(os.environ.get("VALIDATION_API_BASE_URL", "").strip())
    path = _validate_path(os.environ.get("VALIDATION_API_PATH", "/validate"))
    raw_timeout = os.environ.get("VALIDATION_API_TIMEOUT_SECONDS", "30")
    try:
        timeout_seconds = float(raw_timeout)
    except (TypeError, ValueError) as exc:
        raise ValueError("VALIDATION_API_TIMEOUT_SECONDS must be a finite number greater than 0.") from exc
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("VALIDATION_API_TIMEOUT_SECONDS must be a finite number greater than 0.")

    log_level = os.environ.get("LOG_LEVEL", "INFO").strip().upper()
    if not log_level or not isinstance(getattr(logging, log_level, None), int):
        raise ValueError("LOG_LEVEL must be a valid Python logging level (DEBUG, INFO, WARNING, ERROR, or CRITICAL).")

    return Settings(
        base_url=base_url,
        path=path,
        token=os.environ.get("VALIDATION_API_TOKEN", "").strip(),
        timeout_seconds=timeout_seconds,
        log_level=log_level,
    )
