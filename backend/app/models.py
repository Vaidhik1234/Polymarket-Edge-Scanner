from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, Numeric, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (UniqueConstraint("slug"),)

    id = Column(Text, primary_key=True)
    slug = Column(Text, nullable=False)
    title = Column(Text, nullable=False)
    category = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False)


class Market(Base):
    __tablename__ = "markets"
    __table_args__ = (UniqueConstraint("condition_id"),)

    id = Column(Text, primary_key=True)
    event_id = Column(ForeignKey("events.id"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    condition_id = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    opens_at = Column(DateTime(timezone=True), nullable=True)
    deadline = Column(DateTime(timezone=True), nullable=True)
    status = Column(Text, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class Outcome(Base):
    __tablename__ = "outcomes"

    token_id = Column(Text, primary_key=True)
    market_id = Column(ForeignKey("markets.id"), nullable=False, index=True)
    label = Column(Text, nullable=False)
    payout = Column(Numeric(38, 18), nullable=True)


class MarketSnapshot(Base):
    __tablename__ = "market_snapshots"
    __table_args__ = (Index("ix_market_snapshots_timeline", "market_id", "observed_at"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    market_id = Column(ForeignKey("markets.id"), nullable=False, index=True)
    volume_usd = Column(Numeric(38, 18), nullable=True)
    liquidity_usd = Column(Numeric(38, 18), nullable=True)
    observed_at = Column(DateTime(timezone=True), nullable=False)


class QuoteSnapshot(Base):
    __tablename__ = "quote_snapshots"
    __table_args__ = (Index("ix_quote_snapshots_timeline", "token_id", "observed_at"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    token_id = Column(ForeignKey("outcomes.token_id"), nullable=False, index=True)
    best_bid = Column(Numeric(38, 18), nullable=True)
    best_ask = Column(Numeric(38, 18), nullable=True)
    last_price = Column(Numeric(38, 18), nullable=True)
    depth_usd = Column(Numeric(38, 18), nullable=True)
    observed_at = Column(DateTime(timezone=True), nullable=False)


class RuleVersion(Base):
    __tablename__ = "rule_versions"
    __table_args__ = (UniqueConstraint("market_id", "version"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    market_id = Column(ForeignKey("markets.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    original_text = Column(Text, nullable=False)
    expression = Column(JSONB, nullable=True)
    effective_at = Column(DateTime(timezone=True), nullable=False)
    content_hash = Column(Text, nullable=False)


class Condition(Base):
    __tablename__ = "conditions"
    __table_args__ = (UniqueConstraint("rule_version_id", "condition_key"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    rule_version_id = Column(ForeignKey("rule_versions.id"), nullable=False, index=True)
    condition_key = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    test_type = Column(Text, nullable=False)
    parameters = Column(JSONB, nullable=False)
    source_policy = Column(JSONB, nullable=False)


class Source(Base):
    __tablename__ = "sources"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    name = Column(Text, nullable=False)
    kind = Column(Text, nullable=False)
    url = Column(Text, nullable=False)
    enabled = Column(Boolean, nullable=False)


class Clarification(Base):
    __tablename__ = "clarifications"
    __table_args__ = (UniqueConstraint("market_id", "source_id", "message_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    market_id = Column(ForeignKey("markets.id"), nullable=False, index=True)
    rule_version_id = Column(ForeignKey("rule_versions.id"), nullable=True, index=True)
    source_id = Column(ForeignKey("sources.id"), nullable=False, index=True)
    message_id = Column(Text, nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=False)
    detected_at = Column(DateTime(timezone=True), nullable=False)
    text = Column(Text, nullable=False)
    source_url = Column(Text, nullable=False)


class SourceWatch(Base):
    __tablename__ = "source_watches"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    market_id = Column(ForeignKey("markets.id"), nullable=False, index=True)
    source_id = Column(ForeignKey("sources.id"), nullable=False, index=True)
    query_config = Column(JSONB, nullable=False)
    poll_seconds = Column(Integer, nullable=False)
    last_checked_at = Column(DateTime(timezone=True), nullable=True)


class Evidence(Base):
    __tablename__ = "evidence"
    __table_args__ = (UniqueConstraint("source_id", "external_key", "content_hash"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    source_id = Column(ForeignKey("sources.id"), nullable=False, index=True)
    external_key = Column(Text, nullable=False)
    url = Column(Text, nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)
    observed_at = Column(DateTime(timezone=True), nullable=False)
    content_hash = Column(Text, nullable=False)
    payload = Column(JSONB, nullable=False)


class Evaluation(Base):
    __tablename__ = "evaluations"
    __table_args__ = (Index("ix_evaluations_timeline", "condition_id", "evaluated_at"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    condition_id = Column(ForeignKey("conditions.id"), nullable=False, index=True)
    state = Column(Text, nullable=False)
    event_at = Column(DateTime(timezone=True), nullable=True)
    evaluated_at = Column(DateTime(timezone=True), nullable=False)
    rationale = Column(Text, nullable=False)
    confidence = Column(Numeric(38, 18), nullable=True)


class EvaluationEvidence(Base):
    __tablename__ = "evaluation_evidence"

    evaluation_id = Column(ForeignKey("evaluations.id"), primary_key=True)
    evidence_id = Column(ForeignKey("evidence.id"), primary_key=True)
    role = Column(Text, nullable=False)
    excerpt = Column(Text, nullable=True)


class Wallet(Base):
    __tablename__ = "wallets"

    address = Column(Text, primary_key=True)
    username = Column(Text, nullable=True)
    tracked_since = Column(DateTime(timezone=True), nullable=False)
    is_watched = Column(Boolean, nullable=False)


class WalletActivity(Base):
    __tablename__ = "wallet_activity"
    __table_args__ = (Index("ix_wallet_activity_timeline", "wallet_address", "occurred_at"),)

    id = Column(Text, primary_key=True)
    wallet_address = Column(ForeignKey("wallets.address"), nullable=False, index=True)
    market_id = Column(ForeignKey("markets.id"), nullable=True, index=True)
    token_id = Column(ForeignKey("outcomes.token_id"), nullable=True, index=True)
    kind = Column(Text, nullable=False)
    side = Column(Text, nullable=True)
    shares_delta = Column(Numeric(38, 18), nullable=True)
    cash_delta = Column(Numeric(38, 18), nullable=True)
    fee_usd = Column(Numeric(38, 18), nullable=True)
    tx_hash = Column(Text, nullable=True)
    occurred_at = Column(DateTime(timezone=True), nullable=False)


class Position(Base):
    __tablename__ = "positions"

    wallet_address = Column(ForeignKey("wallets.address"), primary_key=True)
    token_id = Column(ForeignKey("outcomes.token_id"), primary_key=True)
    shares = Column(Numeric(38, 18), nullable=False)
    avg_entry = Column(Numeric(38, 18), nullable=True)
    realized_pnl = Column(Numeric(38, 18), nullable=True)
    unrealized_pnl = Column(Numeric(38, 18), nullable=True)
    calculated_at = Column(DateTime(timezone=True), nullable=False)


class Opportunity(Base):
    __tablename__ = "opportunities"
    __table_args__ = (Index("ix_opportunities_timeline", "market_id", "detected_at"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    market_id = Column(ForeignKey("markets.id"), nullable=False, index=True)
    token_id = Column(ForeignKey("outcomes.token_id"), nullable=True, index=True)
    rule_version_id = Column(ForeignKey("rule_versions.id"), nullable=False, index=True)
    kind = Column(Text, nullable=False)
    status = Column(Text, nullable=False)
    market_price = Column(Numeric(38, 18), nullable=True)
    confidence = Column(Numeric(38, 18), nullable=True)
    signal_key = Column(Text, unique=True)
    details = Column(JSONB, nullable=True)
    reasoning = Column(Text, nullable=False)
    detected_at = Column(DateTime(timezone=True), nullable=False)


class OpportunityEvaluation(Base):
    __tablename__ = "opportunity_evaluations"

    opportunity_id = Column(ForeignKey("opportunities.id"), primary_key=True)
    evaluation_id = Column(ForeignKey("evaluations.id"), primary_key=True)


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (UniqueConstraint("dedupe_key"),)

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    message = Column(Text, nullable=True)
    opportunity_id = Column(ForeignKey("opportunities.id"), nullable=True, index=True)
    clarification_id = Column(ForeignKey("clarifications.id"), nullable=True, index=True)
    wallet_activity_id = Column(ForeignKey("wallet_activity.id"), nullable=True, index=True)
    channel = Column(Text, nullable=False)
    dedupe_key = Column(Text, nullable=False)
    status = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    sent_at = Column(DateTime(timezone=True), nullable=True)


class ScanCheckpoint(Base):
    __tablename__ = "scan_checkpoints"

    name = Column(Text, primary_key=True)
    next_offset = Column(Integer, nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)


class MarketEvidence(Base):
    __tablename__ = "market_evidence"

    market_id = Column(ForeignKey("markets.id"), primary_key=True)
    evidence_id = Column(ForeignKey("evidence.id"), primary_key=True, index=True)
    role = Column(Text, nullable=False)


class MonitorState(Base):
    __tablename__ = "monitor_state"

    key = Column(Text, primary_key=True)
    data = Column(JSONB, nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)
