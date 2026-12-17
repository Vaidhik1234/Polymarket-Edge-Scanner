"""Record sourced clarifications independently of original rule versions."""
import re
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime, BaseModel, Field, field_validator
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.signals import signal
from app.database import get_session
from app.models import Alert, Clarification, Market, RuleVersion, Source

router = APIRouter(prefix="/clarifications")
MESSAGE = re.compile(r"https://(?:www\.)?discord\.com/channels/([0-9]{1,20})/([0-9]{1,20})/([0-9]{1,20})")


class Submission(BaseModel):
    source_url: str
    published_at: AwareDatetime
    text: str = Field(min_length=1, max_length=12000)
    market_ids: list[str] = Field(min_length=1, max_length=50)

    @field_validator("source_url")
    @classmethod
    def message_link(cls, value):
        if not MESSAGE.fullmatch(value):
            raise ValueError("Provide a Discord server message permalink")
        return value


@router.post("")
def record(item: Submission, session: Session = Depends(get_session)):
    guild, channel, message_id = MESSAGE.fullmatch(item.source_url).groups()
    url = f"https://discord.com/channels/{guild}/{channel}"
    ids = sorted(set(item.market_ids))
    now = datetime.now(timezone.utc)
    if not item.text.strip() or item.published_at > now:
        raise HTTPException(422, "Supply nonempty text and a publication time in the past")
    markets = session.scalars(select(Market.id).where(Market.id.in_(ids))).all()
    if set(markets) != set(ids):
        raise HTTPException(422, "Every selected market must already be collected")
    session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:url, 0))"), {"url": url})
    source = session.scalar(select(Source).where(Source.kind == "discord", Source.url == url))
    if source is None:
        source = Source(kind="discord", url=url, name="Discord channel " + channel, enabled=True)
        session.add(source)
        session.flush()
    created = 0
    for market_id in ids:
        existing = session.scalar(select(Clarification).where(Clarification.market_id == market_id,
                                  Clarification.source_id == source.id, Clarification.message_id == message_id))
        if existing:
            if existing.text != item.text or existing.published_at != item.published_at:
                raise HTTPException(409, "This message already has a different recorded text or timestamp")
            continue
        version = session.scalar(select(RuleVersion.id).where(RuleVersion.market_id == market_id,
                                 RuleVersion.effective_at <= item.published_at).order_by(RuleVersion.version.desc()).limit(1))
        clarification = Clarification(market_id=market_id, rule_version_id=version, source_id=source.id,
                                      message_id=message_id, text=item.text, published_at=item.published_at,
                                      detected_at=now, source_url=url + "/" + message_id)
        session.add(clarification)
        session.flush()
        session.add(Alert(message=f"Clarification for market {market_id}: {item.text[:3000]} {item.source_url}", clarification_id=clarification.id, channel="in_app", status="delivered",
                          created_at=now, sent_at=now, dedupe_key=f"clarification:{clarification.id}:in_app"))
        signal(session, market_id, message_id, "Clarification", item.text[:500], sources=[item.source_url])
        created += 1
    session.commit()
    return {"created": created, "market_ids": ids}


@router.get("")
def timeline(market_id: Optional[str] = None, offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    query = select(Clarification.market_id, Market.question, Clarification.text, Clarification.source_url,
                   Clarification.published_at, Clarification.detected_at, Clarification.message_id).join(Market)
    if market_id:
        query = query.where(Clarification.market_id == market_id)
    return session.execute(query.order_by(Clarification.published_at.desc(), Clarification.id)
                           .offset(offset).limit(50)).mappings().all()


@router.get("/alerts")
def alerts(offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    query = (select(Alert.id, Alert.created_at, Alert.status, Clarification.market_id,
                    Market.question, Clarification.text, Clarification.source_url)
             .select_from(Alert).join(Clarification).join(Market)
             .where(Alert.channel == "in_app").order_by(Alert.created_at.desc(), Alert.id)
             .offset(offset).limit(50))
    return session.execute(query).mappings().all()


@router.get("/{market_id}/price-context")
def price_context(market_id: str, session: Session = Depends(get_session)):
    from app.models import Outcome, QuoteSnapshot
    changes=session.scalars(select(Clarification).where(Clarification.market_id==market_id)
                            .order_by(Clarification.published_at.desc()).limit(15)).all()
    outcomes=session.scalars(select(Outcome).where(Outcome.market_id==market_id)).all()
    result=[]
    for change in changes:
        for outcome in outcomes:
            base=select(QuoteSnapshot).where(QuoteSnapshot.token_id==outcome.token_id,QuoteSnapshot.last_price.is_not(None))
            before=session.scalar(base.where(QuoteSnapshot.observed_at<change.published_at)
                                  .order_by(QuoteSnapshot.observed_at.desc()).limit(1))
            after=session.scalar(base.where(QuoteSnapshot.observed_at>=change.published_at)
                                 .order_by(QuoteSnapshot.observed_at).limit(1))
            result.append({"message_id":change.message_id,"outcome":outcome.label,
                           "before":None if not before else {"price":str(before.last_price),"at":before.observed_at},
                           "after":None if not after else {"price":str(after.last_price),"at":after.observed_at}})
    return result
