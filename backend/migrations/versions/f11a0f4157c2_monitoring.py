"""Provider cursors, research signal metadata and delivery messages."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "f11a0f4157c2"
down_revision = "b41c7868ce1a"
branch_labels = depends_on = None


def upgrade():
    op.create_table("monitor_state", sa.Column("key", sa.Text(), primary_key=True),
                    sa.Column("data", JSONB, nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
    op.add_column("alerts", sa.Column("message", sa.Text()))
    op.add_column("opportunities", sa.Column("details", JSONB))
    op.add_column("opportunities", sa.Column("signal_key", sa.Text()))
    op.create_unique_constraint("uq_opportunity_signal", "opportunities", ["signal_key"])


def downgrade():
    op.drop_constraint("uq_opportunity_signal", "opportunities")
    op.drop_column("opportunities", "signal_key")
    op.drop_column("opportunities", "details")
    op.drop_column("alerts", "message")
    op.drop_table("monitor_state")
