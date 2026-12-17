import hashlib
import json
import logging
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.signals import signal
from app.models import Market
from app.database import engine, get_session
from app.models import Alert, Wallet, WalletActivity
from app.polymarket import DATA, fetch
from app.wallets import ADDRESS, Activity

router = APIRouter(prefix="/wallet-watches")
logger = logging.getLogger(__name__)


@router.get("")
def watches(session: Session = Depends(get_session)):
    return session.scalars(select(Wallet.address).where(Wallet.is_watched).order_by(Wallet.address)).all()


@router.put("/{address}")
def watch(address: str, session: Session = Depends(get_session)):
    if not ADDRESS.fullmatch(address):
        raise HTTPException(422, "Invalid public wallet address")
    now = datetime.now(timezone.utc)
    stmt = insert(Wallet).values(address=address.lower(), is_watched=True, tracked_since=now)
    session.execute(stmt.on_conflict_do_update(index_elements=[Wallet.address], where=Wallet.is_watched.is_(False),
                                               set_={"is_watched": True, "tracked_since": now}))
    session.commit()
    return {"watched": True}


@router.delete("/{address}")
def unwatch(address: str, session: Session = Depends(get_session)):
    wallet = session.get(Wallet, address.lower())
    if wallet:
        wallet.is_watched = False
        session.commit()
    return {"watched": False}


@router.get("/activity")
def recent(session: Session = Depends(get_session)):
    return session.execute(select(WalletActivity.wallet_address, WalletActivity.kind, WalletActivity.side,
                                  WalletActivity.occurred_at, WalletActivity.tx_hash)
                           .join(Alert, Alert.wallet_activity_id == WalletActivity.id)
                           .where(Alert.channel == "in_app").order_by(Alert.created_at.desc()).limit(50)).mappings().all()


def poll_wallet(client, address):
    with Session(engine()) as session, session.begin():
        wallet = session.scalar(select(Wallet).where(Wallet.address == address, Wallet.is_watched).with_for_update())
        if not wallet:
            return
        params = {"user": address, "limit": 100}
        seen = set()
        while True:
            page = fetch(client, DATA + "/v2/activity", params)
            reached_start = False
            for raw in page["data"]:
                row = Activity.model_validate(raw)
                if row.proxy_wallet.lower() != address:
                    raise ValueError("Unexpected wallet in activity")
                when = datetime.fromtimestamp(row.timestamp, tz=timezone.utc)
                if when < wallet.tracked_since:
                    reached_start = True
                    continue
                identity = [address, row.timestamp, row.transaction_hash, raw.get("token_id"), raw.get("condition_id"),
                            row.type, row.side, row.size, row.usdc_size, row.price, raw.get("log_index")]
                key = hashlib.sha256(json.dumps(identity, default=str).encode()).hexdigest()
                stmt = insert(WalletActivity).values(id=key, wallet_address=address, kind=row.type, side=row.side,
                                                    occurred_at=when, tx_hash=row.transaction_hash)
                inserted = session.scalar(stmt.on_conflict_do_nothing().returning(WalletActivity.id))
                if inserted:
                    condition_id = raw.get("condition_id")
                    market = session.scalar(select(Market).where(Market.condition_id == condition_id)) if condition_id else None
                    if market:
                        session.get(WalletActivity,key).market_id = market.id
                        signal(session, market.id, key, "Watched wallet activity",
                               f"Watched wallet {address} recorded {row.side or row.type}.",
                               risk="Wallet activity can reflect hedging or inventory management.")
                    now = datetime.now(timezone.utc)
                    session.add(Alert(message=f"Watched wallet {address}: {row.side or row.type} {row.size or 0} · {row.title or row.transaction_hash}", wallet_activity_id=key, channel="in_app", created_at=now, sent_at=now,
                                      dedupe_key="wallet:"+key, status="delivered"))
                else:
                    reached_start = True
            cursor = page["pagination"]["next_cursor"]
            if reached_start or not cursor:
                return
            if cursor in seen:
                raise ValueError("Repeated activity cursor")
            seen.add(cursor)
            params["cursor"] = cursor


def poll():
    with Session(engine()) as session:
        addresses = watches(session)
    with httpx.Client() as client:
        for address in addresses:
            try:
                poll_wallet(client, address)
            except (httpx.HTTPError, KeyError, ValueError):
                logger.warning("Could not refresh watched wallet %s", address)
                from app.notifications import notify
                with Session(engine()) as db, db.begin():
                    stamp=datetime.now(timezone.utc)
                    notify(db,f"failure:wallet:{address}:{stamp:%Y-%m-%d-%H}",f"Could not refresh watched wallet {address}.")
