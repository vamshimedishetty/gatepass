"""users table + attendance user_id"""
from alembic import op
import sqlalchemy as sa
revision="0005"; down_revision="0004"; branch_labels=None; depends_on=None
def upgrade():
    op.create_table("users",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("username",sa.String(64),nullable=False,unique=True),
        sa.Column("display_name",sa.String(120),nullable=False),
        sa.Column("password_hash",sa.String(300),nullable=False),
        sa.Column("role",sa.String(20),nullable=False),
        sa.Column("is_active",sa.Boolean(),nullable=False,server_default=sa.true()),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_users_username","users",["username"])
    op.create_index("ix_users_role","users",["role"])
    op.add_column("attendance_records",sa.Column("user_id",sa.Integer(),nullable=True))
    op.create_foreign_key("fk_attendance_user","attendance_records","users",["user_id"],["id"],ondelete="SET NULL")
    op.create_index("ix_attendance_records_user_id","attendance_records",["user_id"])
def downgrade():
    op.drop_index("ix_attendance_records_user_id",table_name="attendance_records")
    op.drop_constraint("fk_attendance_user","attendance_records",type_="foreignkey")
    op.drop_column("attendance_records","user_id")
    op.drop_table("users")
