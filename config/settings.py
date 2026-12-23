"""Конфигурация приложения из переменных окружения (dev/prod)."""

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


def _env_str(name: str, default: str) -> str:
    value = os.getenv(name)
    return value.strip() if value and value.strip() else default


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    try:
        return int(value) if value is not None and value.strip() else default
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    try:
        return float(value) if value is not None and value.strip() else default
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Неизменяемые настройки приложения."""

    app_env: str
    host: str
    port: int
    log_level: str
    log_json: bool
    oauth_url: str
    api_url: str
    model: str
    auth_key: Optional[str]
    verify_tls: bool
    timeout_seconds: float
    max_retries: int
    cache_enabled: bool
    cache_ttl_seconds: int
    fallback_sentences: int


def load_settings() -> Settings:
    app_env = _env_str("APP_ENV", "dev").lower()
    is_prod = app_env == "prod"
    auth_key = os.getenv("GIGACHAT_AUTH_KEY", "").strip() or None
    return Settings(
        app_env=app_env,
        host=_env_str("HOST", "0.0.0.0"),
        port=_env_int("PORT", 8000),
        log_level=_env_str("LOG_LEVEL", "INFO" if is_prod else "DEBUG").upper(),
        log_json=_env_bool("LOG_JSON", is_prod),
        oauth_url=_env_str(
            "GIGACHAT_OAUTH_URL",
            "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
        ),
        api_url=_env_str(
            "GIGACHAT_API_URL",
            "https://gigachat.devices.sberbank.ru/api/v1/chat/completions",
        ),
        model=_env_str("GIGACHAT_MODEL", "GigaChat"),
        auth_key=auth_key,
        verify_tls=_env_bool("GIGACHAT_VERIFY_TLS", True),
        timeout_seconds=_env_float("LLM_TIMEOUT_SECONDS", 20.0),
        max_retries=_env_int("LLM_MAX_RETRIES", 2),
        cache_enabled=_env_bool("CACHE_ENABLED", True),
        cache_ttl_seconds=_env_int("CACHE_TTL_SECONDS", 300),
        fallback_sentences=_env_int("FALLBACK_SENTENCES", 2),
    )
