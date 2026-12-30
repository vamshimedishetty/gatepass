"""qr passes: one active QR per team, token only, no personal data"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "qr_passes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "team_id",
            sa.Integer(),
            sa.ForeignKey("teams.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token", sa.String(64), nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.true()
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_qr_passes_team_id", "qr_passes", ["team_id"])
    op.create_index("ix_qr_passes_token", "qr_passes", ["token"], unique=True)
    # Database-level guarantee: at most one ACTIVE pass per team.
    op.create_index(
        "uq_one_active_qr_pass_per_team",
        "qr_passes",
        ["team_id"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
    )


def downgrade():
    op.drop_index("uq_one_active_qr_pass_per_team", table_name="qr_passes")
    op.drop_index("ix_qr_passes_token", table_name="qr_passes")
    op.drop_index("ix_qr_passes_team_id", table_name="qr_passes")
    op.drop_table("qr_passes")
