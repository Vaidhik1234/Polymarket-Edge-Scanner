import os
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.main import app
from app.models import Alert, Clarification, Event, Market


@pytest.mark.skipif(os.getenv("RUN_SCHEMA_TESTS") != "1", reason="requires disposable PostgreSQL")
def test_manual_multi_market_ingestion():
    ids = [str(uuid4()), str(uuid4())]
    with Session(engine()) as db, db.begin():
        db.add(Event(id=ids[0], slug=ids[0], title="Test", created_at=datetime.now(timezone.utc)))
        db.flush()
        for key in ids:
            db.add(Market(id=key, event_id=ids[0], condition_id=key, question="Question", status="active"))
    client = TestClient(app)
    item = dict(source_url="https://discord.com/channels/1/2/3", market_ids=ids, text="Clarification",
                published_at="2026-01-01T00:00:00Z")
    assert client.post("/clarifications", json=item).json()["created"] == 2
    assert client.post("/clarifications", json=item).json()["created"] == 0
    assert client.post("/clarifications", json={**item, "text": "Edited"}).status_code == 409
    assert len(client.get("/clarifications", params={"market_id": ids[0]}).json()) == 1
    assert client.post("/clarifications", json={**item, "market_ids": ["missing"]}).status_code == 422
    with Session(engine()) as db:
        alerts = db.scalars(select(Alert).join(Clarification).where(Clarification.market_id.in_(ids))).all()
        assert len(alerts) == 2
