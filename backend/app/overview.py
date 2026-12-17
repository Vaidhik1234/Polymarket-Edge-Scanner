from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Event, Market, MarketSnapshot, ScanCheckpoint

router = APIRouter()


@router.get("/overview")
def overview(session: Session = Depends(get_session)):
    newest = (select(MarketSnapshot).distinct(MarketSnapshot.market_id)
              .order_by(MarketSnapshot.market_id, MarketSnapshot.observed_at.desc(), MarketSnapshot.id.desc())
              .subquery())
    base = (select(Market.id, Market.question, Event.title.label("event"), Market.deadline,
                   newest.c.volume_usd, newest.c.liquidity_usd)
            .join(Event).outerjoin(newest, newest.c.market_id == Market.id)
            .where(Market.status == "active"))
    volume = session.execute(base.where(newest.c.volume_usd.is_not(None))
                             .order_by(newest.c.volume_usd.desc(), Market.id).limit(6)).mappings().all()
    deadlines = session.execute(base.where(Market.deadline >= func.now())
                                .order_by(Market.deadline, Market.id).limit(6)).mappings().all()
    checkpoint = session.get(ScanCheckpoint, "active_events")
    return {"markets": session.scalar(select(func.count()).select_from(Market)),
            "events": session.scalar(select(func.count()).select_from(Event)),
            "active": session.scalar(select(func.count()).select_from(Market).where(Market.status == "active")),
            "last_scan": checkpoint.updated_at if checkpoint else None,
            "volume": volume, "deadlines": deadlines}
