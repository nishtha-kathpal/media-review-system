import sqlite3

from app.database import (
    DB_PATH,
    get_connection,
    initialize_database,
)
from app.media_factory import MediaFactory
from app.media_cache import MediaCache


class MediaService:
    """Manage media records with optional Redis caching."""

    CACHE_TTL = 30

    def __init__(self, db_path=DB_PATH, use_cache=True):
        self.db_path = db_path
        self.cache = MediaCache() if use_cache else None
        initialize_database(self.db_path)

    def _invalidate_media_cache(self):
        """Invalidate cached media lists and search results after writes."""
        if self.cache is None:
            return

        self.cache.bump_version("list")
        self.cache.bump_version("search")

    def add_media(
        self,
        media_type,
        title,
        genre=None,
        year=None,
        seasons=None,
        duration_minutes=None,
        artist=None,
    ):
        """Create and save a movie, web show, or song."""

        media = MediaFactory.create(
            media_type=media_type,
            title=title,
            genre=genre,
            year=year,
            seasons=seasons,
            duration_minutes=duration_minutes,
            artist=artist,
        )

        if media is None:
            raise ValueError("Invalid media type")

        if media.year is not None and not 1888 <= media.year <= 2100:
            raise ValueError("Year must be between 1888 and 2100")

        if media.media_type == "WebShow":
            if media.seasons is not None and media.seasons <= 0:
                raise ValueError("Seasons must be greater than zero")

        if media.media_type in ("Movie", "Song"):
            if (
                media.duration_minutes is not None
                and media.duration_minutes <= 0
            ):
                raise ValueError("Duration must be greater than zero")

        if media.media_type == "Song" and media.artist:
            media.artist = media.artist.strip() or None

        with get_connection(self.db_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO media (
                    media_type,
                    title,
                    genre,
                    year,
                    seasons,
                    duration_minutes,
                    artist
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    media.media_type,
                    media.title,
                    media.genre,
                    media.year,
                    getattr(media, "seasons", None),
                    getattr(media, "duration_minutes", None),
                    getattr(media, "artist", None),
                ),
            )
            media_id = cursor.lastrowid

        # Invalidate cached data only after the database write succeeds.
        self._invalidate_media_cache()

        return media_id

    def list_media(self):
        """Return all media, using Redis when available."""

        cache_key = None

        if self.cache is not None:
            version = self.cache.get_version("list")
            cache_key = f"media_review:list:v{version}"

            cached_results = self.cache.get(cache_key)

            if cached_results is not None:
                return cached_results

        # Cache miss: fetch the results from SQLite.
        with get_connection(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            rows = connection.execute(
                """
                SELECT
                    media_id,
                    media_type,
                    title,
                    genre,
                    year,
                    seasons,
                    duration_minutes,
                    artist,
                    created_at
                FROM media
                ORDER BY media_id ASC, title ASC
                """
            ).fetchall()

            results = [dict(row) for row in rows]

        # Store the database result in Redis for subsequent requests.
        if self.cache is not None and cache_key is not None:
            self.cache.set(
                cache_key,
                results,
                ttl=self.CACHE_TTL,
            )

        return results


    
    def search_media(self, title):
        """Search for an exact title, ignoring letter case."""
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Search title cannot be empty.")

        title = title.strip()

        version = self.cache.get_version("search") if self.cache else 1
        cache_key = f"media_review:search:exact:v{version}:{title.casefold()}"

        if self.cache:
            cached_results = self.cache.get(cache_key)
            if cached_results is not None:
                return cached_results

        with get_connection(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute(
                """
                SELECT *
                FROM media
                WHERE title = ? COLLATE NOCASE
                ORDER BY title
                """,
                (title,)
            ).fetchall()

            results = [dict(row) for row in rows]

        if self.cache:
            if self.cache.get_version("search") == version:
                self.cache.set(cache_key, results, ttl=30)

        return results


    def search_by_title(self, title):
        """Search for titles containing the supplied text."""
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Search title cannot be empty.")

        title = title.strip()

        version = self.cache.get_version("search") if self.cache else 1
        cache_key = f"media_review:search:partial:v{version}:{title.casefold()}"

        if self.cache:
            cached_results = self.cache.get(cache_key)
            if cached_results is not None:
                return cached_results

        with get_connection(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute(
                """
                SELECT *
                FROM media
                WHERE title LIKE ? COLLATE NOCASE
                ORDER BY title
                """,
                (f"%{title}%",)
            ).fetchall()

            results = [dict(row) for row in rows]

        if self.cache:
            if self.cache.get_version("search") == version:
                self.cache.set(cache_key, results, ttl=30)

        return results

  