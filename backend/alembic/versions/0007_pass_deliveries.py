"""pass delivery tracking (Milestone 10)"""
from alembic import op
import sqlalchemy as sa
revision = "0007"; down_revision = "0006"; branch_labels = None; depends_on = None
def upgrade():
    op.create_table("pass_deliveries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("qr_pass_id", sa.Integer(), sa.ForeignKey("qr_passes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("channel", sa.String(16), nullable=False),
        sa.Column("recipient", sa.String(200), nullable=False, server_default=""),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("last_error", sa.Text(), nullable=False, server_default=""),
        sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("actor_name", sa.String(120), nullable=False, server_default="system"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True))
    for c in ("team_id", "channel", "status", "created_at"):
        op.create_index(f"ix_pass_deliveries_{c}", "pass_deliveries", [c])
def downgrade():
    op.drop_table("pass_deliveries")
