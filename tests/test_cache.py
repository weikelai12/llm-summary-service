import time

from cache.ttl_cache import TTLCache


def test_set_get_hit():
    cache = TTLCache(ttl_seconds=60, enabled=True)
    key = TTLCache.make_key("text", 3, "GigaChat")
    assert cache.get(key) is None
    cache.set(key, "summary")
    assert cache.get(key) == "summary"
    assert cache.hits == 1 and cache.misses == 1


def test_ttl_expiry():
    cache = TTLCache(ttl_seconds=1, enabled=True)
    key = TTLCache.make_key("text", 3, "GigaChat")
    cache.set(key, "summary")
    time.sleep(1.1)
    assert cache.get(key) is None


def test_key_depends_on_input():
    assert TTLCache.make_key("a", 1, "m") != TTLCache.make_key("b", 1, "m")
    assert TTLCache.make_key("a", 1, "m") != TTLCache.make_key("a", 2, "m")


def test_disabled_cache_always_miss():
    cache = TTLCache(ttl_seconds=60, enabled=False)
    key = TTLCache.make_key("text", 3, "GigaChat")
    cache.set(key, "summary")
    assert cache.get(key) is None
