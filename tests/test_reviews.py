from concurrent.futures import ThreadPoolExecutor

import pytest

from app.user_service import UserService
from app.media_service import MediaService
from app.review_service import ReviewService


@pytest.fixture
def review_setup(tmp_path):
    db_path = tmp_path / "test_reviews.db"

    users = UserService(db_path=db_path)
    media = MediaService(db_path=db_path, use_cache=False)
    reviews = ReviewService(db_path=db_path, use_cache=False)

    user_id = users.create_user("alice", "SecurePass123!")
    media_id = media.add_media(
        "movie",
        "Inception",
        year=2010,
    )

    return reviews, user_id, media_id


def test_submit_review(review_setup):
    service, user_id, media_id = review_setup

    review_id = service.submit_review(
        user_id, media_id, 4.5, "Great movie!"
    )

    assert review_id > 0

    reviews = service.get_reviews(media_id)

    assert len(reviews) == 1
    assert reviews[0]["rating"] == 4.5
    assert reviews[0]["comment"] == "Great movie!"
    assert reviews[0]["username"] == "alice"


@pytest.mark.parametrize("rating", [-1, 5.1, 6, -0.1])
def test_rating_out_of_range_is_rejected(review_setup, rating):
    service, user_id, media_id = review_setup

    with pytest.raises(ValueError, match="between 0 and 5"):
        service.submit_review(
            user_id, media_id, rating, "Review comment"
        )

    assert service.get_reviews(media_id) == []


@pytest.mark.parametrize("rating", [0, 0.5, 4.5, 5])
def test_valid_rating_boundaries(review_setup, rating):
    service, user_id, media_id = review_setup

    service.submit_review(
        user_id, media_id, rating, "Valid rating"
    )

    assert service.get_reviews(media_id)[0]["rating"] == rating


def test_invalid_user_is_rejected(review_setup):
    service, _, media_id = review_setup

    with pytest.raises(ValueError, match="does not exist"):
        service.submit_review(
            99999, media_id, 4.5, "Great movie!"
        )

    assert service.get_reviews(media_id) == []


def test_invalid_media_is_rejected(review_setup):
    service, user_id, _ = review_setup

    with pytest.raises(ValueError, match="does not exist"):
        service.submit_review(
            user_id, 99999, 4.5, "Great movie!"
        )


def test_empty_comment_is_rejected(review_setup):
    service, user_id, media_id = review_setup

    with pytest.raises(ValueError, match="Comment cannot be empty"):
        service.submit_review(
            user_id, media_id, 4.5, "   "
        )


def test_top_rated_uses_average_rating(review_setup):
    service, user_id, media_id = review_setup

    service.submit_review(
        user_id, media_id, 4.0, "Good"
    )
    service.submit_review(
        user_id, media_id, 5.0, "Excellent"
    )

    top = service.top_rated()

    assert len(top) == 1
    assert top[0]["media_id"] == media_id
    assert top[0]["average_rating"] == 4.5
    assert top[0]["review_count"] == 2


def test_concurrent_review_submissions(review_setup):
    service, user_id, media_id = review_setup

    def submit(number):
        return service.submit_review(
            user_id,
            media_id,
            4.0,
            f"Review {number}",
        )

    with ThreadPoolExecutor(max_workers=4) as executor:
        review_ids = list(executor.map(submit, range(8)))

    assert len(set(review_ids)) == 8
    assert len(service.get_reviews(media_id)) == 8
