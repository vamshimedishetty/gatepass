"""attendance records: one first-entry row per participant"""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "attendance_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("participant_id", sa.Integer(),
                  sa.ForeignKey("participants.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("team_id", sa.Integer(),
                  sa.ForeignKey("teams.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("qr_pass_id", sa.Integer(),
                  sa.ForeignKey("qr_passes.id", ondelete="SET NULL"),
                  nullable=True),
        sa.Column("volunteer_name", sa.String(120), nullable=False),
        sa.Column("checked_in_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("participant_id",
                            name="uq_attendance_one_entry_per_participant"),
    )
    op.create_index("ix_attendance_records_participant_id",
                    "attendance_records", ["participant_id"])
    op.create_index("ix_attendance_records_team_id",
                    "attendance_records", ["team_id"])
    op.create_index("ix_attendance_records_checked_in_at",
                    "attendance_records", ["checked_in_at"])


def downgrade():
    op.drop_index("ix_attendance_records_checked_in_at",
                  table_name="attendance_records")
    op.drop_index("ix_attendance_records_team_id",
                  table_name="attendance_records")
    op.drop_index("ix_attendance_records_participant_id",
                  table_name="attendance_records")
    op.drop_table("attendance_records")
