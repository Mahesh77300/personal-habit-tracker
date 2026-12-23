"""Initial schema for habits, habit_logs, and daily_check_ins.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "habits",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "pillar",
            sa.Enum(
                "sleep",
                "sunlight",
                "food",
                "skin",
                "movement",
                name="habitpillar",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column(
            "tracking_type",
            sa.Enum(
                "boolean",
                "counter",
                "time",
                name="trackingtype",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("target_value", sa.Float(), nullable=True),
        sa.Column("unit", sa.String(length=40), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_seeded", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "target_value IS NULL OR target_value >= 0",
            name="ck_habits_target_value_non_negative",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_habits"),
        sa.UniqueConstraint("slug", name="uq_habits_slug"),
    )
    op.create_index("ix_habits_is_active", "habits", ["is_active"], unique=False)
    op.create_index("ix_habits_pillar", "habits", ["pillar"], unique=False)
    op.create_index(
        "ix_habits_pillar_is_active",
        "habits",
        ["pillar", "is_active"],
        unique=False,
    )
    op.create_index(
        "ix_habits_pillar_lower_name",
        "habits",
        ["pillar", sa.text("lower(name)")],
        unique=True,
    )

    op.create_table(
        "habit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("habit_id", sa.Integer(), nullable=False),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.Column("value_numeric", sa.Float(), nullable=True),
        sa.Column("value_time", sa.Time(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "value_numeric IS NULL OR value_numeric >= 0",
            name="ck_habit_logs_value_numeric_non_negative",
        ),
        sa.ForeignKeyConstraint(
            ["habit_id"],
            ["habits.id"],
            name="fk_habit_logs_habit_id_habits",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_habit_logs"),
        sa.UniqueConstraint(
            "habit_id",
            "log_date",
            name="uq_habit_logs_habit_id_log_date",
        ),
    )
    op.create_index("ix_habit_logs_habit_id", "habit_logs", ["habit_id"], unique=False)
    op.create_index("ix_habit_logs_log_date", "habit_logs", ["log_date"], unique=False)

    op.create_table(
        "daily_check_ins",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("wake_time", sa.Time(), nullable=False),
        sa.Column("sleep_time", sa.Time(), nullable=False),
        sa.Column("energy_score", sa.Integer(), nullable=False),
        sa.Column("skin_score", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "energy_score >= 1 AND energy_score <= 5",
            name="ck_daily_check_ins_energy_score_range",
        ),
        sa.CheckConstraint(
            "skin_score >= 1 AND skin_score <= 5",
            name="ck_daily_check_ins_skin_score_range",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_daily_check_ins"),
        sa.UniqueConstraint("log_date", name="uq_daily_check_ins_log_date"),
    )
    op.create_index(
        "ix_daily_check_ins_log_date",
        "daily_check_ins",
        ["log_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_daily_check_ins_log_date", table_name="daily_check_ins")
    op.drop_table("daily_check_ins")

    op.drop_index("ix_habit_logs_log_date", table_name="habit_logs")
    op.drop_index("ix_habit_logs_habit_id", table_name="habit_logs")
    op.drop_table("habit_logs")

    op.drop_index("ix_habits_pillar_lower_name", table_name="habits")
    op.drop_index("ix_habits_pillar_is_active", table_name="habits")
    op.drop_index("ix_habits_pillar", table_name="habits")
    op.drop_index("ix_habits_is_active", table_name="habits")
    op.drop_table("habits")
