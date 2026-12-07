from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import TYPE_CHECKING

import uvicorn

from sylvie.bot.internal.app import create_internal_app

if TYPE_CHECKING:
    from sylvie.bot import Sylvie

log = logging.getLogger(__name__)


class _InternalServer(uvicorn.Server):
    def install_signal_handlers(self) -> None:
        return

    @contextlib.contextmanager
    def capture_signals(self):
        yield


def _log_task_result(task: asyncio.Task[None]) -> None:
    try:
        task.result()
    except asyncio.CancelledError:
        pass
    except Exception:
        log.exception("Bot internal API stopped unexpectedly")


async def start_internal_server(
    bot: Sylvie,
) -> tuple[uvicorn.Server, asyncio.Task[None]] | None:
    if not bot.config.internal_token:
        log.warning("INTERNAL_TOKEN is not set; bot internal API is disabled")
        return None

    app = create_internal_app(bot)
    config = uvicorn.Config(
        app,
        host=bot.config.internal_host,
        port=bot.config.internal_port,
        log_level="warning",
        access_log=False,
    )
    server = _InternalServer(config)
    task = asyncio.create_task(server.serve(), name="sylvie-internal-api")
    task.add_done_callback(_log_task_result)

    return server, task


async def stop_internal_server(
    server: uvicorn.Server,
    task: asyncio.Task[None],
) -> None:
    server.should_exit = True

    try:
        await task
    except asyncio.CancelledError:
        pass
    except Exception:
        log.exception("Bot internal API stopped with an error")
