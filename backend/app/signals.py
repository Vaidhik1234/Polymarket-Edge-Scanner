"""Persist review candidates with their source and observation-time context."""
from datetime import timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import engine, get_session
from app.models import (Clarification, Evidence, Market, MarketEvidence, MarketSnapshot, Opportunity,
                        Outcome, QuoteSnapshot, RuleVersion, WalletActivity)
from app.notifications import notify, now

router = APIRouter()


def signal(db, market_id, key, kind, reasoning, *, token=None, sources=None, risk=None, evidence_id=None):
    market = db.get(Market, market_id)
    if market is None or market.status != "active" or (market.deadline and market.deadline < now()):
        return
    rule = db.scalar(select(RuleVersion).where(RuleVersion.market_id==market_id).order_by(RuleVersion.version.desc()).limit(1))
    if not rule:
        return
    snapshot = db.scalar(select(MarketSnapshot).where(MarketSnapshot.market_id==market_id)
                         .order_by(MarketSnapshot.observed_at.desc()).limit(1))
    key = f"{kind}:{market_id}:{key}"
    details = {"sources":sources or [], "risk":risk or "Review the full resolution criteria, counterevidence and available depth.",
               "liquidity":str(snapshot.liquidity_usd) if snapshot and snapshot.liquidity_usd is not None else None,
               "evidence_id":str(evidence_id) if evidence_id else None}
    ident = db.scalar(insert(Opportunity).values(signal_key=key, market_id=market_id, token_id=token,
                      rule_version_id=rule.id, kind=kind, status="review",reasoning=reasoning,
                      details=details,detected_at=now()).on_conflict_do_nothing(index_elements=[Opportunity.signal_key])
                      .returning(Opportunity.id))
    if ident:
        notify(db,"signal:"+key,f"{market.question} · {kind}: {reasoning}",opportunity_id=ident)


def evidence_signal(db, market_id, evidence, role):
    prefix=f"Reviewed evidence:{market_id}:{evidence.id}:"
    db.execute(update(Opportunity).where(Opportunity.signal_key.startswith(prefix),
               Opportunity.signal_key!=prefix+role).values(status="superseded"))
    if role == "unreviewed":
        return
    db.execute(update(Opportunity).where(Opportunity.signal_key==prefix+role).values(status="review"))
    signal(db,market_id,str(evidence.id)+":"+role,"Reviewed evidence",
           f"Source classified as {role}: {evidence.payload['title']}",sources=[evidence.url],evidence_id=evidence.id,
           risk="The classification concerns this source. Other required conditions, exceptions or later evidence may change resolution.")


def price_snapshot(db, market_id, token, price, stamp):
    previous = db.scalar(select(QuoteSnapshot).where(QuoteSnapshot.token_id==token)
                         .order_by(QuoteSnapshot.observed_at.desc()).limit(1))
    if previous and previous.last_price == price:
        return
    db.add(QuoteSnapshot(token_id=token,last_price=price,observed_at=stamp))
    if previous and previous.last_price is not None and abs(previous.last_price-price)>=Decimal("0.10"):
        signal(db,market_id,stamp.isoformat()+token,"Price movement",
               f"Reported outcome price moved from {previous.last_price.normalize()} to {price.normalize()}.",
               token=token,risk="A reported price change can reflect thin liquidity or new information. Check the current ask and depth.")


def deadlines():
    stamp=now()
    with Session(engine()) as db, db.begin():
        markets=db.scalars(select(Market).where(Market.status=="active",Market.deadline.between(stamp,stamp+timedelta(days=1)))).all()
        for market in markets:
            signal(db,market.id,market.deadline.isoformat(),"Upcoming deadline",
                   "The recorded deadline falls within the next 24 hours.",
                   risk="Deadline and settlement can differ. Review the rule timezone and official source.")


@router.get("/opportunities")
def list_signals(offset:int=Query(0,ge=0),session:Session=Depends(get_session)):
    rows=session.execute(select(Opportunity,Market.question,RuleVersion.original_text,Outcome.label)
                         .join(Market,Market.id==Opportunity.market_id).join(RuleVersion,RuleVersion.id==Opportunity.rule_version_id)
                         .outerjoin(Outcome,Outcome.token_id==Opportunity.token_id)
                         .where(Opportunity.status=="review").order_by(Opportunity.detected_at.desc(),Opportunity.id).offset(offset).limit(50))
    result=[]
    for row,question,criteria,label in rows:
        details=row.details or {}
        result.append({"id":row.id,"market_id":row.market_id,"question":question,"criteria":criteria,"outcome":label,
                       "kind":row.kind,"detected_at":row.detected_at,"reasoning":row.reasoning,"details":details,
                       "confidence":"Requires review","status":row.status})
    return result


@router.get("/opportunities/{market_id}/books")
def current_books(market_id: str, session: Session = Depends(get_session)):
    import httpx
    from app.polymarket import order_book
    outlets = session.scalars(select(Outcome).where(Outcome.market_id==market_id)).all()
    rows = []
    with httpx.Client() as client:
        for outcome in outlets:
            result = {"outcome":outcome.label, "ask":None,"spread":None,"timestamp":None}
            try:
                book = order_book(client,outcome.token_id)
                if book.best_ask is not None:
                    result["ask"] = str(book.best_ask)
                    if book.best_bid is not None:
                        result["spread"] = str(book.best_ask-book.best_bid)
                result["timestamp"] = book.timestamp
            except (httpx.HTTPError,ValueError):
                pass
            rows.append(result)
    return rows


def related_prices():
    """Compare operator-reviewed implications: a YES on the narrower market implies a YES on the broader."""
    import json
    import os
    import httpx
    from app.polymarket import order_book
    pairs=json.loads(os.getenv("RELATED_MARKET_PAIRS_JSON") or "[]")
    with httpx.Client() as client:
        for pair in pairs:
            with Session(engine()) as db, db.begin():
                narrow, broad = pair["narrow_market_id"],pair["broad_market_id"]
                if narrow==broad:
                    continue
                legs=[]
                for market_id in (narrow,broad):
                    token=db.scalar(select(Outcome).where(Outcome.market_id==market_id,Outcome.label.ilike("yes")))
                    market=db.get(Market,market_id)
                    if not token or not market or market.status!="active" or (market.deadline and market.deadline<=now()):
                        break
                    legs.append((token,order_book(client,token.token_id)))
                if len(legs)!=2:
                    continue
                bid,ask=legs[0][1].best_bid,legs[1][1].best_ask
                if bid is None or ask is None or bid<=ask:
                    continue
                if any(abs(now().timestamp()-book.timestamp/1000)>120 for _,book in legs):
                    continue
                signal(db,broad,f"{narrow}:{now():%Y-%m-%d-%H}","Related-market pricing",
                       f"The configured narrower market ({narrow}) has YES bid {bid}; the broader market has YES ask {ask}.",
                       token=legs[1][0].token_id,risk="The implication is operator-supplied. Fees, depth, rule differences and execution timing can remove the observed gap.")
