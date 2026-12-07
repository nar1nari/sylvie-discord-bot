from __future__ import annotations

from typing import Any

import pytest

from sylvie.services import music
from sylvie.services.music import Track


class Requester:
    display_name = "user"


def test_first_entry() -> None:
    assert music._first_entry(None) is None
    assert music._first_entry({}) is None
    assert music._first_entry({"id": 1}) == {"id": 1}
    assert music._first_entry({"entries": [None, {"id": 2}]}) == {"id": 2}
    assert music._first_entry({"entries": []}) is None


def test_entry_url() -> None:
    assert music._entry_url({"webpage_url": "w"}) == "w"
    assert music._entry_url({"url": "u"}) == "u"
    assert music._entry_url({"id": "i"}) == "i"
    assert music._entry_url({}) is None


def test_thumbnail() -> None:
    assert music._thumbnail({"thumbnail": "t"}) == "t"
    assert music._thumbnail({"thumbnails": [{"url": "a"}, {"url": "b"}]}) == "b"
    assert music._thumbnail({}) is None


def test_make_track() -> None:
    entry = {
        "duration": 12,
        "uploader": "uploader",
        "thumbnail": "thumb",
    }
    requester = Requester()

    track = music._make_track(entry, requester, url="u", title=None)  # ty: ignore[invalid-argument-type]

    assert track == Track(
        url="u",
        title="u",
        requester=requester,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
        duration=12,
        author="uploader",
        thumbnail="thumb",
    )


def test_make_track_channel_and_artist_fallbacks() -> None:
    assert music._make_track({}, Requester(), url="u", title="t").author is None  # ty: ignore[invalid-argument-type]
    assert (
        music._make_track({"channel": "c"}, Requester(), url="u", title="t").author  # ty: ignore[invalid-argument-type]
        == "c"
    )
    assert (
        music._make_track({"artist": "a"}, Requester(), url="u", title="t").author  # ty: ignore[invalid-argument-type]
        == "a"
    )


async def test_prepare_query_search() -> None:
    assert await music._prepare_query("  cats  ") == "ytsearch:cats"


async def test_prepare_query_url(monkeypatch: pytest.MonkeyPatch) -> None:
    async def validate(url: str) -> str:
        return f"validated:{url}"

    monkeypatch.setattr(music, "validate_url", validate)

    assert await music._prepare_query("https://example.com") == (
        "validated:https://example.com"
    )


async def test_resolve_title_swallows_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    async def validate(url: str) -> str:
        raise ValueError("bad")

    monkeypatch.setattr(music, "validate_url", validate)

    assert await music._resolve_title("u", semaphore()) is None


async def test_resolve_title_success(monkeypatch: pytest.MonkeyPatch) -> None:
    async def validate(url: str) -> str:
        return url

    monkeypatch.setattr(music, "validate_url", validate)
    monkeypatch.setattr(music, "_extract_title", lambda url: "title")

    assert await music._resolve_title("u", semaphore()) == "title"


def semaphore():
    import asyncio

    return asyncio.Semaphore(1)


async def test_build_track_without_url() -> None:
    assert await music._build_track({}, Requester(), semaphore()) is None  # ty: ignore[invalid-argument-type]


async def test_build_track_uses_title(monkeypatch: pytest.MonkeyPatch) -> None:
    track = await music._build_track(
        {"webpage_url": "u", "title": "t"},
        Requester(),  # ty: ignore[invalid-argument-type]
        semaphore(),
    )

    assert track is not None
    assert track.title == "t"


async def test_build_track_resolves_title(monkeypatch: pytest.MonkeyPatch) -> None:
    async def resolve(url: str, sem: Any) -> str:
        return "resolved"

    monkeypatch.setattr(music, "_resolve_title", resolve)

    track = await music._build_track({"webpage_url": "u"}, Requester(), semaphore())  # ty: ignore[invalid-argument-type]

    assert track is not None
    assert track.title == "resolved"


async def test_search_tracks_flat(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        music,
        "_extract",
        lambda url, *, flat: {
            "entries": [
                {"webpage_url": "u1", "title": "t1"},
                None,
                {"webpage_url": "u2", "title": "t2"},
            ]
        },
    )

    tracks = await music.search_tracks("cats", Requester())  # ty: ignore[invalid-argument-type]

    assert [track.title for track in tracks] == ["t1", "t2"]


async def test_search_tracks_no_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(music, "_extract", lambda url, *, flat: None)

    assert await music.search_tracks("cats", Requester()) == []  # ty: ignore[invalid-argument-type]


async def test_search_tracks_single_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        music,
        "_extract",
        lambda url, *, flat: {"webpage_url": "u", "title": "t"},
    )

    tracks = await music.search_tracks("https://example.com", Requester())  # ty: ignore[invalid-argument-type]

    assert len(tracks) == 1
    assert tracks[0].url == "u"


async def test_create_source(monkeypatch: pytest.MonkeyPatch) -> None:
    async def validate(url: str) -> str:
        return url

    monkeypatch.setattr(music, "validate_url", validate)
    monkeypatch.setattr(music, "_extract", lambda url, *, flat: {"url": "stream"})

    class FakeAudio:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs

    class FakeVolume:
        def __init__(self, source: Any, volume: float) -> None:
            self.source = source
            self.volume = volume

    monkeypatch.setattr(music.discord, "FFmpegPCMAudio", FakeAudio)
    monkeypatch.setattr(music.discord, "PCMVolumeTransformer", FakeVolume)

    track = Track(url="https://example.com/v", title="t", requester=Requester())  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    source = await music.create_source(track)

    assert source.volume == 0.5  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]
    assert source.source.kwargs["source"] == "stream"  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]


async def test_create_source_without_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    async def validate(url: str) -> str:
        return url

    monkeypatch.setattr(music, "validate_url", validate)
    monkeypatch.setattr(music, "_extract", lambda url, *, flat: None)

    track = Track(url="u", title="t", requester=Requester())  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    with pytest.raises(RuntimeError, match="no playable data"):
        await music.create_source(track)
