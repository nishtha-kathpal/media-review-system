from app.database import DB_PATH, get_connection, initialize_database


class NotificationService:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        initialize_database(self.db_path)

    def subscribe(self, user_id, media_id):
        self._validate_ids(user_id, media_id)

        with get_connection(self.db_path) as connection:
            user = connection.execute(
                "SELECT user_id FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()

            if user is None:
                raise ValueError(f"User ID {user_id} does not exist.")

            media = connection.execute(
                "SELECT media_id FROM media WHERE media_id = ?",
                (media_id,),
            ).fetchone()

            if media is None:
                raise ValueError(f"Media ID {media_id} does not exist.")

            connection.execute(
                """
                INSERT OR IGNORE INTO favorites (user_id, media_id)
                VALUES (?, ?)
                """,
                (user_id, media_id),
            )

    def unsubscribe(self, user_id, media_id):
        self._validate_ids(user_id, media_id)

        with get_connection(self.db_path) as connection:
            connection.execute(
                """
                DELETE FROM favorites
                WHERE user_id = ? AND media_id = ?
                """,
                (user_id, media_id),
            )

    def get_notifications(self, user_id, media_id):
        self._validate_ids(user_id, media_id)

        with get_connection(self.db_path) as connection:
            user = connection.execute(
                "SELECT user_id FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()

            if user is None:
                raise ValueError(f"User ID {user_id} does not exist.")

            favorite = connection.execute(
                """
                SELECT 1 FROM favorites
                WHERE user_id = ? AND media_id = ?
                """,
                (user_id, media_id),
            ).fetchone()

            if favorite is None:
                return []

            connection.row_factory = None

            notifications = connection.execute(
                """
                SELECT
                    n.notification_id,
                    r.review_id,
                    r.user_id AS reviewer_id,
                    r.comment,
                    r.rating,
                    m.title
                FROM notifications AS n
                JOIN reviews AS r
                    ON r.review_id = n.review_id
                JOIN media AS m
                    ON m.media_id = r.media_id
                WHERE n.user_id = ?
                  AND r.media_id = ?
                  AND n.is_read = 0
                  AND r.user_id != n.user_id
                ORDER BY n.notification_id
                """,
                (user_id, media_id),
            ).fetchall()

            if notifications:
                notification_ids = [
                    row[0] for row in notifications
                ]
                placeholders = ",".join(
                    "?" for _ in notification_ids
                )

                connection.execute(
                    f"""
                    UPDATE notifications
                    SET is_read = 1
                    WHERE notification_id IN ({placeholders})
                    """,
                    notification_ids,
                )

        return [
            {
                "notification_id": row[0],
                "review_id": row[1],
                "reviewer_id": row[2],
                "comment": row[3],
                "rating": row[4],
                "title": row[5],
            }
            for row in notifications
        ]

    @staticmethod
    def _validate_ids(user_id, media_id):
        for name, value in (
            ("User ID", user_id),
            ("Media ID", media_id),
        ):
            if isinstance(value, bool):
                raise ValueError(f"{name} must be a positive integer.")

            try:
                parsed = int(value)
            except (TypeError, ValueError):
                raise ValueError(
                    f"{name} must be a positive integer."
                ) from None

            if parsed <= 0 or str(parsed) != str(value).strip():
                raise ValueError(
                    f"{name} must be a positive integer."
                )
