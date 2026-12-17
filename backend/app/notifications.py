import os
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import engine, get_session
from app.models import Alert, MonitorState

router = APIRouter()


def now():
    return datetime.now(timezone.utc)


def get_state(db, key, initial=None):
    db.execute(insert(MonitorState).values(key=key, data=initial or {}, updated_at=now()).on_conflict_do_nothing())
    return db.scalar(select(MonitorState).where(MonitorState.key == key).with_for_update())


def notify(db, key, message, **links):
    stamp = now()
    db.execute(insert(Alert).values(dedupe_key=key, message=message[:4000], channel="in_app",
                                    status="delivered", created_at=stamp, sent_at=stamp, **links)
               .on_conflict_do_nothing(index_elements=[Alert.dedupe_key]))


@router.get("/notifications")
def history(offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    return session.execute(select(Alert.id, Alert.channel, Alert.status, Alert.message, Alert.created_at,
                                  Alert.sent_at, Alert.dedupe_key).order_by(Alert.created_at.desc(), Alert.id)
                           .offset(offset).limit(50)).mappings().all()


def deliver():
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return
    with Session(engine()) as db, db.begin():
        state = get_state(db, "telegram", {"enabled_at": now().isoformat()})
        start = datetime.fromisoformat(state.data["enabled_at"])
        if state.data.get("retry_at") and datetime.fromisoformat(state.data["retry_at"]) > now():
            return
        sent = select(Alert.dedupe_key).where(Alert.channel == "telegram")
        pending = db.scalars(select(Alert).where(Alert.channel == "in_app", Alert.created_at >= start,
                             ~("telegram:" + Alert.dedupe_key).in_(sent)).order_by(Alert.created_at).limit(1)).first()
        if pending is None:
            return
        message = pending.message or pending.dedupe_key
        # Commit the reservation before crossing the network boundary. A crash leaves a visible
        # unconfirmed delivery; automatically replaying it could send a duplicate.
        delivery = Alert(dedupe_key="telegram:"+pending.dedupe_key, channel="telegram", status="unconfirmed",
                         message=message, created_at=now())
        db.add(delivery)
        db.flush()
        delivery_id = delivery.id

    try:
        with httpx.Client(timeout=10) as client:
            response = client.post(f"https://api.telegram.org/bot{token}/sendMessage",
                                   json={"chat_id": chat, "text": message[:4000]})
        with Session(engine()) as db, db.begin():
            state = get_state(db, "telegram")
            delivery = db.get(Alert, delivery_id)
            if response.status_code == 429:
                delay = max(int(response.json().get("parameters", {}).get("retry_after", 60)), 1)
                state.data = {**state.data, "retry_at": (now()+timedelta(seconds=delay)).isoformat()}
                db.delete(delivery)
            elif response.is_success and response.json().get("ok"):
                delivery.status = "delivered"
                delivery.sent_at = now()
            else:
                delivery.status = "failed"
    except (httpx.HTTPError, ValueError):
        return


@router.get("/settings")
def settings(session: Session = Depends(get_session)):
    state = session.get(MonitorState, "worker-config")
    usage = session.get(MonitorState,"x-usage:"+now().date().isoformat())
    return {"llm":bool(os.getenv("LLM_BASE_URL") and os.getenv("LLM_MODEL")),
            "worker":state.data if state else {}, "last_start":state.updated_at if state else None,
            "x_usage":usage.data if usage else {"requests":0,"reserved_usd":"0"}}


@router.get("/updates")
async def updates():
    import asyncio
    from fastapi.responses import StreamingResponse
    async def stream():
        last = None
        while True:
            def newest():
                with Session(engine()) as db:
                    return db.scalar(select(Alert.id).order_by(Alert.created_at.desc(),Alert.id).limit(1))
            current = str(await asyncio.to_thread(newest))
            if current != last:
                yield f"data: {current}\n\n"
                last = current
            else:
                yield ": heartbeat\n\n"
            await asyncio.sleep(10)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})
