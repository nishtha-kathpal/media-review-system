from app.database import get_connection, initialize_database
from app.media_service import MediaService
from app.review_service import ReviewService


def test_top_rated_orders_by_average_rating(tmp_path):
    db_path = tmp_path / "test_media.db"

    initialize_database(db_path)

    media_service = MediaService(db_path=db_path)
    review_service = ReviewService(
        db_path=db_path,
        use_cache=False,
    )

    # Create a user.
    with get_connection(db_path) as connection:
        connection.execute(
            """
            INSERT INTO users (username, password_hash)
            VALUES (?, ?)
            """,
            ("test_user", "dummy_hash"),
        )
        user_id = connection.execute(
            "SELECT user_id FROM users WHERE username = ?",
            ("test_user",),
        ).fetchone()[0]

    # Create two media items.
    media_a = media_service.add_media(
        "movie", "Movie A", 2024
    )
    media_b = media_service.add_media(
        "movie", "Movie B", 2025
    )

    # Movie A average: (4 + 5) / 2 = 4.5
    review_service.submit_review(
        user_id, media_a, 4, "Good"
    )
    review_service.submit_review(
        user_id, media_a, 5, "Excellent"
    )

    # Movie B average: (5 + 5) / 2 = 5.0
    review_service.submit_review(
        user_id, media_b, 5, "Excellent"
    )
    review_service.submit_review(
        user_id, media_b, 5, "Excellent"
    )

    results = review_service.top_rated(limit=10)

    assert len(results) == 2
    assert results[0]["title"] == "Movie B"
    assert results[0]["average_rating"] == 5.0
    assert results[1]["title"] == "Movie A"
    assert results[1]["average_rating"] == 4.5
