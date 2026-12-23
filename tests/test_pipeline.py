from cache.ttl_cache import TTLCache
from services.pipeline import SummarizationPipeline
from tests.fakes import FailingLLM, FakeLLM, make_settings


def test_success_and_cache():
    llm = FakeLLM()
    pipeline = SummarizationPipeline(make_settings(), llm_client=llm, cache=TTLCache(60, True))
    first = pipeline.process("Длинный текст о чём-то важном.", 2)
    assert first.source == "llm" and not first.cached
    second = pipeline.process("Длинный текст о чём-то важном.", 2)
    assert second.source == "cache" and second.cached
    assert llm.calls == 1


def test_fallback_on_llm_failure():
    pipeline = SummarizationPipeline(make_settings(), llm_client=FailingLLM(), cache=TTLCache(60, True))
    result = pipeline.process("Первое предложение. Второе предложение. Третье предложение.", 2)
    assert result.source == "fallback"
    assert result.summary == "Первое предложение. Второе предложение."


def test_fallback_not_cached():
    cache = TTLCache(60, True)
    pipeline = SummarizationPipeline(make_settings(), llm_client=FailingLLM(), cache=cache)
    text = "Одно предложение. Ещё одно предложение."
    pipeline.process(text, 2)
    pipeline.process(text, 2)
    assert cache.get(TTLCache.make_key(text, 2, "GigaChat")) is None
