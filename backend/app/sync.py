"""Import a bounded page of Gamma events atomically, preserving rule revisions."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256

import httpx
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.signals import price_snapshot
from app.database import engine
from app.models import Event, Market, MarketSnapshot, Outcome, RuleVersion, ScanCheckpoint
from app.polymarket import active_events


def store_event(session, event, now):
    session.merge(Event(id=event.id, title=event.title, slug=event.slug, created_at=event.createdAt))
    session.flush()
    for item in event.markets:
        status = "closed" if item.closed else "active" if item.active else "inactive"
        session.merge(Market(id=item.id, event_id=event.id, question=item.question,
                             condition_id=item.conditionId or None, opens_at=item.startDate,
                             deadline=item.endDate, status=status, created_at=item.createdAt,
                             resolved_at=item.closedTime if (item.umaResolutionStatus or "").lower()=="resolved" else None))
        session.flush()
        if item.clobTokenIds and len(item.outcomes) != len(item.clobTokenIds):
            raise ValueError(f"Outcome labels and tokens differ for market {item.id}")
        for label, token in zip(item.outcomes, item.clobTokenIds):
            session.merge(Outcome(token_id=token, market_id=item.id, label=label))
        previous = session.scalar(select(MarketSnapshot).where(MarketSnapshot.market_id == item.id)
                                  .order_by(MarketSnapshot.observed_at.desc()).limit(1))
        if previous is None or (previous.volume_usd, previous.liquidity_usd) != (item.volume, item.liquidity):
            session.add(MarketSnapshot(market_id=item.id, observed_at=now, volume_usd=item.volume,
                                       liquidity_usd=item.liquidity))
        if item.description:
            digest = sha256(item.description.encode()).hexdigest()
            latest = session.scalar(select(RuleVersion).where(RuleVersion.market_id == item.id)
                                    .order_by(RuleVersion.version.desc()).limit(1))
            if latest is None or latest.content_hash != digest:
                session.add(RuleVersion(market_id=item.id, version=latest.version + 1 if latest else 1,
                                        original_text=item.description, effective_at=now, content_hash=digest))
        if len(item.outcomePrices) == len(item.clobTokenIds):
            session.flush()
            for token, price in zip(item.clobTokenIds, item.outcomePrices):
                if 0 <= price <= 1:
                    price_snapshot(session,item.id,token,price,now)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=10, choices=range(1, 101), metavar="1..100")
    args = parser.parse_args()
    if args.offset < 0:
        parser.error("offset must be nonnegative")
    sync_page(args.offset, args.limit)


def sync_page(offset, limit):
    with Session(engine()) as session, session.begin():
        session.execute(text("SELECT pg_advisory_xact_lock(7631203)"))
        scheduled = offset is None
        if scheduled:
            checkpoint = session.get(ScanCheckpoint, "active_events")
            offset = checkpoint.next_offset if checkpoint else 0
        with httpx.Client() as client:
            events = active_events(client, offset=offset, limit=limit)
        now = datetime.now(timezone.utc)
        for event in events:
            store_event(session, event, now)
        if scheduled:
            next_offset = offset + len(events) if len(events) == limit else 0
            session.merge(ScanCheckpoint(name="active_events", next_offset=next_offset, updated_at=now))
    print(f"Imported {len(events)} events at offset {offset}")
    return len(events)


if __name__ == "__main__":
    main()
