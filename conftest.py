"""Pytest bootstrap: корень репозитория в sys.path, тихие логи в тестах."""

import logging

logging.disable(logging.CRITICAL)
