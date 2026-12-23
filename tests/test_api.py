from fastapi.testclient import TestClient

from api.routes import app, get_pipeline
from cache.ttl_cache import TTLCache
from services.pipeline import SummarizationPipeline
from tests.fakes import FailingLLM, FakeLLM, make_settings

client = TestClient(app)


def override_pipeline(llm) -> None:
    def _factory() -> SummarizationPipeline:
        return SummarizationPipeline(make_settings(), llm_client=llm, cache=TTLCache(60, True))

    app.dependency_overrides[get_pipeline] = _factory


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200


def test_process_success():
    override_pipeline(FakeLLM())
    response = client.post(
        "/process",
        json={"text": "Достаточно длинный текст для валидации.", "max_sentences": 2},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "llm"
    assert body["cached"] is False


def test_process_validation_error():
    response = client.post("/process", json={"text": "short", "max_sentences": 2})
    assert response.status_code == 422


def test_process_fallback():
    override_pipeline(FailingLLM())
    response = client.post(
        "/process",
        json={"text": "Первое предложение. Второе предложение.", "max_sentences": 2},
    )
    assert response.status_code == 200
    assert response.json()["source"] == "fallback"
