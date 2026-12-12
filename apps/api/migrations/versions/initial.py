import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.create_table(
        "projects",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("revision", sa.Integer, primary_key=True),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("updated", sa.Float, nullable=False),
    )
    op.create_table(
        "jobs",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("created", sa.Float),
        sa.Column("name", sa.String),
        sa.Column("project", sa.String),
        sa.Column("state", sa.String),
        sa.Column("progress", sa.Float),
        sa.Column("detail", sa.Text),
        sa.Column("spec", sa.Text),
    )


def downgrade():
    op.drop_table("jobs")
    op.drop_table("projects")
