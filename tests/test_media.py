from concurrent.futures import ThreadPoolExecutor

import pytest

from app.media_service import MediaService


@pytest.fixture
def media_service(tmp_path):
    db_path = tmp_path / "test_media.db"
    return MediaService(db_path=db_path, use_cache=False)


def test_add_movie(media_service):
    media_id = media_service.add_media(
        "movie",
        "Inception",
        genre="Sci-Fi",
        year=2010,
        duration_minutes=148,
    )

    items = media_service.list_media()

    assert len(items) == 1
    assert items[0]["media_id"] == media_id
    assert items[0]["media_type"] == "Movie"
    assert items[0]["title"] == "Inception"
    assert items[0]["year"] == 2010


def test_add_web_show(media_service):
    media_service.add_media(
        "webshow",
        "Dark",
        genre="Sci-Fi",
        year=2017,
        seasons=3,
    )

    items = media_service.list_media()

    assert items[0]["media_type"] == "WebShow"
    assert items[0]["seasons"] == 3


def test_add_song(media_service):
    media_service.add_media(
        "song",
        "Skyfall",
        genre="Pop",
        year=2012,
        artist="Adele",
        duration_minutes=5,
    )

    items = media_service.list_media()

    assert items[0]["media_type"] == "Song"
    assert items[0]["artist"] == "Adele"


def test_search_exact_title(media_service):
    media_service.add_media("movie", "The Matrix", year=1999)
    media_service.add_media("movie", "The Matrix Reloaded", year=2003)

    results = media_service.search_media("The Matrix")

    assert len(results) == 1
    assert results[0]["title"] == "The Matrix"


def test_search_is_case_insensitive(media_service):
    media_service.add_media("movie", "Inception")

    results = media_service.search_media("inception")

    assert len(results) == 1


def test_invalid_media_type(media_service):
    with pytest.raises(ValueError, match="Invalid media type"):
        media_service.add_media("book", "Some Book")


def test_empty_title_is_rejected(media_service):
    with pytest.raises(ValueError, match="cannot be empty"):
        media_service.add_media("movie", "   ")


def test_invalid_year_is_rejected(media_service):
    with pytest.raises(ValueError, match="Year must be"):
        media_service.add_media("movie", "Invalid Year", year=1800)


def test_concurrent_additions(media_service):
    def add_movie(number):
        return media_service.add_media(
            "movie",
            f"Movie {number}",
        )

    with ThreadPoolExecutor(max_workers=5) as executor:
        ids = list(executor.map(add_movie, range(10)))

    assert len(set(ids)) == 10
    assert len(media_service.list_media()) == 10
