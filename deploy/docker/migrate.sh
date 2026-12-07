#!/usr/bin/env bash
set -euo pipefail

python /app/deploy/docker/backup_db.py
alembic upgrade head
