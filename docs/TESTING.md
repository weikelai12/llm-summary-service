# Тестирование и подтверждение работоспособности

## 1. Автотесты и линтер

~~~bash
ruff check .   # All checks passed!
pytest -q      # 15 passed
~~~

| Файл | Что проверяет |
|------|---------------|
| `tests/test_cleaner.py` | очистка fenced-блоков, схлопывание пустых строк, ошибки на пустом/не-str входе |
| `tests/test_cache.py` | set/get, hit/miss-счётчики, истечение TTL, зависимость ключа от входа, отключённый кеш |
| `tests/test_pipeline.py` | успех + кеш (LLM вызван один раз), fallback при сбое LLM, fallback не кешируется |
| `tests/test_api.py` | 200 успех, 422 валидация, 200 fallback, /health (LLM замокан через DI) |

![01 Автотесты: 15 passed](screenshots/01_tests_pass.png)

## 2. Ручные сценарии (Swagger UI)

| № | Сценарий | Действие | Ожидание | Результат |
|---|----------|----------|----------|-----------|
| 1 | Запуск сервиса | `python main.py` | uvicorn running на :8000 | ✅ |
| 2 | Документация API | открыть `/docs` | Swagger с /health и /process | ✅ |
| 3 | Корректный запрос | POST /process, длинный текст, max_sentences=2 | 200, `source=llm`, `cached=false` | ✅ latency 775 ms |
| 4 | Повторный запрос | тот же body | 200, `source=cache`, `cached=true`, лог `cache hit` | ✅ latency 1 ms |
| 5 | Ошибка ввода | `text="short"` | 422 `string_too_short`, min_length=10 | ✅ |
| 6 | Сбой провайдера | `.env` переименован → запрос | 200, `source=fallback`, ERROR-лог с причиной | ✅ |

Замер кеширования: первый запрос 775 ms (вызов модели), повторный 1 ms (кеш) — ускорение ~775×.

## 3. Скриншоты сценариев

### Запуск сервиса

![02 Запуск uvicorn](screenshots/02_server_started.png)

### Swagger UI

![03 Swagger UI](screenshots/03_swagger_ui.png)

### Успешный запрос: source=llm

![04 Успешный запрос](screenshots/04_successful_request.png)

### Повторный запрос: source=cache, 1 ms

![05 Cache hit](screenshots/05_cache_hit.png)

### Ошибка валидации: 422 string_too_short

![06 Ошибка валидации](screenshots/06_validation_error.png)

### Сбой провайдера: source=fallback

![07 Fallback](screenshots/07_fallback.png)

### CI-пайплайн проходит

![09 CI зелёный](screenshots/09_ci_green.png)

### Pull Request оформлен

![10 PR с описанием и чек-листом](screenshots/10_pull_request.png)

## 4. Инфраструктурные проверки

- [x] Сервис запускается одной командой `python main.py`
- [x] Конфигурация читается из окружения; dev/prod различаются форматом и уровнем логов
- [x] `.env` отсутствует в репозитории, есть `.env.example`
- [x] CI-пайплайн проходит (скриншот: screenshots/09_ci_green.png)
- [x] Pull Request оформлен, чек-лист заполнен (скриншот: screenshots/10_pull_request.png)

## 5. Чек-лист самопроверки

- [x] Корректный запрос → успешный ответ (source=llm)
- [x] Некорректный ввод → ошибка валидации 422
- [x] Сбой внешнего вызова → fallback-ответ без падения
- [x] Повторный запрос → ответ из кеша за 1 ms, лог cache hit
- [x] Ключевые этапы логируются с уровнями INFO/ERROR
- [x] Секретов в репозитории нет