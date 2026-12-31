"""food coupons: member food passes, meal sessions, redemptions"""
from alembic import op
import sqlalchemy as sa
revision = "0009"; down_revision = "0008"; branch_labels = None; depends_on = None
def upgrade():
    op.add_column("pass_deliveries", sa.Column("kind", sa.String(16), nullable=False, server_default="entry"))
    op.create_index("ix_pass_deliveries_kind", "pass_deliveries", ["kind"])
    op.create_table("food_passes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("participant_id", sa.Integer(), sa.ForeignKey("participants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token", sa.String(128), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("token"))
    op.create_index("ix_food_passes_participant_id", "food_passes", ["participant_id"])
    op.create_index("ix_food_passes_team_id", "food_passes", ["team_id"])
    op.create_index("ix_food_passes_token", "food_passes", ["token"])
    op.create_index("uq_one_active_food_pass_per_participant", "food_passes", ["participant_id"],
                    unique=True, postgresql_where=sa.text("is_active = true"),
                    sqlite_where=sa.text("is_active = 1"))
    op.create_table("meal_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("only_entered", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    for c in ("name", "starts_at", "ends_at", "is_active"):
        op.create_index(f"ix_meal_sessions_{c}", "meal_sessions", [c])
    op.create_table("meal_redemptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meal_session_id", sa.Integer(), sa.ForeignKey("meal_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("participant_id", sa.Integer(), sa.ForeignKey("participants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("food_pass_id", sa.Integer(), sa.ForeignKey("food_passes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("volunteer_name", sa.String(120), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("is_override", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("override_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("redeemed_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("meal_session_id", "participant_id", name="uq_one_meal_per_participant"))
    for c in ("meal_session_id", "participant_id", "team_id", "user_id", "redeemed_at"):
        op.create_index(f"ix_meal_redemptions_{c}", "meal_redemptions", [c])
def downgrade():
    op.drop_table("meal_redemptions"); op.drop_table("meal_sessions"); op.drop_table("food_passes")
    op.drop_index("ix_pass_deliveries_kind", table_name="pass_deliveries")
    op.drop_column("pass_deliveries", "kind")
