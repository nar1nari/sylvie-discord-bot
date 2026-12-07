"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-07 00:00:00.000000

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "guild_settings",
        sa.Column("guild_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("birthday_channel_id", sa.BigInteger(), nullable=True),
        sa.Column("birthday_notifications_enabled", sa.Boolean(), nullable=False),
        sa.Column("left_at", sa.DateTime(), nullable=True),
        sa.Column("ai_provider", sa.String(), nullable=True),
        sa.Column("ai_model", sa.String(), nullable=True),
        sa.Column("ai_api_key", sa.Text(), nullable=True),
        sa.Column(
            "ai_channel_ids",
            sa.JSON(),
            server_default=sa.text("'[]'"),
            nullable=False,
        ),
        sa.Column(
            "ai_role_ids",
            sa.JSON(),
            server_default=sa.text("'[]'"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("guild_id"),
    )

    op.create_table(
        "birthdays",
        sa.Column("guild_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("user_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("day", sa.Integer(), nullable=False),
        sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("last_notified_on", sa.Date(), nullable=True),
        sa.ForeignKeyConstraint(
            ["guild_id"],
            ["guild_settings.guild_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("guild_id", "user_id"),
    )

    op.create_table(
        "memory_facts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("scope_id", sa.BigInteger(), nullable=False),
        sa.Column("fact", sa.Text(), nullable=False),
        sa.Column("added_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_memory_facts_scope_id",
        "memory_facts",
        ["scope_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_memory_facts_scope_id", table_name="memory_facts")
    op.drop_table("memory_facts")
    op.drop_table("birthdays")
    op.drop_table("guild_settings")
