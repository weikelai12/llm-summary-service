"""In-memory кеш с TTL для повторяющихся запросов."""

import hashlib
import threading
import time
from typing import Dict, Optional, Tuple

from config.logging_config import get_logger

logger = get_logger("cache")


class TTLCache:
    def __init__(self, ttl_seconds: int, enabled: bool = True) -> None:
        self._ttl = ttl_seconds
        self._enabled = enabled
        self._lock = threading.Lock()
        self._store: Dict[str, Tuple[float, str]] = {}
        self.hits = 0
        self.misses = 0

    @staticmethod
    def make_key(text: str, max_sentences: int, model: str) -> str:
        raw = f"{model}|{max_sentences}|{text.strip()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[str]:
        if not self._enabled:
            self.misses += 1
            logger.info("cache miss (disabled)", extra={"cache_key": key[:12]})
            return None
        with self._lock:
            self._purge_expired()
            entry = self._store.get(key)
            if entry is None:
                self.misses += 1
                logger.info("cache miss", extra={"cache_key": key[:12]})
                return None
            self.hits += 1
            logger.info("cache hit", extra={"cache_key": key[:12]})
            return entry[1]

    def set(self, key: str, value: str) -> None:
        if not self._enabled:
            return
        with self._lock:
            self._store[key] = (time.monotonic() + self._ttl, value)
            logger.debug("cache entry stored", extra={"cache_key": key[:12]})

    def _purge_expired(self) -> None:
        now = time.monotonic()
        expired = [key for key, (exp, _) in self._store.items() if exp <= now]
        for key in expired:
            del self._store[key]
        if expired:
            logger.debug("purged %d expired cache entries", len(expired))
