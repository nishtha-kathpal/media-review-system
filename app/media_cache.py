import json
import logging
import os

try:
    import redis
except ImportError:
    redis = None


logger = logging.getLogger(__name__)


class MediaCache:
    """Optional Redis cache with visible CLI cache activity."""

    PREFIX = "media_review:"

    def __init__(self, url=None, default_ttl=30):
        self.url = url or os.getenv(
            "REDIS_URL",
            "redis://localhost:6379/0",
        )
        self.default_ttl = max(1, int(default_ttl))
        self.client = None
        self.local_hits = 0
        self.local_misses = 0

        if redis is None:
            print("[CACHE DISABLED] Install the redis package.")
            return

        try:
            client = redis.Redis.from_url(
                self.url,
                decode_responses=True,
                socket_connect_timeout=1,
                socket_timeout=1,
            )
            client.ping()
            self.client = client
            print("[CACHE READY] Connected to Redis.")

        except Exception as exc:
            logger.warning("Redis unavailable: %s", exc)
            print(f"[CACHE BYPASS] Redis unavailable: {exc}")

    @property
    def available(self):
        return self.client is not None

    def get(self, key):
        """Get cached JSON and print HIT or MISS."""
        if not self.available:
            self.local_misses += 1
            print(f"[CACHE BYPASS] {key}")
            return None

        try:
            value = self.client.get(key)

            if value is None:
                self.client.incr(self.PREFIX + "stats:misses")
                self.local_misses += 1
                print(f"[CACHE MISS] {key}")
                return None

            try:
                result = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                self.client.delete(key)
                self.client.incr(self.PREFIX + "stats:misses")
                self.local_misses += 1
                print(f"[CACHE MISS] Invalid entry removed: {key}")
                return None

            self.client.incr(self.PREFIX + "stats:hits")
            self.local_hits += 1
            print(f"[CACHE HIT] {key}")
            return result

        except Exception as exc:
            self.local_misses += 1
            logger.warning("Redis GET failed: %s", exc)
            print(f"[CACHE BYPASS] GET failed: {exc}")
            return None

    def set(self, key, value, ttl=None):
        """Cache a JSON value and print when successful."""
        if not self.available:
            return False

        ttl = self.default_ttl if ttl is None else max(1, int(ttl))

        try:
            self.client.setex(
                key,
                ttl,
                json.dumps(value, default=str),
            )
            print(f"[CACHE SET] {key} (TTL: {ttl}s)")
            return True

        except Exception as exc:
            logger.warning("Redis SET failed: %s", exc)
            print(f"[CACHE ERROR] Could not store {key}: {exc}")
            return False

    def delete(self, key):
        if not self.available:
            return False

        try:
            deleted = self.client.delete(key)
            print(f"[CACHE DELETE] {key} (deleted: {deleted})")
            return True
        except Exception as exc:
            logger.warning("Redis DELETE failed: %s", exc)
            print(f"[CACHE ERROR] Delete failed: {exc}")
            return False

    def delete_pattern(self, pattern):
        """Delete matching keys using SCAN, not KEYS."""
        if not self.available:
            print("[CACHE BYPASS] Cannot delete keys; Redis is unavailable.")
            return False

        try:
            keys = list(self.client.scan_iter(match=pattern))
            deleted = 0

            if keys:
                deleted = self.client.delete(*keys)

            print(
                f"[CACHE FLUSH] Pattern: {pattern} | "
                f"Entries deleted: {deleted}"
            )
            return True

        except Exception as exc:
            logger.warning("Cache pattern deletion failed: %s", exc)
            print(f"[CACHE ERROR] Flush failed: {exc}")
            return False

    def flush(self):
        """Clear this application's cache keys, not the entire Redis DB."""
        if not self.available:
            print("[CACHE BYPASS] Redis unavailable; nothing flushed.")
            return False

        patterns = (
            "media_review:*",
            "media:list:*",
            "media:top_rated:*",
            "media:search:*",
        )

        try:
            keys = set()

            for pattern in patterns:
                keys.update(self.client.scan_iter(match=pattern))

            deleted = 0
            if keys:
                deleted = self.client.delete(*keys)

            print(f"[CACHE FLUSH] Completed. Entries deleted: {deleted}")
            return True

        except Exception as exc:
            logger.warning("Cache flush failed: %s", exc)
            print(f"[CACHE ERROR] Flush failed: {exc}")
            return False

    def get_version(self, namespace="top_rated"):
        if not self.available:
            return 1

        try:
            value = self.client.get(
                f"{self.PREFIX}version:{namespace}"
            )
            return int(value) if value is not None else 1
        except Exception as exc:
            logger.warning("Version lookup failed: %s", exc)
            return 1

    def bump_version(self, namespace="top_rated"):
        if not self.available:
            return False

        try:
            self.client.incr(
                f"{self.PREFIX}version:{namespace}"
            )
            print(f"[CACHE INVALIDATE] Version bumped: {namespace}")
            return True
        except Exception as exc:
            logger.warning("Version update failed: %s", exc)
            print(f"[CACHE ERROR] Version update failed: {exc}")
            return False

    def stats(self):
        if self.available:
            try:
                hits = int(
                    self.client.get(self.PREFIX + "stats:hits") or 0
                )
                misses = int(
                    self.client.get(self.PREFIX + "stats:misses") or 0
                )
            except Exception:
                hits = self.local_hits
                misses = self.local_misses
        else:
            hits = self.local_hits
            misses = self.local_misses

        total = hits + misses

        return {
            "hits": hits,
            "misses": misses,
            "total": total,
            "hit_ratio": hits / total if total else 0.0,
        }

    def reset_stats(self):
        self.local_hits = 0
        self.local_misses = 0

        if not self.available:
            return False

        try:
            self.client.delete(
                self.PREFIX + "stats:hits",
                self.PREFIX + "stats:misses",
            )
            print("[CACHE STATS] Counters reset.")
            return True
        except Exception as exc:
            logger.warning("Could not reset cache stats: %s", exc)
            return False
