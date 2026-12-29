from app.media_models import Movie, WebShow, Song


class MediaFactory:

    @staticmethod
    def create(
        media_type,
        title,
        genre=None,
        year=None,
        seasons=None,
        duration_minutes=None,
        artist=None,
    ):
        media_type = media_type.strip().lower()
        title = title.strip()

        if not title:
            raise ValueError("Media title cannot be empty")

        if media_type == "movie":
            return Movie(
                title=title,
                genre=genre,
                year=year,
                duration_minutes=duration_minutes,
            )

        if media_type in ("webshow", "web_show", "web show"):
            return WebShow(
                title=title,
                genre=genre,
                year=year,
                seasons=seasons,
            )

        if media_type == "song":
            return Song(
                title=title,
                genre=genre,
                year=year,
                artist=artist,
                duration_minutes=duration_minutes,
            )

        raise ValueError(
            "Invalid media type. Use Movie, WebShow, or Song."
        )
