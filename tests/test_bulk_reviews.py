import pytest

from app.user_service import UserService
from app.media_service import MediaService
from app.review_service import ReviewService
from app.bulk_review_service import BulkReviewService


@pytest.fixture
def bulk_setup(tmp_path):
    db_path = tmp_path / "test_bulk_reviews.db"

    users = UserService(db_path=db_path)
    media = MediaService(db_path=db_path, use_cache=False)
    reviews = ReviewService(db_path=db_path, use_cache=False)

    user_id = users.create_user("alice", "SecurePass123!")

    media_id_1 = media.add_media("movie", "Inception")
    media_id_2 = media.add_media("movie", "Interstellar")

    bulk = BulkReviewService(review_service=reviews)

    return bulk, reviews, user_id, media_id_1, media_id_2


def test_import_valid_csv(
    tmp_path,
    bulk_setup,
):
    bulk, reviews, user_id, media_id_1, media_id_2 = bulk_setup

    csv_file = tmp_path / "reviews.csv"
    csv_file.write_text(
        "media_id,rating,comment\n"
        f'{media_id_1},4.5,"Great movie!"\n'
        f'{media_id_2},5,"Amazing story"\n',
        encoding="utf-8",
    )

    result = bulk.import_csv(csv_file, user_id)

    assert result == {"imported": 2, "skipped": 0}
    assert len(reviews.get_reviews(media_id_1)) == 1
    assert len(reviews.get_reviews(media_id_2)) == 1


def test_invalid_rows_are_skipped(
    tmp_path,
    capsys,
    bulk_setup,
):
    bulk, reviews, user_id, media_id_1, _ = bulk_setup

    csv_file = tmp_path / "reviews.csv"
    csv_file.write_text(
        "media_id,rating,comment\n"
        f'{media_id_1},4.5,"Valid review"\n'
        f'{media_id_1},abc,"Invalid rating"\n'
        "99999,4,Unknown media\n"
        f'{media_id_1},6,"Invalid range"\n',
        encoding="utf-8",
    )

    result = bulk.import_csv(csv_file, user_id)

    assert result == {"imported": 1, "skipped": 3}
    assert len(reviews.get_reviews(media_id_1)) == 1

    output = capsys.readouterr().out
    assert "Warning" in output
    assert "Bulk import completed." in output


def test_quoted_comma_in_comment(
    tmp_path,
    bulk_setup,
):
    bulk, reviews, user_id, media_id_1, _ = bulk_setup

    csv_file = tmp_path / "reviews.csv"
    csv_file.write_text(
        f'{media_id_1},4.5,"Great story, amazing acting!"\n',
        encoding="utf-8",
    )

    result = bulk.import_csv(csv_file, user_id)

    assert result["imported"] == 1
    assert reviews.get_reviews(media_id_1)[0]["comment"] == (
        "Great story, amazing acting!"
    )


def test_missing_csv_file(bulk_setup, tmp_path):
    bulk, _, user_id, _, _ = bulk_setup

    with pytest.raises(FileNotFoundError):
        bulk.import_csv(
            tmp_path / "missing.csv",
            user_id,
        )


def test_invalid_user_skips_rows(
    tmp_path,
    bulk_setup,
):
    bulk, reviews, _, media_id_1, _ = bulk_setup

    csv_file = tmp_path / "reviews.csv"
    csv_file.write_text(
        f'{media_id_1},4.5,"Review for missing user"\n',
        encoding="utf-8",
    )

    result = bulk.import_csv(csv_file, user_id=99999)

    assert result == {"imported": 0, "skipped": 1}
    assert reviews.get_reviews(media_id_1) == []
