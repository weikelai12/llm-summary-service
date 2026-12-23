# LLM Summarization Service

End-to-end сервис суммаризации текста на базе LLM (GigaChat), оформленный как production-like решение: слоистая архитектура, обработка ошибок с fallback, TTL-кеширование, структурированное логирование, конфигурация через переменные окружения и CI-пайплайн.

## Сценарий

Пользователь отправляет текст и желаемый объём краткого содержания; сервис возвращает суммаризацию, источник ответа и метрики.

- **Вход:** `POST /process` → `{"text": str (10–5000 символов), "max_sentences": int (1–10, default 3)}`
- **Выход:** `{"request_id", "summary", "source": "llm" | "cache" | "fallback", "cached", "latency_ms"}`

## Архитектура

~~~text
HTTP-клиент
   │  POST /process (JSON)
   ▼
API (FastAPI) ── валидация схемы (422 при ошибке)
   ▼
Business logic (services/pipeline.py)
   │  1) поиск в кеше  2) промпт  3) вызов LLM  4) пост-обработка  5) запись в кеш
   ├──────────────► cache/ttl_cache.py      (TTL, hit/miss-логи)
   ├──────────────► llm/prompts.py          (system + user промпт)
   ├──────────────► llm/client.py           (OAuth-токен, таймауты, ретраи, типы ошибок)
   └──────────────► postprocessing/cleaner.py (очистка и проверка ответа)
   ▼
Ответ client'у + структурированные логи на каждом этапе (config/logging_config.py)
Конфигурация всех слоёв — config/settings.py (только переменные окружения)
~~~

| Компонент | Файл | Ответственность |
|-----------|------|-----------------|
| API | `api/routes.py` | приём запроса, валидация, статусы, response-модель |
| Бизнес-логика | `services/pipeline.py` | оркестрация: кеш → промпт → LLM → пост-обработка → кеш; fallback |
| LLM-модуль | `llm/client.py`, `llm/prompts.py` | токен, вызов модели, таймауты, ретраи, типизация ошибок; промпты |
| Пост-обработка | `postprocessing/cleaner.py` | очистка fenced-блоков, пустых строк; проверка непустого результата |
| Кеш | `cache/ttl_cache.py` | ключ sha256(model\|max_sentences\|text), TTL, purge, hit/miss-логи |
| Конфигурация | `config/settings.py` | env-переменные, профили dev/prod, без хардкода |
| Логирование | `config/logging_config.py` | уровни, plain-формат (dev), JSON-формат (prod) |
| Точка входа | `main.py` | запуск uvicorn одной командой |

## Структура проекта

~~~text
llm-summary-service/
├── main.py
├── requirements.txt
├── requirements-dev.txt
├── ruff.toml
├── conftest.py
├── .env.example
├── .gitignore
├── .github/
│   └── workflows/ci.yml
├── api/
│   └── routes.py
├── services/
│   └── pipeline.py
├── llm/
│   ├── client.py
│   └── prompts.py
├── postprocessing/
│   └── cleaner.py
├── cache/
│   └── ttl_cache.py
├── config/
│   ├── settings.py
│   └── logging_config.py
├── tests/
│   ├── fakes.py
│   ├── test_api.py
│   ├── test_cache.py
│   ├── test_cleaner.py
│   └── test_pipeline.py
└── docs/
    ├── TESTING.md
    └── screenshots/
~~~

## Быстрый старт

~~~bash
python -m venv venv
source venv/bin/activate          # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env              # Windows: Copy-Item .env.example .env
# заполнить .env: GIGACHAT_AUTH_KEY=<ключ>
python main.py                    # запуск одной командой
~~~

Сервис: `http://127.0.0.1:8000`, интерактивная документация: `http://127.0.0.1:8000/docs`.

## Конфигурация

Все настройки — через переменные окружения (хардкода нет). Профиль `APP_ENV=dev|prod` меняет дефолты логирования.

| Переменная | Назначение | Дефолт |
|------------|-----------|--------|
| `APP_ENV` | профиль dev/prod | `dev` |
| `GIGACHAT_AUTH_KEY` | ключ авторизации (секрет) | — |
| `GIGACHAT_MODEL` | модель | `GigaChat` |
| `GIGACHAT_OAUTH_URL` / `GIGACHAT_API_URL` | эндпоинты провайдера | URL Сбера |
| `GIGACHAT_VERIFY_TLS` | проверка TLS-сертификатов | `1` |
| `LLM_TIMEOUT_SECONDS` | таймаут вызова | `20` |
| `LLM_MAX_RETRIES` | ретраи при сети/5xx | `2` |
| `CACHE_ENABLED` / `CACHE_TTL_SECONDS` | кеш и время жизни | `1` / `300` |
| `FALLBACK_SENTENCES` | объём fallback-выжимки | `2` |
| `LOG_LEVEL` / `LOG_JSON` | уровень и формат логов | dev: DEBUG/plain; prod: INFO/JSON |
| `HOST` / `PORT` | адрес сервера | `0.0.0.0` / `8000` |

