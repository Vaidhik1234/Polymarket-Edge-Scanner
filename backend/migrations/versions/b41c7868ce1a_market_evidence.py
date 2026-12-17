"""Associate a source excerpt with multiple markets."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision = "b41c7868ce1a"
down_revision = "cdd10e038f24"
branch_labels = depends_on = None


def upgrade():
    op.create_table("market_evidence",
                    sa.Column("market_id", sa.Text(), sa.ForeignKey("markets.id"), primary_key=True),
                    sa.Column("evidence_id", UUID(as_uuid=True), sa.ForeignKey("evidence.id"), primary_key=True),
                    sa.Column("role", sa.Text(), nullable=False))
    op.create_index("ix_market_evidence_evidence_id", "market_evidence", ["evidence_id"])


def downgrade():
    op.drop_table("market_evidence")
