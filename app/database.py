import sqlite3
from pathlib import Path
from contextlib import contextmanager

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "data" / "media_review.db"


@contextmanager
def get_connection(db_path=DB_PATH):
    connection = sqlite3.connect(
        str(db_path),
        timeout=30,
    )

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")

        yield connection

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



def initialize_database(db_path=DB_PATH):

    with get_connection(db_path) as connection:

        connection.execute("PRAGMA journal_mode = WAL")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS media (
                media_id INTEGER PRIMARY KEY AUTOINCREMENT,
                media_type TEXT NOT NULL
                    CHECK (media_type IN ('Movie', 'WebShow', 'Song')),
                title TEXT NOT NULL,
                genre TEXT,
                year INTEGER CHECK (
                    year IS NULL OR year BETWEEN 1888 AND 2100
                ),
                seasons INTEGER CHECK (
                    seasons IS NULL OR seasons > 0
                ),
                duration_minutes INTEGER CHECK (
                    duration_minutes IS NULL OR duration_minutes > 0
                ),
                artist TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_media_title
            ON media(title COLLATE NOCASE)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_media_type
            ON media(media_type)
            """
        )




        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                review_id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,
                media_id INTEGER NOT NULL,

                rating REAL NOT NULL
                    CHECK (rating >= 0 AND rating <= 5),

                comment TEXT NOT NULL
                    CHECK (length(trim(comment)) > 0),

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(user_id)
                    ON DELETE CASCADE,

                FOREIGN KEY (media_id)
                    REFERENCES media(media_id)
                    ON DELETE CASCADE
            )
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_reviews_media_id
            ON reviews(media_id)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_reviews_user_id
            ON reviews(user_id)
            """
        )





        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS favorites (
                user_id INTEGER NOT NULL,
                media_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, media_id),
                FOREIGN KEY (user_id)
                    REFERENCES users(user_id)
                    ON DELETE CASCADE,
                FOREIGN KEY (media_id)
                    REFERENCES media(media_id)
                    ON DELETE CASCADE
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS notifications (
                notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                review_id INTEGER NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (user_id, review_id),
                FOREIGN KEY (user_id)
                    REFERENCES users(user_id)
                    ON DELETE CASCADE,
                FOREIGN KEY (review_id)
                    REFERENCES reviews(review_id)
                    ON DELETE CASCADE
            )
            """
        )




        connection.execute("PRAGMA journal_mode = WAL")



if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully")
