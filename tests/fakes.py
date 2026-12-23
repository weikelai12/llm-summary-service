"""Тестовые двойники LLM-клиента и фабрика настроек."""

from config.settings import Settings
from llm.client import LLMNetworkError


class FakeLLM:
    def __init__(self, response: str = "Краткое содержание текста.") -> None:
        self.response = response
        self.calls = 0

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self.calls += 1
        return self.response


class FailingLLM:
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        raise LLMNetworkError("network down")


def make_settings(**overrides) -> Settings:
    base = dict(
        app_env="test",
        host="127.0.0.1",
        port=8000,
        log_level="CRITICAL",
        log_json=False,
        oauth_url="http://localhost/oauth",
        api_url="http://localhost/api",
        model="GigaChat",
        auth_key=None,
        verify_tls=True,
        timeout_seconds=1.0,
        max_retries=0,
        cache_enabled=True,
        cache_ttl_seconds=60,
        fallback_sentences=2,
    )
    base.update(overrides)
    return Settings(**base)
