import asyncio
import logging

from sylvie.bot import Sylvie
from sylvie.bot.config import BotConfig
from sylvie.db import init_db

log_fmt = logging.Formatter(
    "[%(asctime)s] [%(levelname)-8s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
handler = logging.StreamHandler()
handler.setFormatter(log_fmt)

root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
root_logger.addHandler(handler)

logging.getLogger("discord").setLevel(logging.WARNING)
logging.getLogger("discord.http").setLevel(logging.WARNING)

log = logging.getLogger(__name__)


async def run() -> None:
    config = BotConfig.from_env()
    await init_db(config)

    async with Sylvie(config) as bot:
        await bot.start(config.token)


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        log.info("Interrupted — shutting down.")


if __name__ == "__main__":
    main()
