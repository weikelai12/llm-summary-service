"""Бизнес-логика: пайплайн обработки запроса суммаризации."""

import re
import time
from dataclasses import dataclass
from typing import Optional

from cache.ttl_cache import TTLCache
from config.logging_config import get_logger
from config.settings import Settings
from llm.client import GigaChatClient, LLMError
from llm.prompts import build_prompts
from postprocessing.cleaner import PostprocessingError, clean_model_output

logger = get_logger(__name__)

FALLBACK_MESSAGE = "Не удалось сформировать краткое содержание автоматически."


@dataclass
class ProcessResult:
    summary: str
    source: str  # "llm" | "fallback" | "cache"
    cached: bool
    latency_ms: int


class SummarizationPipeline:
    """Оркестрация: кеш -> промпт -> LLM -> пост-обработка -> кеш."""

    def __init__(
        self,
        settings: Settings,
        llm_client: Optional[GigaChatClient] = None,
        cache: Optional[TTLCache] = None,
    ) -> None:
        self._settings = settings
        self._llm = llm_client or GigaChatClient(settings)
        self._cache = cache or TTLCache(settings.cache_ttl_seconds, settings.cache_enabled)

    def process(self, text: str, max_sentences: int) -> ProcessResult:
        started = time.monotonic()
        key = TTLCache.make_key(text, max_sentences, self._settings.model)
        cached_summary = self._cache.get(key)
        if cached_summary is not None:
            return ProcessResult(cached_summary, "cache", True, self._elapsed(started))

        system_prompt, user_prompt = build_prompts(text, max_sentences)
        logger.debug("prompt built", extra={"text_len": len(user_prompt)})

        try:
            raw = self._llm.complete(system_prompt, user_prompt)
            summary = clean_model_output(raw)
            source = "llm"
        except (LLMError, PostprocessingError) as error:
            logger.error("LLM processing failed, using fallback: %s", error)
            summary = extractive_fallback(text, self._settings.fallback_sentences)
            source = "fallback"
        else:
            self._cache.set(key, summary)

        return ProcessResult(summary, source, False, self._elapsed(started))

    @staticmethod
    def _elapsed(started: float) -> int:
        return int((time.monotonic() - started) * 1000)


def extractive_fallback(text: str, max_sentences: int) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    sentences = [item.strip() for item in sentences if item.strip()]
    if not sentences:
        return FALLBACK_MESSAGE
    return " ".join(sentences[:max_sentences])
