from __future__ import annotations

import uvicorn

from sylvie.api.config import ApiConfig


def main() -> None:
    config = ApiConfig.from_env()
    uvicorn.run(
        "sylvie.api.app:create_app",
        factory=True,
        host=config.host,
        port=config.port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
