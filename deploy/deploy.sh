#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

: "${SYLVIE_IMAGE:?SYLVIE_IMAGE must be set}"

log() {
    printf '[deploy] %s\n' "$*"
}

compose() {
    docker compose "$@"
}

PREV_IMAGE="$(cat .current_image 2>/dev/null || true)"
if [ -z "$PREV_IMAGE" ]; then
    PREV_IMAGE="$(docker inspect -f '{{.Config.Image}}' sylvie-api-1 2>/dev/null || true)"
fi

log "Deploying ${SYLVIE_IMAGE}"
log "Previous image: ${PREV_IMAGE:-none}"

compose --profile tools pull

log "Stopping application containers before migration"
compose stop api bot

if ! compose --profile tools run --rm --no-deps migrate; then
    log "Migration failed; application containers were not restarted"
    log "If the database predates migrations, back it up and stamp it once:"
    log "  SYLVIE_IMAGE=$SYLVIE_IMAGE docker compose --profile tools run --rm --no-deps migrate python /app/deploy/docker/backup_db.py --force"
    log "  SYLVIE_IMAGE=$SYLVIE_IMAGE docker compose --profile tools run --rm --no-deps migrate alembic stamp 0001_initial"

    if [ -n "$PREV_IMAGE" ]; then
        log "Restoring previous image ${PREV_IMAGE}"
        SYLVIE_IMAGE="$PREV_IMAGE" compose up -d --remove-orphans || true
    fi

    exit 1
fi

if compose up -d --remove-orphans --wait --wait-timeout 150; then
    printf '%s\n' "$SYLVIE_IMAGE" > .current_image
    log "Deployment succeeded"
    exit 0
fi

log "Health checks failed; rolling back"

if [ -n "$PREV_IMAGE" ]; then
    if SYLVIE_IMAGE="$PREV_IMAGE" compose up -d --remove-orphans --wait --wait-timeout 150; then
        log "Rolled back to ${PREV_IMAGE}"
    else
        log "Rollback to ${PREV_IMAGE} also failed"
    fi
else
    log "No previous image available for rollback"
fi

exit 1
