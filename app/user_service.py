import sqlite3

from app.database import (
    DB_PATH,
    get_connection,
    initialize_database
)
from app.security import hash_password


class UserService:

    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        initialize_database(self.db_path)


    def create_user(self, username, password):

        username = username.strip()

        if not username:
            raise ValueError("Username cannot be empty!")

        if len(username) > 50:
            raise ValueError("Username cannot exceed 50 characters!")

        if len(password) < 8:
            raise ValueError(
                "Password must contain at least 8 characters"
            )

        password_hash = hash_password(password)


        try:
            with get_connection(self.db_path) as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO users (username, password_hash)
                    VALUES (?,?)
                    """,
                    (username, password_hash)
                )

                user_id = cursor.lastrowid

            return user_id

        except sqlite3.IntegrityError as error:
            if "username" in str(error).lower():
                raise ValueError(
                    f"Already exists! Username '{username}' already exists"
                ) from error
            raise



    def get_user(self, user_id):

        with get_connection(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            user = connection.execute(
                """
                SELECT user_id, username, created_at
                FROM users
                WHERE user_id = ?
                """,
                (user_id,)
            ).fetchone()

        return dict(user) if user else None


    def list_users(self):

        with get_connection(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            users = connection.execute(
                """
                SELECT user_id, username, created_at
                FROM users
                ORDER BY user_id
                """
            ).fetchall()

        return [dict(user) for user in users]