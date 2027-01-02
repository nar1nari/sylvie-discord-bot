from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from sylvie.bot.cogs.music import GuildMusicState
from sylvie.services.music import Track


class Requester:
    display_name = "user"


def _track(url: str) -> Track:
    return Track(url=url, title=url, requester=Requester())  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]


def _state(fake_bot) -> GuildMusicState:
    return GuildMusicState(fake_bot, SimpleNamespace(id=1))  # ty: ignore[invalid-argument-type]


async def test_enqueue_and_next(fake_bot) -> None:
    state = _state(fake_bot)

    state.enqueue([_track("a"), _track("b")])

    assert [track.url for track in state.queue] == ["a", "b"]
    assert (await state._next_track()).url == "a"
    assert (await state._next_track()).url == "b"


async def test_shuffle_reorders_queue(fake_bot) -> None:
    state = _state(fake_bot)
    state.enqueue([_track(str(i)) for i in range(20)])

    count = state.shuffle()

    assert count == 20
    assert sorted(track.url for track in state.queue) == sorted(
        str(i) for i in range(20)
    )


async def test_next_track_waits_for_enqueue(fake_bot) -> None:
    state = _state(fake_bot)

    task = asyncio.create_task(state._next_track())
    await asyncio.sleep(0)
    assert not task.done()

    state.enqueue([_track("a")])

    assert (await task).url == "a"


async def test_notify_no_channel(fake_bot) -> None:
    state = _state(fake_bot)

    await state._notify("errors.track_failed", title="x")


async def test_notify_sends(fake_bot) -> None:
    state = _state(fake_bot)
    state.text_channel = SimpleNamespace(send=AsyncMock())  # ty: ignore[invalid-assignment]
    state.locale = "en"

    await state._notify("commands.ping.pinging_title")

    state.text_channel.send.assert_awaited_once()  # ty: ignore[missing-attribute, missing-union-attribute]


async def test_notify_suppresses_http_error(fake_bot) -> None:
    import discord

    state = _state(fake_bot)
    state.text_channel = SimpleNamespace(  # ty: ignore[invalid-assignment]
        send=AsyncMock(side_effect=discord.HTTPException.__new__(discord.HTTPException))
    )

    await state._notify("commands.ping.pinging_title")


async def test_disconnect(fake_bot) -> None:
    state = _state(fake_bot)
    voice = SimpleNamespace(is_connected=lambda: True, disconnect=AsyncMock())
    state.voice_client = voice  # ty: ignore[invalid-assignment]

    await state._disconnect()

    assert state.voice_client is None
    voice.disconnect.assert_awaited_once()


async def test_close_cancels_player(fake_bot) -> None:
    state = _state(fake_bot)

    async def forever() -> None:
        await asyncio.Event().wait()

    state.player_task = asyncio.create_task(forever())
    state.enqueue([_track("a")])
    state.current = _track("a")

    await state.close()

    assert state.player_task is None
    assert list(state.queue) == []
    assert state.current is None


async def test_finish_sets_result(fake_bot) -> None:
    loop = asyncio.get_running_loop()
    fake_bot.loop = loop
    state = _state(fake_bot)
    future = loop.create_future()

    state._finish(future, None)
    await asyncio.sleep(0)

    assert future.done()
