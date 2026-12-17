import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine
from app.feeds import Feed, entries
from app.main import app
from app.models import Event, Market


def test_atom_matching_and_time():
    config = Feed(url="https://example.org/feed", keywords_by_market={"1":["Acme"], "2":["earnings"], "3":["other"]})
    body = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>ACME earnings</title><link href="https://example.org/a"/><updated>2026-01-01T01:00:00Z</updated><summary>Quarterly results</summary></entry></feed>'
    row, = entries(body, config)
    assert row.markets == {"1":"unreviewed", "2":"unreviewed"}
    assert row.published_at.hour == 1


def test_rss_rejects_entity_declarations():
    with pytest.raises(ValueError):
        list(entries(b'<!DOCTYPE rss><rss/>', Feed(url="https://example.org",keywords_by_market={"1":["a"]})))


@pytest.mark.skipif(os.getenv("RUN_SCHEMA_TESTS") != "1", reason="requires disposable PostgreSQL")
def test_multi_market_ingestion_and_revisions():
    ids = [str(uuid4()),str(uuid4())]
    with Session(engine()) as db, db.begin():
        db.add(Event(id=ids[0], slug=ids[0], title="Test",created_at=datetime.now(timezone.utc)))
        db.flush()
        for key in ids:
            db.add(Market(id=key,event_id=ids[0],question="Question",status="active"))
    client = TestClient(app)
    entry = dict(url="https://example.org/"+ids[0],title="Release",excerpt="Original",
                 markets={ids[0]:"supporting",ids[1]:"contradictory"})
    first = client.post("/evidence", json=entry)
    assert first.status_code == 200
    assert client.post("/evidence",json=entry).json() == first.json()
    revised = client.post("/evidence",json={**entry,"excerpt":"Revised"})
    assert revised.json() != first.json()
    rows = client.get("/evidence",params={"market_id":ids[1],"role":"contradictory"}).json()
    assert [r["payload"]["excerpt"] for r in rows] == ["Revised","Original"]
    assert all(r["published_at"] is None for r in rows)
    path = "/evidence/"+first.json()["id"]+"/markets/"+ids[1]
    assert client.put(path,json={"role":"supporting"}).json() == {"role":"supporting"}
    assert len(client.get("/evidence",params={"market_id":ids[1],"role":"contradictory"}).json()) == 1
