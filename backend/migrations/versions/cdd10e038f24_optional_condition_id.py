"""Store absent upstream condition IDs as null."""
from alembic import op

revision = "cdd10e038f24"
down_revision = "ca128ef331ae"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("markets", "condition_id", nullable=True)
    op.execute("UPDATE markets SET condition_id = NULL WHERE condition_id = ''")


def downgrade():
    # The prior schema cannot represent multiple unknown IDs. Let PostgreSQL
    # reject the downgrade when an operator must backfill those IDs first.
    op.alter_column("markets", "condition_id", nullable=False)
