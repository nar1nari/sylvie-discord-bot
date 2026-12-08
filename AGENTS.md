# AGENTS.md

## Commands
- Sync deps: `uv sync`
- Install frontend deps: `cd web && npm install` (CI uses `npm ci`)
- Run the bot from repo root: `uv run -m sylvie` (or `uv run sylvie`)
- Run the API from repo root: `uv run -m sylvie.api` (or `uv run sylvie-api`)
- Frontend dev server (hot reload, proxies API to `127.0.0.1:8000`): `cd web && npm run dev`
- Build the frontend: `cd web && npm run build` (outputs `web/dist`, served by FastAPI)
- Lint frontend: `cd web && npm run lint`
- Lint: `uv run ruff check .`
- Format: `uv run ruff format .`
- Typecheck: `uv run ty check --fix`
- Test: `uv run pytest` (coverage gate: `uv run pytest --cov --cov-report=term-missing`)
- Apply migrations: `uv run alembic upgrade head`
- Create a migration: `uv run alembic revision --autogenerate -m "message"` (`alembic/env.py` strips async drivers and disables type comparison because `EncryptedString` wraps `Text`; review type changes manually)
- No manual smoke test required for automated changes: run `uv run pytest`; verify bot/API behavior manually only for integration changes.
- CI (`.github/workflows/ci.yml`) runs frontend lint/build plus `ruff check`, `ruff format --check`, `uv run ty check`, `uv run pytest --cov`, then builds a `linux/amd64` image and deploys to the VPS on `main`.

## Environment
- Requires Python 3.14 (`.python-version`). Do not downgrade: `src/sylvie/i18n/translator.py` uses 3.14's unparenthesized multi-exception syntax (`except KeyError, ValueError, IndexError:`, PEP 758). It is valid; do not "fix" it.
- Copy `.env.example` to `.env` (gitignored). `BOT_TOKEN` is required for the bot. `SECRET_KEY` must be a valid Fernet key, e.g. `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`; invalid/missing keys break encrypted AI API keys.
- Run from the repo root: the default DB path is relative (`data/sylvie.db`) and `data/` is gitignored.
- Roleplay GIFs live in `GIFS_DIR` (default `assets/gifs/<action>/*.gif`, gitignored). The API serves them and the bot fetches the manifest from `API_BASE_URL`.
- The React frontend lives in `web/`. `WEB_DIR` (default `web/dist`) is served by FastAPI if it exists; in development use Vite (`npm run dev`) instead of building.
- `INTERNAL_TOKEN` enables the bot's internal HTTP control plane on `INTERNAL_HOST:INTERNAL_PORT`; keep it secret and shared with the API (`/internal/*`).
- Music/voice/`ytdlp` features require the external `ffmpeg` binary (not a Python dependency).

## Architecture
- Shared core: `sylvie.config`, `sylvie.exceptions`, `sylvie.i18n`, `sylvie.db`, `sylvie.services` — do not import `discord` or `fastapi` here.
- Bot entrypoint: `src/sylvie/__main__.py` -> `BotConfig.from_env()` -> `init_db()` -> `Sylvie` bot.
- API entrypoint: `src/sylvie/api/__main__.py` -> `ApiConfig.from_env()` -> `create_app()` (FastAPI) on `API_HOST:API_PORT`.
- `Sylvie.setup_hook` (`src/sylvie/bot/__init__.py`) initializes i18n catalog/translator, HTTP client, emojis, error handler, starts the internal HTTP server, then syncs commands (dev-guild sync when `DEV_GUILD_IDS` is set).
- Cogs auto-load from `src/sylvie/bot/cogs/*.py` in sorted order; files prefixed with `_` are skipped; every cog file must expose `async def setup(bot)`.
- DB is async SQLAlchemy. Defaults to SQLite (`sqlite+aiosqlite`) with WAL/busy_timeout; set `DATABASE_URL` to switch (Postgres is a future migration target). 
- Per-guild AI settings live on `GuildSettings`; `ai_api_key` uses the Fernet-backed `EncryptedString` column.
- Public API routes live under `/api/v1`; GIF files are mounted at `/gifs`; bot↔API control routes are under `/internal` and require `X-Internal-Token`.
- Website translations are served by `GET /api/v1/web/i18n` from the `web:` section of `src/sylvie/locales.yaml`; the frontend does not duplicate strings.

## Deployment
- Production runs on one VPS in `/opt/sylvie`: `compose.yml`, `.env`, and `data/` (SQLite, GIFs, backups).
- `Dockerfile` is multi-stage, builds the frontend with Node, installs `ffmpeg`, runs as UID/GID 1000, and builds Python with `uv sync --frozen --no-dev`.
- `api` and `bot` are separate containers from the same image; `migrate` is a one-off Compose service under the `tools` profile.
- DB path in containers is `/data/sylvie.db`, GIFs at `/data/gifs`; `./data` is bind-mounted.
- Deploy script (`deploy/deploy.sh`) stops apps, runs the migration service, starts services with health checks, and rolls back to `.current_image` on failure.
- Never auto-stamp an unversioned populated DB. `deploy/docker/backup_db.py` detects it and prints the one-time `alembic stamp 0001_initial` command.
- API is published only on `127.0.0.1:8000`; host nginx proxies the public domain and blocks `/internal/`.
- Images are built in GitHub Actions and pushed to GHCR tagged with the commit SHA; the VPS never builds images.

## i18n
- User-facing text lives in `src/sylvie/locales.yaml`, keyed by locale (`en`, `ru`). Add new strings there instead of hardcoding them.
- Commands use `loc_command` / `loc_group` / `loc_sub` from `sylvie.bot.i18n.loc_command` (slash commands). Keys are derived from names: `commands.<cmd>...`, params at `commands.<cmd>.params.<param>.{name,description}`.
- Do not confuse the two packages: `sylvie/i18n/` is catalog/translator core; `sylvie/bot/i18n/` is Discord glue (`get_locale`, loc decorators).
- Use `get_locale(ctx_or_interaction)` and pass the result to `bot.t(...)`.

## Errors
- Raise `AppError("<key>", **kwargs)` (`src/sylvie/exceptions.py`). Both the Discord handler and the FastAPI handler translate `errors.<key>` via `sylvie.i18n.errors.format_app_error`.
- Map new library exceptions in `src/sylvie/bot/errors/rules.py` rather than replying inline.
- API error responses use `{"error": {"key", "message", "details"}}`; locale comes from `Accept-Language` via `sylvie.i18n.locale.negotiate_locale`.
- AI failures use keys like `ai_no_vision`, `ai_bad_key`, `llm_unavailable` via `sylvie.ai.client.AIError`.

## AI
- `sylvie.ai.agent.Agent` manages per-session history, tool loops, and memory; `sylvie.ai.client` wraps litellm.
- Register providers/models in `src/sylvie/ai/providers.py`; litellm model IDs are `<prefix>/<model>`.
