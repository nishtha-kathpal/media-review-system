from concurrent.futures import ThreadPoolExecutor

from app.user_service import UserService
from app.media_service import MediaService
from app.review_service import ReviewService


def test_ten_concurrent_review_submissions(tmp_path):
    db_path = tmp_path / "concurrent_reviews.db"

    users = UserService(db_path=db_path)
    media = MediaService(db_path=db_path, use_cache=False)

    user_id = users.create_user(
        "alice",
        "SecurePass123!",
    )

    media_id = media.add_media(
        "movie",
        "Inception",
    )

    reviews = ReviewService(
        db_path=db_path,
        use_cache=False,
    )

    def submit_review(number):
        return reviews.submit_review(
            user_id=user_id,
            media_id=media_id,
            rating=4.0 + (number % 2),
            comment=f"Concurrent review {number}",
        )

    with ThreadPoolExecutor(max_workers=5) as executor:
        review_ids = list(
            executor.map(submit_review, range(10))
        )

    # All ten insertions must succeed.
    assert len(review_ids) == 10
    assert len(set(review_ids)) == 10

    saved_reviews = reviews.get_reviews(media_id)

    assert len(saved_reviews) == 10
    assert {
        review["comment"] for review in saved_reviews
    } == {
        f"Concurrent review {number}" for number in range(10)
    }
