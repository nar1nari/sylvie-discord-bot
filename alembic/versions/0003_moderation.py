"""moderation warnings and scheduled unbans

Revision ID: 0003_moderation
Revises: 0002_ai_prompt_overrides
Create Date: 2026-12-11 00:00:00.000000

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_moderation"
down_revision: str | None = "0002_ai_prompt_overrides"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("guild_settings") as batch:
        batch.add_column(
            sa.Column(
                "warn_sequence",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )

    op.create_table(
        "warns",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("guild_id", sa.BigInteger(), nullable=False),
        sa.Column("warn_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("moderator_id", sa.BigInteger(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["guild_id"],
            ["guild_settings.guild_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("guild_id", "warn_id", name="uq_warns_guild_id_warn_id"),
    )
    op.create_index(
        "ix_warns_guild_id_user_id",
        "warns",
        ["guild_id", "user_id"],
        unique=False,
    )
    op.create_index(
        "ix_warns_expires_at",
        "warns",
        ["expires_at"],
        unique=False,
    )

    op.create_table(
        "scheduled_unbans",
        sa.Column("guild_id", sa.BigInteger(), nullable=False, autoincrement=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, autoincrement=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["guild_id"],
            ["guild_settings.guild_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("guild_id", "user_id"),
    )
    op.create_index(
        "ix_scheduled_unbans_expires_at",
        "scheduled_unbans",
        ["expires_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_scheduled_unbans_expires_at", table_name="scheduled_unbans")
    op.drop_table("scheduled_unbans")

    op.drop_index("ix_warns_expires_at", table_name="warns")
    op.drop_index("ix_warns_guild_id_user_id", table_name="warns")
    op.drop_table("warns")

    with op.batch_alter_table("guild_settings") as batch:
        batch.drop_column("warn_sequence")
