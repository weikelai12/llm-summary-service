"""LLM-модуль: токен, вызов модели, таймауты, ретраи, типизация ошибок."""

import time
import uuid
from typing import Optional

import requests
from requests.exceptions import ConnectionError, RequestException, Timeout

from config.logging_config import get_logger
from config.settings import Settings

logger = get_logger(__name__)


class LLMError(Exception):
    """Базовая ошибка вызова LLM."""


class LLMAuthError(LLMError):
    """Доступ не настроен или учётные данные отклонены (4xx)."""


class LLMNetworkError(LLMError):
    """Таймаут или сетевая ошибка."""


class LLMServiceError(LLMError):
    """Провайдер недоступен (5xx)."""


class LLMEmptyResponse(LLMError):
    """Пустой или битый ответ модели."""


class GigaChatClient:
    """Минимальный клиент GigaChat с кешем токена и ретраями."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._token: Optional[str] = None
        self._token_expires_at_ms = 0

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        attempts = self._settings.max_retries + 1
        last_error: Optional[LLMError] = None
        for attempt in range(1, attempts + 1):
            try:
                return self._complete_once(system_prompt, user_prompt, attempt)
            except (LLMNetworkError, LLMServiceError) as error:
                last_error = error
                logger.warning("LLM attempt failed", extra={"attempt": attempt})
                if attempt == attempts:
                    break
                time.sleep(0.5 * attempt)
        raise last_error or LLMServiceError("LLM request failed")

    def _complete_once(self, system_prompt: str, user_prompt: str, attempt: int) -> str:
        token = self._get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self._settings.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }
        logger.info(
            "LLM request started",
            extra={"attempt": attempt, "model": self._settings.model},
        )
        started = time.monotonic()
        try:
            response = requests.post(
                self._settings.api_url,
                headers=headers,
                json=payload,
                timeout=self._settings.timeout_seconds,
                verify=self._settings.verify_tls,
            )
        except (Timeout, ConnectionError) as error:
            raise LLMNetworkError(f"network error: {error}") from error
        except RequestException as error:
            raise LLMNetworkError(f"request error: {error}") from error
        latency_ms = int((time.monotonic() - started) * 1000)
        if 400 <= response.status_code < 500:
            raise LLMAuthError(f"auth/config error, status={response.status_code}")
        if 500 <= response.status_code < 600:
            raise LLMServiceError(f"provider unavailable, status={response.status_code}")
        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise LLMEmptyResponse("malformed model response") from error
        if not isinstance(content, str) or not content.strip():
            raise LLMEmptyResponse("empty model content")
        logger.info("LLM response received", extra={"latency_ms": latency_ms})
        return content.strip()

    def _get_access_token(self) -> str:
        now_ms = time.time() * 1000
        if self._token and now_ms < self._token_expires_at_ms - 60_000:
            return self._token
        key = self._settings.auth_key
        if not key:
            raise LLMAuthError("GIGACHAT_AUTH_KEY is not set")
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "RqUID": str(uuid.uuid4()),
            "Authorization": f"Basic {key}",
        }
        try:
            response = requests.post(
                self._settings.oauth_url,
                headers=headers,
                data={"scope": "GIGACHAT_API_PERS"},
                timeout=self._settings.timeout_seconds,
                verify=self._settings.verify_tls,
            )
        except (Timeout, ConnectionError) as error:
            raise LLMNetworkError(f"oauth network error: {error}") from error
        except RequestException as error:
            raise LLMNetworkError(f"oauth request error: {error}") from error
        if 400 <= response.status_code < 500:
            raise LLMAuthError(f"oauth rejected credentials, status={response.status_code}")
        if 500 <= response.status_code < 600:
            raise LLMServiceError(f"oauth unavailable, status={response.status_code}")
        try:
            data = response.json()
            token = data["access_token"]
            expires_at = int(data.get("expires_at", 0))
        except (ValueError, KeyError, TypeError) as error:
            raise LLMEmptyResponse("malformed oauth response") from error
        self._token = token
        self._token_expires_at_ms = expires_at
        logger.info("access token refreshed")
        return token
