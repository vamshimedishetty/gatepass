"""team status, entry events, event config, audit logs (Milestone 9)"""
from alembic import op
import sqlalchemy as sa
revision="0006"; down_revision="0005"; branch_labels=None; depends_on=None
def upgrade():
    op.add_column("teams",sa.Column("status",sa.String(20),nullable=False,server_default="active"))
    op.add_column("teams",sa.Column("cancelled_at",sa.DateTime(timezone=True),nullable=True))
    op.create_index("ix_teams_status","teams",["status"])
    op.create_table("entry_events",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("participant_id",sa.Integer(),sa.ForeignKey("participants.id",ondelete="CASCADE"),nullable=False),
        sa.Column("team_id",sa.Integer(),sa.ForeignKey("teams.id",ondelete="CASCADE"),nullable=False),
        sa.Column("event_type",sa.String(16),nullable=False),
        sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="SET NULL"),nullable=True),
        sa.Column("volunteer_name",sa.String(120),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_entry_events_participant_id","entry_events",["participant_id"])
    op.create_index("ix_entry_events_team_id","entry_events",["team_id"])
    op.create_index("ix_entry_events_event_type","entry_events",["event_type"])
    op.create_index("ix_entry_events_created_at","entry_events",["created_at"])
    op.create_table("event_config",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("reentry_enabled",sa.Boolean(),nullable=False,server_default=sa.true()),
        sa.Column("reentry_start",sa.Time(),nullable=True),
        sa.Column("reentry_end",sa.Time(),nullable=True),
        sa.Column("updated_at",sa.DateTime(timezone=True),nullable=False))
    op.create_table("audit_logs",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("actor_user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="SET NULL"),nullable=True),
        sa.Column("actor_name",sa.String(120),nullable=False),
        sa.Column("actor_role",sa.String(20),nullable=False),
        sa.Column("action",sa.String(64),nullable=False),
        sa.Column("entity",sa.String(120),nullable=False),
        sa.Column("details",sa.Text(),nullable=False,server_default=""),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_audit_logs_action","audit_logs",["action"])
    op.create_index("ix_audit_logs_created_at","audit_logs",["created_at"])
def downgrade():
    op.drop_table("audit_logs"); op.drop_table("event_config"); op.drop_table("entry_events")
    op.drop_index("ix_teams_status",table_name="teams")
    op.drop_column("teams","cancelled_at"); op.drop_column("teams","status")
