"""Persist scanner pagination between worker runs."""
from alembic import op
import sqlalchemy as sa

revision = "ca128ef331ae"
down_revision = "69267bb385d0"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scan_checkpoints",
        sa.Column("name", sa.Text(), primary_key=True),
        sa.Column("next_offset", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("scan_checkpoints")
