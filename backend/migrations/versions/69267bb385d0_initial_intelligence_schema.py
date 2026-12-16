"""initial intelligence schema

Revision ID: 69267bb385d0
Revises:
Create Date: 2026-12-16 14:16:31.430144

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '69267bb385d0'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('events',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('slug', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('category', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('slug')
    )
    op.create_table('sources',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('enabled', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('wallets',
    sa.Column('address', sa.Text(), nullable=False),
    sa.Column('username', sa.Text(), nullable=True),
    sa.Column('tracked_since', sa.DateTime(timezone=True), nullable=False),
    sa.Column('is_watched', sa.Boolean(), nullable=False),
    sa.PrimaryKeyConstraint('address')
    )
    op.create_table('evidence',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('source_id', sa.UUID(), nullable=False),
    sa.Column('external_key', sa.Text(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('content_hash', sa.Text(), nullable=False),
    sa.Column('payload', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('source_id', 'external_key', 'content_hash')
    )
    op.create_index(op.f('ix_evidence_source_id'), 'evidence', ['source_id'], unique=False)
    op.create_table('markets',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('event_id', sa.Text(), nullable=False),
    sa.Column('question', sa.Text(), nullable=False),
    sa.Column('condition_id', sa.Text(), nullable=False),
    sa.Column('opens_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('deadline', sa.DateTime(timezone=True), nullable=True),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['event_id'], ['events.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('condition_id')
    )
    op.create_index(op.f('ix_markets_event_id'), 'markets', ['event_id'], unique=False)
    op.create_table('market_snapshots',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('market_id', sa.Text(), nullable=False),
    sa.Column('volume_usd', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('liquidity_usd', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['market_id'], ['markets.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_market_snapshots_market_id'), 'market_snapshots', ['market_id'], unique=False)
    op.create_index('ix_market_snapshots_timeline', 'market_snapshots', ['market_id', 'observed_at'], unique=False)
    op.create_table('outcomes',
    sa.Column('token_id', sa.Text(), nullable=False),
    sa.Column('market_id', sa.Text(), nullable=False),
    sa.Column('label', sa.Text(), nullable=False),
    sa.Column('payout', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.ForeignKeyConstraint(['market_id'], ['markets.id'], ),
    sa.PrimaryKeyConstraint('token_id')
    )
    op.create_index(op.f('ix_outcomes_market_id'), 'outcomes', ['market_id'], unique=False)
    op.create_table('rule_versions',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('market_id', sa.Text(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('original_text', sa.Text(), nullable=False),
    sa.Column('expression', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('effective_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('content_hash', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['market_id'], ['markets.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('market_id', 'version')
    )
    op.create_index(op.f('ix_rule_versions_market_id'), 'rule_versions', ['market_id'], unique=False)
    op.create_table('source_watches',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('market_id', sa.Text(), nullable=False),
    sa.Column('source_id', sa.UUID(), nullable=False),
    sa.Column('query_config', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('poll_seconds', sa.Integer(), nullable=False),
    sa.Column('last_checked_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['market_id'], ['markets.id'], ),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_source_watches_market_id'), 'source_watches', ['market_id'], unique=False)
    op.create_index(op.f('ix_source_watches_source_id'), 'source_watches', ['source_id'], unique=False)
    op.create_table('clarifications',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('market_id', sa.Text(), nullable=False),
    sa.Column('rule_version_id', sa.UUID(), nullable=True),
    sa.Column('source_id', sa.UUID(), nullable=False),
    sa.Column('message_id', sa.Text(), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('source_url', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['market_id'], ['markets.id'], ),
    sa.ForeignKeyConstraint(['rule_version_id'], ['rule_versions.id'], ),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('market_id', 'source_id', 'message_id')
    )
    op.create_index(op.f('ix_clarifications_market_id'), 'clarifications', ['market_id'], unique=False)
    op.create_index(op.f('ix_clarifications_rule_version_id'), 'clarifications', ['rule_version_id'], unique=False)
    op.create_index(op.f('ix_clarifications_source_id'), 'clarifications', ['source_id'], unique=False)
    op.create_table('conditions',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('rule_version_id', sa.UUID(), nullable=False),
    sa.Column('condition_key', sa.Text(), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('test_type', sa.Text(), nullable=False),
    sa.Column('parameters', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('source_policy', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.ForeignKeyConstraint(['rule_version_id'], ['rule_versions.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('rule_version_id', 'condition_key')
    )
    op.create_index(op.f('ix_conditions_rule_version_id'), 'conditions', ['rule_version_id'], unique=False)
    op.create_table('opportunities',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('market_id', sa.Text(), nullable=False),
    sa.Column('token_id', sa.Text(), nullable=True),
    sa.Column('rule_version_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('market_price', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('confidence', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('reasoning', sa.Text(), nullable=False),
    sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['market_id'], ['markets.id'], ),
    sa.ForeignKeyConstraint(['rule_version_id'], ['rule_versions.id'], ),
    sa.ForeignKeyConstraint(['token_id'], ['outcomes.token_id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_opportunities_market_id'), 'opportunities', ['market_id'], unique=False)
    op.create_index(op.f('ix_opportunities_rule_version_id'), 'opportunities', ['rule_version_id'], unique=False)
    op.create_index('ix_opportunities_timeline', 'opportunities', ['market_id', 'detected_at'], unique=False)
    op.create_index(op.f('ix_opportunities_token_id'), 'opportunities', ['token_id'], unique=False)
    op.create_table('positions',
    sa.Column('wallet_address', sa.Text(), nullable=False),
    sa.Column('token_id', sa.Text(), nullable=False),
    sa.Column('shares', sa.Numeric(precision=38, scale=18), nullable=False),
    sa.Column('avg_entry', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('realized_pnl', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('unrealized_pnl', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('calculated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['token_id'], ['outcomes.token_id'], ),
    sa.ForeignKeyConstraint(['wallet_address'], ['wallets.address'], ),
    sa.PrimaryKeyConstraint('wallet_address', 'token_id')
    )
    op.create_table('quote_snapshots',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('token_id', sa.Text(), nullable=False),
    sa.Column('best_bid', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('best_ask', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('last_price', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('depth_usd', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['token_id'], ['outcomes.token_id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_quote_snapshots_timeline', 'quote_snapshots', ['token_id', 'observed_at'], unique=False)
    op.create_index(op.f('ix_quote_snapshots_token_id'), 'quote_snapshots', ['token_id'], unique=False)
    op.create_table('wallet_activity',
    sa.Column('id', sa.Text(), nullable=False),
    sa.Column('wallet_address', sa.Text(), nullable=False),
    sa.Column('market_id', sa.Text(), nullable=True),
    sa.Column('token_id', sa.Text(), nullable=True),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('side', sa.Text(), nullable=True),
    sa.Column('shares_delta', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('cash_delta', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('fee_usd', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.Column('tx_hash', sa.Text(), nullable=True),
    sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['market_id'], ['markets.id'], ),
    sa.ForeignKeyConstraint(['token_id'], ['outcomes.token_id'], ),
    sa.ForeignKeyConstraint(['wallet_address'], ['wallets.address'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_wallet_activity_market_id'), 'wallet_activity', ['market_id'], unique=False)
    op.create_index('ix_wallet_activity_timeline', 'wallet_activity', ['wallet_address', 'occurred_at'], unique=False)
    op.create_index(op.f('ix_wallet_activity_token_id'), 'wallet_activity', ['token_id'], unique=False)
    op.create_index(op.f('ix_wallet_activity_wallet_address'), 'wallet_activity', ['wallet_address'], unique=False)
    op.create_table('alerts',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('opportunity_id', sa.UUID(), nullable=True),
    sa.Column('clarification_id', sa.UUID(), nullable=True),
    sa.Column('wallet_activity_id', sa.Text(), nullable=True),
    sa.Column('channel', sa.Text(), nullable=False),
    sa.Column('dedupe_key', sa.Text(), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['clarification_id'], ['clarifications.id'], ),
    sa.ForeignKeyConstraint(['opportunity_id'], ['opportunities.id'], ),
    sa.ForeignKeyConstraint(['wallet_activity_id'], ['wallet_activity.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('dedupe_key')
    )
    op.create_index(op.f('ix_alerts_clarification_id'), 'alerts', ['clarification_id'], unique=False)
    op.create_index(op.f('ix_alerts_opportunity_id'), 'alerts', ['opportunity_id'], unique=False)
    op.create_index(op.f('ix_alerts_wallet_activity_id'), 'alerts', ['wallet_activity_id'], unique=False)
    op.create_table('evaluations',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('condition_id', sa.UUID(), nullable=False),
    sa.Column('state', sa.Text(), nullable=False),
    sa.Column('event_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('rationale', sa.Text(), nullable=False),
    sa.Column('confidence', sa.Numeric(precision=38, scale=18), nullable=True),
    sa.ForeignKeyConstraint(['condition_id'], ['conditions.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_evaluations_condition_id'), 'evaluations', ['condition_id'], unique=False)
    op.create_index('ix_evaluations_timeline', 'evaluations', ['condition_id', 'evaluated_at'], unique=False)
    op.create_table('evaluation_evidence',
    sa.Column('evaluation_id', sa.UUID(), nullable=False),
    sa.Column('evidence_id', sa.UUID(), nullable=False),
    sa.Column('role', sa.Text(), nullable=False),
    sa.Column('excerpt', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['evaluation_id'], ['evaluations.id'], ),
    sa.ForeignKeyConstraint(['evidence_id'], ['evidence.id'], ),
    sa.PrimaryKeyConstraint('evaluation_id', 'evidence_id')
    )
    op.create_table('opportunity_evaluations',
    sa.Column('opportunity_id', sa.UUID(), nullable=False),
    sa.Column('evaluation_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['evaluation_id'], ['evaluations.id'], ),
    sa.ForeignKeyConstraint(['opportunity_id'], ['opportunities.id'], ),
    sa.PrimaryKeyConstraint('opportunity_id', 'evaluation_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('opportunity_evaluations')
    op.drop_table('evaluation_evidence')
    op.drop_index('ix_evaluations_timeline', table_name='evaluations')
    op.drop_index(op.f('ix_evaluations_condition_id'), table_name='evaluations')
    op.drop_table('evaluations')
    op.drop_index(op.f('ix_alerts_wallet_activity_id'), table_name='alerts')
    op.drop_index(op.f('ix_alerts_opportunity_id'), table_name='alerts')
    op.drop_index(op.f('ix_alerts_clarification_id'), table_name='alerts')
    op.drop_table('alerts')
    op.drop_index(op.f('ix_wallet_activity_wallet_address'), table_name='wallet_activity')
    op.drop_index(op.f('ix_wallet_activity_token_id'), table_name='wallet_activity')
    op.drop_index('ix_wallet_activity_timeline', table_name='wallet_activity')
    op.drop_index(op.f('ix_wallet_activity_market_id'), table_name='wallet_activity')
    op.drop_table('wallet_activity')
    op.drop_index(op.f('ix_quote_snapshots_token_id'), table_name='quote_snapshots')
    op.drop_index('ix_quote_snapshots_timeline', table_name='quote_snapshots')
    op.drop_table('quote_snapshots')
    op.drop_table('positions')
    op.drop_index(op.f('ix_opportunities_token_id'), table_name='opportunities')
    op.drop_index('ix_opportunities_timeline', table_name='opportunities')
    op.drop_index(op.f('ix_opportunities_rule_version_id'), table_name='opportunities')
    op.drop_index(op.f('ix_opportunities_market_id'), table_name='opportunities')
    op.drop_table('opportunities')
    op.drop_index(op.f('ix_conditions_rule_version_id'), table_name='conditions')
    op.drop_table('conditions')
    op.drop_index(op.f('ix_clarifications_source_id'), table_name='clarifications')
    op.drop_index(op.f('ix_clarifications_rule_version_id'), table_name='clarifications')
    op.drop_index(op.f('ix_clarifications_market_id'), table_name='clarifications')
    op.drop_table('clarifications')
    op.drop_index(op.f('ix_source_watches_source_id'), table_name='source_watches')
    op.drop_index(op.f('ix_source_watches_market_id'), table_name='source_watches')
    op.drop_table('source_watches')
    op.drop_index(op.f('ix_rule_versions_market_id'), table_name='rule_versions')
    op.drop_table('rule_versions')
    op.drop_index(op.f('ix_outcomes_market_id'), table_name='outcomes')
    op.drop_table('outcomes')
    op.drop_index('ix_market_snapshots_timeline', table_name='market_snapshots')
    op.drop_index(op.f('ix_market_snapshots_market_id'), table_name='market_snapshots')
    op.drop_table('market_snapshots')
    op.drop_index(op.f('ix_markets_event_id'), table_name='markets')
    op.drop_table('markets')
    op.drop_index(op.f('ix_evidence_source_id'), table_name='evidence')
    op.drop_table('evidence')
    op.drop_table('wallets')
    op.drop_table('sources')
    op.drop_table('events')
