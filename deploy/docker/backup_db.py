from __future__ import annotations

import os
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

BACKUP_COMMAND = (
    "docker compose --profile tools run --rm --no-deps migrate "
    "python /app/deploy/docker/backup_db.py --force"
)
STAMP_COMMAND = (
    "docker compose --profile tools run --rm --no-deps migrate "
    "alembic stamp 0001_initial"
)


def _backup(source_path: Path, backup_dir: Path, keep: int) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    destination = backup_dir / f"sylvie-{timestamp}.db"

    source = sqlite3.connect(source_path, timeout=30)
    target = sqlite3.connect(destination, timeout=30)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()

    backups = sorted(backup_dir.glob("sylvie-*.db"), key=lambda path: path.name)
    for old_backup in backups[:-keep]:
        old_backup.unlink()

    return destination


def main() -> int:
    force = "--force" in sys.argv[1:]
    db_path = Path(os.getenv("DB_PATH", "/data/sylvie.db"))
    backup_dir = Path(os.getenv("BACKUP_DIR", str(db_path.parent / "backups")))
    keep = int(os.getenv("BACKUP_KEEP", "10"))

    if not db_path.exists():
        print(f"No existing database at {db_path}; Alembic will create it.")
        return 0

    connection = sqlite3.connect(db_path, timeout=30)
    try:
        rows = connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    finally:
        connection.close()

    tables = {row[0] for row in rows}

    if not tables:
        print(f"Database at {db_path} is empty; Alembic will create the schema.")
        return 0

    if "alembic_version" not in tables and not force:
        print(
            "Refusing to migrate an existing database without Alembic history.\n"
            "The schema already exists and contains data. Stop the app, back up "
            "the database, then run the one-time stamp command:\n\n"
            f"  {BACKUP_COMMAND}\n"
            f"  {STAMP_COMMAND}\n\n"
            "After stamping, deploy again; future migrations run automatically.",
            file=sys.stderr,
        )
        return 2

    destination = _backup(db_path, backup_dir, keep)
    print(f"Database backup created at {destination}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
