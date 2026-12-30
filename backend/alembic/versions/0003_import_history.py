"""import history: blocks accidental duplicate file imports"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "import_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("sheet_format", sa.String(32), nullable=False),
        sa.Column("rows_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("teams_created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("participants_created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("teams_skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(32), nullable=False, server_default="completed"),
        sa.Column("errors_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_import_history_file_hash", "import_history", ["file_hash"], unique=True)


def downgrade():
    op.drop_index("ix_import_history_file_hash", table_name="import_history")
    op.drop_table("import_history")
