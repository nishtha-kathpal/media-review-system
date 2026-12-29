import sqlite3
import pytest

from app.database import get_connection


def test_transaction_rolls_back_on_exception(tmp_path):
    db_path = tmp_path / "test_transactions.db"

    # Create a table for testing.
    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE reviews_test (
                review_id INTEGER PRIMARY KEY,
                comment TEXT NOT NULL
            )
            """
        )

    # Simulate an error after inserting two rows.
    with pytest.raises(RuntimeError):
        with get_connection(db_path) as connection:
            connection.execute(
                """
                INSERT INTO reviews_test (comment)
                VALUES (?)
                """,
                ("First review",),
            )

            connection.execute(
                """
                INSERT INTO reviews_test (comment)
                VALUES (?)
                """,
                ("Second review",),
            )

            # Simulate a crash or failure mid-transaction.
            raise RuntimeError("Simulated transaction failure")

    # Verify that neither insertion was saved.
    with get_connection(db_path) as connection:
        rows = connection.execute(
            "SELECT * FROM reviews_test"
        ).fetchall()

    assert rows == []


def test_transaction_commits_on_success(tmp_path):
    db_path = tmp_path / "test_success.db"

    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE reviews_test (
                review_id INTEGER PRIMARY KEY,
                comment TEXT NOT NULL
            )
            """
        )

    # Successful transaction should persist the row.
    with get_connection(db_path) as connection:
        connection.execute(
            """
            INSERT INTO reviews_test (comment)
            VALUES (?)
            """,
            ("Excellent movie",),
        )

    with get_connection(db_path) as connection:
        rows = connection.execute(
            "SELECT comment FROM reviews_test"
        ).fetchall()

    assert rows == [("Excellent movie",)]