## API

### POST /process

Запрос:

~~~json
{ "text": "Искусственный интеллект активно применяется в медицине…", "max_sentences": 2 }
~~~

Успешный ответ (200, источник — модель):

~~~json
{
  "request_id": "9da4e963cc804608835d5d334ba5ac11",
  "summary": "Искусственный интеллект используется в медицине для диагностики, в финансах для выявления мошенничества и в образовании для персонализации обучения.",
  "source": "llm",
  "cached": false,
  "latency_ms": 775
}
~~~

Повторный запрос (200, кеш):

~~~json
{ "request_id": "…", "summary": "…", "source": "cache", "cached": true, "latency_ms": 1 }
~~~

Сбой провайдера (200, fallback — экстрактивная выжимка первых предложений):

~~~json
{ "request_id": "…", "summary": "Искусственный интеллект активно применяется в медицине, финансах и образовании. Системы машинного обучения помогают врачам…", "source": "fallback", "cached": false, "latency_ms": 1 }
~~~

Ошибка валидации (422):

~~~json
{ "detail": [ { "type": "string_too_short", "loc": ["body", "text"], "msg": "String should have at least 10 characters", "input": "short", "ctx": { "min_length": 10 } } ] }
~~~

Пример вызова:

~~~bash
curl.exe -X POST http://127.0.0.1:8000/process -H "Content-Type: application/json" -d "@request.json"
~~~

### GET /health

~~~json
{ "status": "ok" }
~~~

### Коды ответов

| Код | Значение |
|-----|----------|
| 200 | успех, включая ответы из кеша и fallback |
| 422 | ошибка валидации входа (pydantic) |
| 500 | непредвиденная внутренняя ошибка (JSON без traceback) |

## Обработка ошибок и fallback

| Ситуация | Поведение |
|----------|-----------|
| Некорректный вход | 422, запрос не доходит до пайплайна |
| Таймаут / сеть | ретраи (`LLM_MAX_RETRIES`) с бэк-оффом, затем fallback |
| 4xx провайдера (ключ/доступ) | fallback, ERROR-лог с причиной |
| 5xx провайдера | ретраи, затем fallback |
| Пустой/битый ответ модели | fallback |
| Непредвиденная ошибка | 500 с JSON-телом, traceback не уходит клиенту |

Fallback — экстрактивная суммаризация: первые `FALLBACK_SENTENCES` предложений входа. Fallback-результаты **не кешируются**, чтобы не «отравлять» кеш.

## Кеширование

Ключ: `sha256(model | max_sentences | нормализованный текст)`. TTL: `CACHE_TTL_SECONDS`, устаревшие записи удаляются при обращении. Каждый lookup логируется как `cache hit` / `cache miss` с префиксом ключа.

## Логирование

Ключевые этапы: `request received` → `cache hit/miss` → `prompt built` → `LLM request started` → `LLM response received` → `request completed`, ошибки — `ERROR` с причиной. Dev: читаемые строки с уровнями. Prod: однострочный JSON:

~~~json
{"ts": "2026-12-23T13:47:40Z", "level": "INFO", "logger": "api.routes", "msg": "request completed", "request_id": "8d9bab3e…", "source": "cache", "cached": true, "latency_ms": 1}
~~~

## Тесты и линтинг

~~~bash
pip install -r requirements-dev.txt
ruff check .
pytest -q        # 15 тестов: cleaner, cache, pipeline, API (LLM замокан)
~~~

## CI

`.github/workflows/ci.yml` (GitHub Actions): установка зависимостей → `ruff check .` → `python -m compileall` → `pytest -q`. Запускается на push и pull request в `main`.

## Безопасность

- Секреты только из переменных окружения; `.env` в `.gitignore`, в репозитории лишь `.env.example`.
- Ключи и токены не логируются.
- Проверка TLS включена по умолчанию; отключение — явный флаг для локальной разработки.

## Результаты тестирования

Сценарии, команды и скриншоты — в [docs/TESTING.md](docs/TESTING.md).

## Документация

- FastAPI: https://fastapi.tiangolo.com
- GigaChat API: https://developers.sber.ru/docs/ru/gigachat/api/overview