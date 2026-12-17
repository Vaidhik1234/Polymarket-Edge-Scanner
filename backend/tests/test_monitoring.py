import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.main import app
from app.models import Alert, Event, Market, RuleVersion
from app.notifications import deliver, get_state, notify
from app.providers import reserve_x, poll_x, poll_discord

pytestmark=pytest.mark.skipif(os.getenv("RUN_SCHEMA_TESTS")!="1",reason="requires disposable PostgreSQL")
client=TestClient(app)


@pytest.fixture
def market():
    key=str(uuid4())
    with Session(engine()) as db, db.begin():
        stamp=datetime.now(timezone.utc)-timedelta(days=1)
        db.add(Event(id=key,title="Test",slug=key,created_at=stamp))
        db.flush()
        db.add(Market(id=key,event_id=key,question="Test market?",status="active",deadline=stamp+timedelta(days=30)))
        db.flush()
        db.add(RuleVersion(market_id=key,version=1,original_text="Official result",effective_at=stamp,content_hash=key))
    return key


def test_cited_review_signal_history_and_retries(market):
    evidence=client.post("/evidence",json={"url":"https://example.org/"+market,"title":"Result","excerpt":"Result published","markets":{market:"supporting"}}).json()["id"]
    body={"version":1,"expression":{"criteria":[{"key":"a","description":"Result","rule_quote":"Official result","sources":[],"exclusions":[]}],"mode":"all","review_notes":[]},
          "findings":[{"key":"a","status":"Met"}],"citations":{"a":[evidence]}}
    path=f"/rules/{market}/review"
    assert client.post(path,json={**body,"citations":{}}).status_code==422
    for _ in range(2):
        assert client.post(path,json=body).json()["status"]=="Met"
    history=client.get(f"/markets/{market}/timeline").json()
    assert len(history["evaluations"])==1
    signals=[s for s in client.get("/opportunities").json() if s["market_id"]==market]
    assert len(signals)==2
    assert any(s["kind"]=="Reviewed rule evidence" for s in signals)


def test_x_budget_persists_and_evidence_dedupes(monkeypatch,market):
    import json
    from app.providers import now
    with Session(engine()) as db, db.begin():
        state=get_state(db,"x-usage:"+now().date().isoformat())
        state.data={}
    monkeypatch.setenv("X_DAILY_BUDGET_USD","0.2")
    monkeypatch.setenv("X_REQUEST_CEILING_USD","0.1")
    monkeypatch.setenv("X_BEARER_TOKEN","test")
    monkeypatch.setenv("X_WATCHES_JSON",json.dumps([{"query":"from:test","market_ids":[market]}]))
    response=Mock()
    response.json.return_value={"data":[{"id":"123","text":"An update","created_at":"2025-01-01T00:00:00Z"}],"meta":{"newest_id":"123"}}
    with patch("app.providers.httpx.get",return_value=response) as get:
        poll_x();poll_x();poll_x()
        assert get.call_count==2
        assert get.call_args.kwargs["params"]["since_id"]=="123"
    assert len(client.get("/evidence",params={"market_id":market}).json())==1
    assert not reserve_x()


def test_discord_authorized_matching(monkeypatch,market):
    import json
    channel=str(uuid4().int)[:18]
    monkeypatch.setenv("DISCORD_BOT_TOKEN","test")
    monkeypatch.setenv("DISCORD_WATCHES_JSON",json.dumps([{"guild_id":"1","channel_id":channel,"keywords_by_market":{market:["announcement"]}}]))
    response=Mock()
    response.json.return_value=[{"id":"123","content":"Announcement","timestamp":"2025-01-01T00:00:00Z"}]
    with patch("app.providers.httpx.get",return_value=response) as get:
        poll_discord();poll_discord()
        assert get.call_args.kwargs["params"]["after"]=="123"
    assert len(client.get("/clarifications",params={"market_id":market}).json())==1


def test_telegram_retry_and_dedupe(monkeypatch):
    key=str(uuid4())
    monkeypatch.setenv("TELEGRAM_CHAT_ID","test")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN","test")
    with Session(engine()) as db, db.begin():
        state=get_state(db,"telegram")
        state.data={"enabled_at":datetime.now(timezone.utc).isoformat()}
        notify(db,key,"A test alert")
    with patch("app.notifications.httpx.Client") as factory:
        send=factory.return_value.__enter__.return_value.post
        send.return_value.status_code=429
        send.return_value.json.return_value={"parameters":{"retry_after":1}}
        deliver();deliver()
        assert send.call_count==1
        with Session(engine()) as db,db.begin():
            state=get_state(db,"telegram");state.data={"enabled_at":state.data["enabled_at"]}
        send.return_value.status_code=200
        send.return_value.is_success=True
        send.return_value.json.return_value={"ok":True}
        deliver();deliver()
        assert send.call_count==2
    with Session(engine()) as db:
        assert db.scalar(select(Alert.status).where(Alert.dedupe_key=="telegram:"+key))=="delivered"


def test_resolution_feed_threshold(market):
    from app.thresholds import Mapping, observe
    from app.models import RuleVersion
    expr={"mode":"all","review_notes":[],"criteria":[{"key":"rate","description":"Rate exceeded",
          "rule_quote":"Official result","sources":["https://example.org/result"],"exclusions":[],
          "threshold":{"comparison":"gt","value":"2.0","unit":"percent"}}]}
    with Session(engine()) as db,db.begin():
        db.scalar(select(RuleVersion).where(RuleVersion.market_id==market)).expression=expr
    mapping=Mapping(market_id=market,rule_version=1,criterion="rate",url="https://example.org/result",
                    value_pointer="/v",time_pointer="/t",unit="percent",interpretation="event_occurs_when_threshold_met")
    with Session(engine()) as db:
        observe(db,mapping,{"v":"2.00001","t":"2025-01-01T00:00:00Z"})
        observe(db,mapping,{"v":"2.00001","t":"2025-01-01T00:00:00Z"})
    timeline=client.get("/markets/"+market+"/timeline").json()
    assert len(timeline["evaluations"])==1
    assert timeline["evaluations"][0]["state"]=="Met"
    assert len(timeline["evidence"])==1


def test_local_rate_limit(monkeypatch):
    monkeypatch.setenv("AI_CALLS_PER_MINUTE","0")
    response=client.post("/source-matches",json={"excerpt":"public results","url":"https://example.org"})
    assert response.status_code==429
    assert int(response.headers["retry-after"])>0


def test_source_matching_fallback(monkeypatch,market):
    monkeypatch.delenv("LLM_MODEL",raising=False)
    with Session(engine()) as db,db.begin():
        db.get(Market,market).question="Evidence about "+market
    data=client.post("/source-matches",json={"excerpt":market,"url":"https://example.org"}).json()
    assert market in data["market_ids"]
