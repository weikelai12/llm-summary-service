"""Точка входа сервиса."""

import uvicorn

from config.logging_config import configure_logging
from config.settings import load_settings


def main() -> None:
    settings = load_settings()
    configure_logging(settings.log_level, settings.log_json)
    uvicorn.run("api.routes:app", host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
