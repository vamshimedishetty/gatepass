"""teams and participants"""
from alembic import op
import sqlalchemy as sa
revision="0001"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("teams",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("registration_id",sa.String(64),nullable=False),
        sa.Column("name",sa.String(160),nullable=False),
        sa.Column("college",sa.String(200),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_teams_registration_id","teams",["registration_id"],unique=True)
    op.create_table("participants",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("team_id",sa.Integer(),sa.ForeignKey("teams.id",ondelete="CASCADE"),nullable=False),
        sa.Column("name",sa.String(160),nullable=False),
        sa.Column("email",sa.String(200),nullable=True),
        sa.Column("phone",sa.String(32),nullable=True),
        sa.Column("is_leader",sa.Boolean(),nullable=False,server_default=sa.false()),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_participants_team_id","participants",["team_id"])
    op.create_index("uq_one_leader_per_team","participants",["team_id"],unique=True,postgresql_where=sa.text("is_leader = true"))
def downgrade():
    op.drop_index("uq_one_leader_per_team",table_name="participants")
    op.drop_index("ix_participants_team_id",table_name="participants")
    op.drop_table("participants")
    op.drop_index("ix_teams_registration_id",table_name="teams")
    op.drop_table("teams")
