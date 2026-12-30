"""Keep prompts next to the immutable job spec in the existing project store."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.create_table(
        "director_turns",
        sa.Column("id", sa.String, sa.ForeignKey("jobs.id"), primary_key=True),
        sa.Column("thread", sa.String, nullable=False),
        sa.Column("revision", sa.Integer, nullable=False),
        sa.Column("prompt", sa.Text, nullable=False),
        sa.Column("response", sa.Text, nullable=False),
        sa.UniqueConstraint("thread", "revision"),
    )


def downgrade():
    op.drop_table("director_turns")
