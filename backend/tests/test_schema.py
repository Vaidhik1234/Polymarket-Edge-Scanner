"""Run with RUN_SCHEMA_TESTS=1 against a migrated disposable PostgreSQL database."""
import os
import unittest
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Event, Market, MarketSnapshot, RuleVersion


@unittest.skipUnless(os.getenv("RUN_SCHEMA_TESTS") == "1", "requires a disposable PostgreSQL database")
class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.session = Session(engine())
        self.addCleanup(self.session.close)
        self.now = datetime.now(timezone.utc)
        self.session.add(Event(id="e", slug="event", title="Event", created_at=self.now))
        self.session.flush()
        self.session.add(Market(id="m", event_id="e", condition_id="cond", question="Question", status="active"))
        self.session.flush()

    def test_duplicate_upstream_id(self):
        self.session.add(Market(id="m2", event_id="e", condition_id="cond", question="Duplicate", status="active"))
        with self.assertRaises(IntegrityError):
            self.session.flush()

    def test_market_reference(self):
        self.session.add(MarketSnapshot(market_id="missing", observed_at=self.now))
        with self.assertRaises(IntegrityError):
            self.session.flush()

    def test_decimal_precision(self):
        amount = Decimal("123456789.123456789012345678")
        self.session.add(MarketSnapshot(market_id="m", liquidity_usd=amount, observed_at=self.now))
        self.assertEqual(self.session.scalar(select(MarketSnapshot.liquidity_usd)), amount)

    def test_rule_versions(self):
        for version in (1, 2):
            self.session.add(RuleVersion(market_id="m", version=version, original_text=str(version),
                                         effective_at=self.now, content_hash=str(version)))
        versions = self.session.scalars(select(RuleVersion.original_text).where(RuleVersion.market_id == "m").order_by(RuleVersion.version))
        self.assertEqual(list(versions), ["1", "2"])

    def test_repeated_event_import_preserves_rules_and_snapshots(self):
        from app.polymarket import EventRecord
        from app.sync import store_event

        event = EventRecord.model_validate({
            "id": "e2", "slug": "second", "title": "Second", "createdAt": self.now,
            "markets": [{"id": "m2", "conditionId": "c2", "question": "Sample?",
                         "active": True, "closed": False, "description": "First rules",
                         "outcomes": '["Yes","No"]', "clobTokenIds": '["111","222"]',
                         "volume": "124.50"}]})
        store_event(self.session, event, self.now)
        store_event(self.session, event, self.now)
        event.markets[0].description = "Updated rules"
        store_event(self.session, event, self.now)
        rules = self.session.scalars(select(RuleVersion.original_text).where(RuleVersion.market_id == "m2")
                                     .order_by(RuleVersion.version))
        self.assertEqual(list(rules), ["First rules", "Updated rules"])
        snapshots = self.session.scalars(select(MarketSnapshot).where(MarketSnapshot.market_id == "m2"))
        self.assertEqual(len(list(snapshots)), 1)

    def test_multiple_markets_without_condition_ids(self):
        for key in ("absent-1", "absent-2"):
            self.session.add(Market(id=key, event_id="e", question=key, status="inactive", condition_id=None))
        self.session.flush()
