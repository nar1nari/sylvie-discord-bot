# Sylvie deployment and development guide

This guide covers local development, configuration, database migrations, the API,
and production deployment. For an overview of the bot and its features, see the
[main README](../README.md).

## Architecture

```text
Discord gateway
      |
   sylvie.bot  -------- shared core --------  sylvie.api
      |              config / i18n / db /            |
      |              services / errors               |
      |                                              |
      +------------------- SQLite -------------------+
                       data/sylvie.db
```

- `src/sylvie/bot/` — Discord adapter (cogs, UI, commands, internal HTTP control plane).
- `src/sylvie/api/` — FastAPI adapter (public API, GIF serving, internal routes).
- `src/sylvie/` — shared core: configuration, i18n, database, services, exceptions.
- The bot and API are separate processes. In production they run as separate
  containers from the same image and share the same SQLite file.
- Public API routes live under `/api/v1`; GIF files are served at `/gifs`.
  Routes under `/internal` require `X-Internal-Token` and must not be exposed
  publicly.

## Requirements

- Local development: Python 3.14, [`uv`](https://docs.astral.sh/uv/), Node 24
  and npm for the frontend, `ffmpeg` for music/voice features.
- Production: Docker Engine, Docker Compose v2.20+, git, and nginx on the host.
- `ffmpeg` is installed inside the Docker image; the frontend is built inside the
  image and served by FastAPI.

## Local development

```bash
uv sync
cp .env.example .env
# Fill in BOT_TOKEN and SECRET_KEY at minimum.
uv run alembic upgrade head
```

Generate a Fernet key for encrypted AI API keys:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Run the API and bot from the repository root (the default DB path is relative):

```bash
uv run sylvie-api
uv run sylvie
```

For frontend development, run Vite in a second terminal. It proxies `/api`,
`/gifs`, and `/health` to `127.0.0.1:8000` and provides hot reload:

```bash
cd web
npm install
npm run dev
```

To test the production frontend locally, build it first and open the API:

```bash
cd web
npm run build
cd ..
uv run sylvie-api
```

Useful commands:

```bash
uv run ruff check .
uv run ruff format .
uv run ty check --fix
uv run pytest
uv run pytest --cov --cov-report=term-missing
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
```

Run the test suite with `uv run pytest`. The coverage gate (80%) is enforced with
`uv run pytest --cov --cov-report=term-missing`; tests use a temporary SQLite
database and do not require a real `.env`.

## Configuration

Copy `.env.example` to `.env` and adjust values. `.env` is gitignored and is
never baked into the Docker image.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `BOT_TOKEN` | yes (bot) | — | Discord bot token. |
| `PREFIX` | no | `s.` | Prefix for legacy text commands. |
| `DEFAULT_LOCALE` | no | `en` | Fallback locale (`en`, `ru`). |
| `DEV_GUILD_IDS` | no | — | Comma-separated guild IDs for instant command sync. Leave empty in production for global sync. |
| `R34_USER_ID` | no | — | Rule34 user ID. |
| `R34_API_KEY` | no | — | Rule34 API key. |
| `SECRET_KEY` | yes | — | Fernet key used to encrypt per-guild AI API keys. |
| `DB_PATH` | no | `data/sylvie.db` | SQLite file path. Docker production uses `/data/sylvie.db`. |
| `DATABASE_URL` | no | — | Full SQLAlchemy URL. Overrides `DB_PATH` when set. |
| `API_BASE_URL` | no | `https://sylvie.nar1nari.online` | API base URL used by the bot to fetch GIFs. |
| `API_HOST` | no | `0.0.0.0` | API bind address. |
| `API_PORT` | no | `8000` | API port. |
| `PUBLIC_BASE_URL` | yes in production | — | Public HTTPS base URL used when building GIF URLs. |
| `CORS_ORIGINS` | no | — | Comma-separated allowed origins. |
| `GIFS_DIR` | no | `assets/gifs` | Directory containing `<action>/*.gif`. Docker production uses `/data/gifs`. |
| `WEB_DIR` | no | `web/dist` | Built frontend directory served by FastAPI when it exists. |
| `INTERNAL_HOST` | no | `127.0.0.1` | Bot internal API bind address. |
| `INTERNAL_PORT` | no | `8081` | Bot internal API port. |
| `INTERNAL_TOKEN` | yes in production | — | Shared secret for `/internal/*`. Also required by the bot container healthcheck. |
| `BOT_INTERNAL_URL` | no | — | Internal bot URL reserved for API-to-bot calls. |

## Database and migrations

The schema is managed by Alembic. `init_db()` refuses to start the bot or API
until an `alembic_version` table exists.

Fresh database:

```bash
uv run alembic upgrade head
```

The baseline revision is `0001_initial`. Later revisions add AI prompt
overrides (`0002_ai_prompt_overrides`), warnings, and scheduled unbans
(`0003_moderation`); `alembic upgrade head` applies them in order.

### Existing production database (one-time stamp)

If the VPS already has a populated SQLite database created before migrations,
do **not** run `alembic upgrade head` directly: the tables already exist. Stamp
the baseline once instead.

```bash
docker compose stop api bot

SYLVIE_IMAGE=ghcr.io/nar1nari/sylvie-discord-bot:<commit-sha> \
  docker compose --profile tools run --rm --no-deps migrate \
  python /app/deploy/docker/backup_db.py --force

SYLVIE_IMAGE=ghcr.io/nar1nari/sylvie-discord-bot:<commit-sha> \
  docker compose --profile tools run --rm --no-deps migrate \
  alembic stamp 0001_initial
```

The deploy migration script detects a database with tables but no
`alembic_version` and refuses to modify it, printing this stamp command. Future
deploys run `alembic upgrade head` automatically after creating a backup.

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Public health check. |
| `GET` | `/api/v1/roleplay` | List available roleplay actions. |
| `GET` | `/api/v1/roleplay/{action}` | List GIF URLs for an action. |
| `GET` | `/api/v1/roleplay/{action}/random` | Return one random GIF URL. |
| `GET` | `/api/v1/web/i18n` | Website translations for the negotiated or `?locale=` language. |
| `GET` | `/gifs/{action}/{name}` | Serve a GIF file. |
| `GET` | `/internal/health` | Internal health check; requires `X-Internal-Token`. |

## Docker deployment

Production runs on a single VPS:

- nginx stays on the host and proxies `https://sylvie.nar1nari.online` to
  `127.0.0.1:8000`.
- Docker runs two long-lived containers (`api`, `bot`) plus a one-off `migrate`
  container.
- Both application containers use the same image, tagged with the Git commit SHA.
- The API and bot share `/opt/sylvie/data`, which contains the SQLite database,
  GIFs, and backups.
- Images are built in GitHub Actions and pushed to GHCR. The VPS never builds.

### VPS layout

```text
/opt/sylvie/
├── compose.yml          # from git
├── deploy/              # from git
├── .env                 # not in git
├── .current_image       # written after successful deploys
└── data/                # not in git; persistent
    ├── sylvie.db
    ├── gifs/<action>/*.gif
    └── backups/
```

Prepare the host once:

```bash
sudo mkdir -p /opt/sylvie
sudo chown "$USER":"$USER" /opt/sylvie
git clone https://github.com/nar1nari/sylvie-discord-bot.git /opt/sylvie
cd /opt/sylvie

mkdir -p data/gifs data/backups
cp /path/to/existing/sylvie.db data/sylvie.db
cp -a /path/to/existing/gifs/. data/gifs/

cp .env.example .env
# Set BOT_TOKEN, SECRET_KEY, INTERNAL_TOKEN, DB_PATH=/data/sylvie.db,
# GIFS_DIR=/data/gifs, API_BASE_URL and PUBLIC_BASE_URL to the HTTPS domain.

sudo chown -R 1000:1000 data
```

The containers run as UID/GID `1000`. Make sure `data/` is writable by that UID.

### GHCR access

The workflow pushes to `ghcr.io/nar1nari/sylvie-discord-bot:<sha>`. Either:

- set the GHCR package visibility to **public** (matches the public repo), or
- log in once on the VPS with a PAT that has `read:packages`:

  ```bash
  echo "<PAT>" | docker login ghcr.io -u <github-user> --password-stdin
  ```

### First deployment

1. Push `main`. GitHub Actions runs checks, builds and pushes the SHA image,
   then attempts to deploy.
2. If the database already exists without Alembic history, the deploy fails
   safely before restarting applications and prints the one-time stamp command.
   Run the command from [Existing production database](#existing-production-database-one-time-stamp).
3. Re-run the workflow from the Actions tab (`Run workflow`) or push another
   commit. The migration is now a no-op and the containers start.

### Normal deployments

Every push to `main` runs:

1. Lint, format check, typecheck, and tests (`pytest --cov`, 80% gate).
2. Docker image build and push to GHCR tagged with `github.sha`.
3. SSH deploy to the VPS:
   - pull the new image;
   - stop application containers;
   - back up SQLite and run `alembic upgrade head` once in the `migrate` service;
   - start `api` and `bot` with health checks;
   - roll back to the previous image if migration or health checks fail.

The last successful image is stored in `.current_image`. Previous images are
not pruned automatically.

Manual rollback:

```bash
cd /opt/sylvie
cat .current_image
docker images ghcr.io/nar1nari/sylvie-discord-bot

SYLVIE_IMAGE=ghcr.io/nar1nari/sylvie-discord-bot:<previous-sha> \
  docker compose up -d --remove-orphans --wait
```

### Logs and backups

```bash
docker compose logs -f api bot
docker compose ps
```

Docker log rotation is configured per container: 10 MB per file, 3 files.
Database backups are written to `data/backups/` before every migration; the
latest 10 are kept. To restore, stop containers, replace `data/sylvie.db` with a
backup, and start again.

### nginx

Keep the existing host nginx installation. A reference server block is in
`deploy/nginx/sylvie.conf.example`. It proxies to `127.0.0.1:8000` and returns
404 for public `/internal/` requests. TLS is managed by the existing setup
(for example certbot).

The API containers bind only to loopback:

```text
127.0.0.1:8000 -> api container
```

The bot internal port `8081` is not published; it is used only inside the bot
container for health checks.

### GitHub Actions secrets

Configure these repository secrets:

| Secret | Description |
| --- | --- |
| `VPS_HOST` | VPS hostname or IP. |
| `VPS_USER` | SSH user that owns `/opt/sylvie` and can run Docker. |
| `VPS_SSH_KEY` | Private SSH key in OpenSSH format for that user. |
| `VPS_KNOWN_HOSTS` | Trusted SSH host key(s) for the VPS in `known_hosts` format. |
| `VPS_PORT` | Optional SSH port; defaults to `22`. |

Generate `VPS_KNOWN_HOSTS` from a trusted machine, verify the fingerprint
out-of-band against the VPS host keys (for example,
`ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` on the server), then save the
output as the secret:

```bash
ssh-keyscan -p <port> <host>
```

Use the same host and port values as `VPS_HOST` and `VPS_PORT`. Non-default
ports produce `[host]:port` entries.

The deploy job also requires the VPS checkout to have a `origin` remote pointing
at the GitHub repository and to be able to fetch `main`. Ensure the repository's
Actions workflow permissions allow package writes, or the image push to GHCR
will fail.

## Project structure

```text
.
├── alembic/                  # Migrations
├── deploy/                   # Docker deploy helpers + nginx reference
├── web/                      # React + Vite frontend (builds to web/dist)
├── src/sylvie/
│   ├── ai/                   # Agent, memory, tools, providers
│   ├── api/                  # FastAPI app, routes, schemas
│   ├── bot/                  # Discord bot, cogs, UI, internal server
│   ├── db/                   # Models, crypto, engine setup
│   ├── i18n/                 # Catalog and translator
│   ├── services/             # GIF, booru, music clients
│   └── locales.yaml          # User-facing strings
├── compose.yml               # Production Compose stack
├── Dockerfile                # Multi-stage production image
├── tests/                    # pytest suite
└── pyproject.toml
```

## License

Licensed under the [GNU Affero General Public License v3.0 or later](../LICENSE).

The free emojis used in the original bot are from [Icons8](https://icons8.com/).
