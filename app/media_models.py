from dataclasses import dataclass


@dataclass
class Media:
    title: str
    genre: str | None = None
    year: int | None = None
    media_id: int | None = None

    @property
    def media_type(self):
        raise NotImplementedError


@dataclass
class Movie(Media):
    duration_minutes: int | None = None

    @property
    def media_type(self):
        return "Movie"


@dataclass
class WebShow(Media):
    seasons: int | None = None

    @property
    def media_type(self):
        return "WebShow"


@dataclass
class Song(Media):
    artist: str | None = None
    duration_minutes: int | None = None

    @property
    def media_type(self):
        return "Song"
