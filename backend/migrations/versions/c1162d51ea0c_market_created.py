"""Track upstream market creation timestamps."""
from alembic import op
import sqlalchemy as sa

revision="c1162d51ea0c"
down_revision="f11a0f4157c2"
branch_labels=depends_on=None

def upgrade():
    op.add_column("markets",sa.Column("created_at",sa.DateTime(timezone=True)))

def downgrade():
    op.drop_column("markets","created_at")
