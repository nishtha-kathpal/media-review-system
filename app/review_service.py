import sqlite3
import time

from app.database import DB_PATH, get_connection, initialize_database
from app.media_cache import MediaCache


class ReviewService:
    """Handle reviews, recommendations, and review-related caching."""

    CACHE_TTL = 30

    def __init__(self, db_path=DB_PATH, use_cache=True):
        self.db_path = db_path
        self.cache = MediaCache() if use_cache else None
        initialize_database(self.db_path)

    def _invalidate_review_caches(self, media_id):
        """Invalidate cached review lists and top-rated results."""
        if self.cache is None:
            return

        self.cache.bump_version("top_rated")
        self.cache.bump_version(f"reviews_{media_id}")

    def submit_review(self, user_id, media_id, rating, comment):
        """Validate and save a review, then invalidate affected caches."""

        if isinstance(rating, bool):
            raise ValueError("Rating must be between 0 and 5.")

        try:
            rating = float(rating)
        except (TypeError, ValueError):
            raise ValueError("Rating must be between 0 and 5.")

        if not 0 <= rating <= 5:
            raise ValueError("Rating must be between 0 and 5.")

        if not isinstance(comment, str) or not comment.strip():
            raise ValueError("Comment cannot be empty.")

        comment = comment.strip()

        try:
            user_id = int(user_id)
            media_id = int(media_id)
        except (TypeError, ValueError):
            raise ValueError("User ID and media ID must be integers.")

        if user_id <= 0 or media_id <= 0:
            raise ValueError("User ID and media ID must be positive.")

        max_attempts = 5
        review_id = None

        for attempt in range(max_attempts):
            try:
                with get_connection(self.db_path) as connection:
                    connection.execute("BEGIN IMMEDIATE")

                    user = connection.execute(
                        "SELECT user_id FROM users WHERE user_id = ?",
                        (user_id,),
                    ).fetchone()

                    if user is None:
                        raise ValueError(
                            f"User ID {user_id} does not exist."
                        )

                    media = connection.execute(
                        "SELECT media_id FROM media WHERE media_id = ?",
                        (media_id,),
                    ).fetchone()

                    if media is None:
                        raise ValueError(
                            f"Media ID {media_id} does not exist."
                        )

                    cursor = connection.execute(
                        """
                        INSERT INTO reviews (
                            user_id,
                            media_id,
                            rating,
                            comment
                        )
                        VALUES (?, ?, ?, ?)
                        """,
                        (user_id, media_id, rating, comment),
                    )

                    review_id = cursor.lastrowid

                    # Notify users who favorited this media.
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO notifications (
                            user_id,
                            review_id
                        )
                        SELECT
                            user_id,
                            ?
                        FROM favorites
                        WHERE media_id = ?
                          AND user_id != ?
                        """,
                        (review_id, media_id, user_id),
                    )

                # The transaction has committed successfully.
                break

            except sqlite3.OperationalError as error:
                message = str(error).lower()

                is_lock_error = (
                    "locked" in message or "busy" in message
                )

                if not is_lock_error or attempt == max_attempts - 1:
                    raise

                time.sleep(0.1 * (2 ** attempt))

            except sqlite3.IntegrityError as error:
                raise ValueError(
                    "Could not save review because a database "
                    "constraint failed."
                ) from error

        if review_id is None:
            raise RuntimeError("Review could not be saved.")

        # Invalidate cached data only after a successful commit.
        self._invalidate_review_caches(media_id)

        return review_id

    def get_reviews(self, media_id):
        """Retrieve reviews for one media item using Redis caching."""

        try:
            media_id = int(media_id)
        except (TypeError, ValueError):
            raise ValueError("Media ID must be an integer.")

        if media_id <= 0:
            raise ValueError("Media ID must be positive.")

        cache_key = None

        if self.cache is not None:
            version = self.cache.get_version(
                f"reviews_{media_id}"
            )
            cache_key = (
                f"media_review:reviews:"
                f"{media_id}:v{version}"
            )

            cached_reviews = self.cache.get(cache_key)

            if cached_reviews is not None:
                return cached_reviews

        with get_connection(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            rows = connection.execute(
                """
                SELECT
                    r.review_id,
                    r.user_id,
                    u.username,
                    r.media_id,
                    r.rating,
                    r.comment,
                    r.created_at
                FROM reviews AS r
                JOIN users AS u
                    ON u.user_id = r.user_id
                WHERE r.media_id = ?
                ORDER BY r.review_id
                """,
                (media_id,),
            ).fetchall()

            results = [dict(row) for row in rows]

        if self.cache is not None and cache_key is not None:
            self.cache.set(
                cache_key,
                results,
                ttl=self.CACHE_TTL,
            )

        return results

    def top_rated(self, limit=10):
        """Return highest-rated media, with Redis caching."""

        try:
            limit = int(limit)
        except (TypeError, ValueError):
            raise ValueError("Limit must be a positive integer.")

        if limit < 1:
            raise ValueError("Limit must be greater than zero.")

        cache_key = None

        if self.cache is not None:
            version = self.cache.get_version("top_rated")
            cache_key = (
                f"media_review:top_rated:"
                f"v{version}:limit:{limit}"
            )

            cached_results = self.cache.get(cache_key)

            if cached_results is not None:
                return cached_results

        with get_connection(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            rows = connection.execute(
                """
                SELECT
                    m.media_id,
                    m.title,
                    m.media_type,
                    ROUND(AVG(r.rating), 2) AS average_rating,
                    COUNT(r.review_id) AS review_count
                FROM media AS m
                JOIN reviews AS r
                    ON r.media_id = m.media_id
                GROUP BY
                    m.media_id,
                    m.title,
                    m.media_type
                ORDER BY
                    AVG(r.rating) DESC,
                    COUNT(r.review_id) DESC,
                    m.title ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

            results = [dict(row) for row in rows]

        if self.cache is not None and cache_key is not None:
            self.cache.set(
                cache_key,
                results,
                ttl=self.CACHE_TTL,
            )

        return results

    def recommend(self, user_id, limit=10):
        """Recommend highly rated media the user has not reviewed."""

        if isinstance(user_id, bool):
            raise ValueError(
                "User ID must be a positive integer."
            )

        try:
            user_id = int(user_id)
        except (TypeError, ValueError):
            raise ValueError(
                "User ID must be a positive integer."
            )

        if user_id <= 0:
            raise ValueError(
                "User ID must be a positive integer."
            )

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit < 1
        ):
            raise ValueError(
                "Limit must be a positive integer."
            )

        with get_connection(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            user = connection.execute(
                "SELECT user_id FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()

            if user is None:
                raise ValueError(
                    f"User ID {user_id} does not exist."
                )

            rows = connection.execute(
                """
                SELECT
                    m.media_id,
                    m.media_type,
                    m.title,
                    ROUND(AVG(r.rating), 2) AS average_rating,
                    COUNT(r.review_id) AS review_count
                FROM media AS m
                JOIN reviews AS r
                    ON r.media_id = m.media_id
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM reviews AS ur
                    WHERE ur.media_id = m.media_id
                      AND ur.user_id = ?
                )
                GROUP BY
                    m.media_id,
                    m.media_type,
                    m.title
                ORDER BY
                    average_rating DESC,
                    review_count DESC,
                    m.title ASC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()

            return [dict(row) for row in rows]
