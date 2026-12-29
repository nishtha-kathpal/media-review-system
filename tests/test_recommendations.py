from app.database import get_connection, initialize_database
from app.media_service import MediaService
from app.review_service import ReviewService


def setup_test_data(tmp_path):
    db_path = tmp_path / "recommendations.db"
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
            ("recommend_user", "dummy_hash"),
        )

        user_id = connection.execute(
            "SELECT user_id FROM users WHERE username = ?",
            ("recommend_user",),
        ).fetchone()[0]

    # Create media items.
    media_ids = [
        media_service.add_media("movie", "Movie A", 2024),
        media_service.add_media("movie", "Movie B", 2023),
        media_service.add_media("song", "Song C", 2022),
    ]

    # Another user supplies ratings for all three items.
    with get_connection(db_path) as connection:
        connection.execute(
            """
            INSERT INTO users (username, password_hash)
            VALUES (?, ?)
            """,
            ("other_user", "dummy_hash"),
        )

        other_user_id = connection.execute(
            "SELECT user_id FROM users WHERE username = ?",
            ("other_user",),
        ).fetchone()[0]

    for media_id, rating in zip(media_ids, [3, 5, 4]):
        review_service.submit_review(
            other_user_id,
            media_id,
            rating,
            "Test review",
        )

    return review_service, user_id, media_ids


def test_recommendations_exclude_reviewed_media(tmp_path):
    review_service, user_id, media_ids = setup_test_data(tmp_path)

    reviewed_media_id = media_ids[0]

    review_service.submit_review(
        user_id,
        reviewed_media_id,
        4,
        "Already watched",
    )

    recommendations = review_service.recommend(user_id)

    recommended_ids = {
        item["media_id"] for item in recommendations
    }

    assert reviewed_media_id not in recommended_ids


def test_recommendations_are_sorted_by_average_rating(tmp_path):
    review_service, user_id, _ = setup_test_data(tmp_path)

    recommendations = review_service.recommend(user_id)

    ratings = [
        item["average_rating"] for item in recommendations
    ]

    assert ratings == sorted(ratings, reverse=True)


def test_recommendations_for_user_with_no_reviews(tmp_path):
    review_service, user_id, _ = setup_test_data(tmp_path)

    recommendations = review_service.recommend(user_id)

    assert len(recommendations) > 0
