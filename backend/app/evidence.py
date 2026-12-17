"""Source excerpts and their independently classified market associations."""
from datetime import datetime, timezone
from hashlib import sha256
from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.notifications import notify
from app.signals import evidence_signal
from app.database import get_session
from app.models import Evidence, Market, MarketEvidence, Source

router = APIRouter(prefix="/evidence")
Role = Literal["supporting", "contradictory", "unreviewed"]


class Submission(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    url: HttpUrl
    title: str = Field(min_length=1, max_length=500)
    excerpt: str = Field(min_length=1, max_length=8000)
    published_at: Optional[AwareDatetime] = None
    markets: dict[str, Role] = Field(min_length=1, max_length=100)


def save(session, entry, origin, source_url):
    if entry.published_at and entry.published_at > datetime.now(timezone.utc):
        raise HTTPException(422, "Publication time must be in the past")
    markets = set(session.scalars(select(Market.id).where(Market.id.in_(entry.markets))))
    if markets != entry.markets.keys():
        raise HTTPException(422, "Select collected market IDs")
    session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:url, 0))"), {"url": source_url})
    source = session.scalar(select(Source).where(Source.url == source_url, Source.kind == origin))
    if source is None:
        source = Source(url=source_url, kind=origin, name=entry.url.host, enabled=True)
        session.add(source)
        session.flush()
    url = str(entry.url)
    digest = sha256((entry.title+"\n"+entry.excerpt).encode()).hexdigest()
    row = session.scalar(select(Evidence).where(Evidence.source_id == source.id, Evidence.external_key == url,
                                               Evidence.content_hash == digest))
    if row is None:
        row = Evidence(source_id=source.id, url=url, external_key=url, content_hash=digest,
                       published_at=entry.published_at, observed_at=datetime.now(timezone.utc),
                       payload={"title": entry.title, "excerpt": entry.excerpt})
        session.add(row)
        session.flush()
    elif row.published_at is None and entry.published_at is not None:
        row.published_at = entry.published_at
    for market_id, role in entry.markets.items():
        link = session.get(MarketEvidence, (market_id, row.id))
        if link is None:
            notify(session, f"evidence:{market_id}:{row.id}", f"New evidence for market {market_id}: {entry.title} {url}")
            session.add(MarketEvidence(market_id=market_id, evidence_id=row.id, role=role))
        elif origin == "manual":
            link.role = role
        if origin == "manual":
            evidence_signal(session,market_id,row,role)
    return row.id


@router.post("")
def record(entry: Submission, session: Session = Depends(get_session)):
    identifier = save(session, entry, "manual", str(entry.url))
    session.commit()
    return {"id": identifier}


@router.get("")
def timeline(market_id: Optional[str] = None, role: Optional[Role] = None, offset: int = Query(0, ge=0),
             session: Session = Depends(get_session)):
    query = (select(Evidence.id, Evidence.url, Evidence.published_at, Evidence.observed_at, Evidence.payload,
                    MarketEvidence.role, Market.id.label("market_id"), Market.question, Source.kind)
             .select_from(MarketEvidence).join(Evidence).join(Source).join(Market, Market.id == MarketEvidence.market_id))
    if market_id:
        query = query.where(Market.id == market_id)
    if role:
        query = query.where(MarketEvidence.role == role)
    return session.execute(query.order_by(Evidence.observed_at.desc(), Evidence.id, Market.id)
                           .offset(offset).limit(50)).mappings().all()


class Classification(BaseModel):
    role: Role


@router.put("/{identifier}/markets/{market_id}")
def classify(identifier: UUID, market_id: str, change: Classification, session: Session = Depends(get_session)):
    link = session.get(MarketEvidence, (market_id, identifier))
    if link is None:
        raise HTTPException(404, "Evidence association does not exist")
    link.role = change.role
    evidence_signal(session,market_id,session.get(Evidence,identifier),change.role)
    session.commit()
    return {"role": link.role}
