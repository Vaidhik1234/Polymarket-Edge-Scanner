from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Event, Market, MarketSnapshot, Outcome, RuleVersion

router = APIRouter(prefix="/markets")


@router.get("")
def browse(q: str = Query("", max_length=200), status: Optional[Literal["active", "closed", "inactive"]] = None,
           sort: Literal["question", "deadline"] = "question", offset: int = Query(0, ge=0),
           session: Session = Depends(get_session)):
    query = select(Market.id, Market.question, Market.status, Market.deadline, Event.title.label("event")).join(Event)
    if q.strip():
        query = query.where(Market.question.icontains(q.strip(), autoescape=True))
    if status:
        query = query.where(Market.status == status)
    column = Market.deadline if sort == "deadline" else Market.question
    rows = session.execute(query.order_by(column.asc().nulls_last(), Market.id).offset(offset).limit(51)).mappings().all()
    return {"items": [dict(row) for row in rows[:50]], "has_more": len(rows) > 50}


@router.get("/{market_id}")
def detail(market_id: str, session: Session = Depends(get_session)):
    market = session.get(Market, market_id)
    if market is None:
        raise HTTPException(404, "Market has not been collected")
    outcomes = session.scalars(select(Outcome).where(Outcome.market_id == market_id)).all()
    snapshot = session.scalar(select(MarketSnapshot).where(MarketSnapshot.market_id == market_id)
                              .order_by(MarketSnapshot.observed_at.desc()).limit(1))
    rules = session.scalar(select(RuleVersion).where(RuleVersion.market_id == market_id)
                           .order_by(RuleVersion.version.desc()).limit(1))
    return {"id": market.id, "question": market.question, "status": market.status, "deadline": market.deadline,
            "created_at":market.created_at, "resolved_at":market.resolved_at,
            "rules": rules.original_text if rules else None,
            "related": [dict(row) for row in session.execute(select(Market.id, Market.question)
                        .where(Market.event_id == market.event_id, Market.id != market_id)
                        .order_by(Market.question)).mappings()],
            "outcomes": [{"label": o.label, "token_id": o.token_id} for o in outcomes],
            "volume": str(snapshot.volume_usd) if snapshot and snapshot.volume_usd is not None else None,
            "liquidity": str(snapshot.liquidity_usd) if snapshot and snapshot.liquidity_usd is not None else None}


@router.get("/{market_id}/quotes/{token_id}")
def quotes(market_id: str, token_id: str, session: Session = Depends(get_session)):
    import httpx
    from app.polymarket import order_book, weekly_history

    outcome = session.get(Outcome, token_id)
    if outcome is None or outcome.market_id != market_id:
        raise HTTPException(404, "Unknown outcome")
    result = {"book": None, "history": None}
    with httpx.Client() as client:
        try:
            book = order_book(client, token_id)
            bid, ask = book.best_bid, book.best_ask
            result["book"] = {
                "timestamp": book.timestamp, "bid": bid, "ask": ask,
                "spread": ask - bid if bid is not None and ask is not None else None,
                "bid_depth": sum(level.price * level.size for level in book.bids),
                "ask_depth": sum(level.price * level.size for level in book.asks),
            }
        except (httpx.HTTPError, ValueError):
            pass
        try:
            result["history"] = list(weekly_history(client, token_id))
        except (httpx.HTTPError, ValueError):
            pass
    return result


@router.get("/{market_id}/timeline")
def market_timeline(market_id:str,session:Session=Depends(get_session)):
    from app.models import Clarification, MarketEvidence, Evidence, WalletActivity, Evaluation, Condition
    clarification=session.execute(select(Clarification.text,Clarification.source_url,Clarification.published_at)
                                  .where(Clarification.market_id==market_id).order_by(Clarification.published_at.desc()).limit(15))
    evidence=session.execute(select(Evidence.payload,Evidence.url,MarketEvidence.role)
                             .join(MarketEvidence).where(MarketEvidence.market_id==market_id).order_by(Evidence.observed_at.desc()).limit(15))
    conditions=session.execute(select(Condition.description,Evaluation.state,Evaluation.evaluated_at).join(Evaluation)
                               .join(RuleVersion,Condition.rule_version_id==RuleVersion.id).where(RuleVersion.market_id==market_id)
                               .order_by(Evaluation.evaluated_at.desc()).limit(15))
    activity=session.execute(select(WalletActivity.wallet_address,WalletActivity.kind,WalletActivity.side,WalletActivity.occurred_at)
                             .where(WalletActivity.market_id==market_id).order_by(WalletActivity.occurred_at.desc()).limit(15))
    return {"clarifications":clarification.mappings().all(),"evidence":evidence.mappings().all(),
            "evaluations":conditions.mappings().all(),"wallet_activity":activity.mappings().all()}
