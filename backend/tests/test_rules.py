from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def criterion(key):
    return dict(key=key, description=key, rule_quote=key, sources=[], exclusions=[])


def scenario(mode="at_least", **options):
    expr = dict(criteria=[criterion(c) for c in "abc"], mode=mode, review_notes=[], **options)
    return dict(expression=expr, findings=[])


def run(case):
    response = client.post("/rules/evaluate", json=case)
    assert response.status_code == 200
    return response.json()["status"]


def test_three_conditions_within_inclusive_window():
    case = scenario(count=3, window_days=90)
    case["findings"] = [dict(key=k, status="Met", event_at=d+"T12:00:00Z")
                        for k, d in zip("abc", ["2026-01-01", "2026-02-01", "2026-04-01"])]
    assert run(case) == "Met"
    case["findings"][-1]["event_at"] = "2026-04-01T12:00:01Z"
    assert run(case) == "Not met"


def test_exact_count_unknown_and_excess():
    case = scenario("exactly", count=2)
    case["findings"] = [dict(key=k, status="Met") for k in "ab"]
    assert run(case) == "Insufficient evidence"
    case["findings"].append(dict(key="c", status="Not met"))
    assert run(case) == "Met"
    case["findings"][-1]["status"] = "Met"
    assert run(case) == "Not met"


def test_threshold_uses_unit_and_decimal_boundary():
    case = scenario("any")
    case["expression"]["criteria"][0]["threshold"] = dict(comparison="gt", value="1.000000000000000001", unit="USD")
    case["findings"] = [dict(key=k, status="Not met") for k in "bc"]
    f = dict(key="a", status="Met", unit="USD", value="1.000000000000000001")
    case["findings"].append(f)
    assert run(case) == "Not met"
    f["value"] = "1.000000000000000002"
    assert run(case) == "Met"
    f["unit"] = "EUR"
    assert run(case) == "Insufficient evidence"


def test_uncertain_clause_and_duplicate_findings():
    case = scenario("any", deadline="2026-01-02T00:00:00Z")
    case["findings"] = [dict(key=k, status="Met", event_at="2026-01-03T00:00:00Z") for k in "abc"]
    assert run(case) == "Not met"
    case["expression"]["review_notes"] = ["Deadline timezone is uncertain"]
    assert run(case) == "Ambiguous"
    case["findings"].append(case["findings"][0])
    assert client.post("/rules/evaluate", json=case).status_code == 422


def test_extraction_cache_and_grounding(monkeypatch):
    import os
    from datetime import datetime, timezone
    from uuid import uuid4
    from unittest.mock import Mock
    import pytest
    from sqlalchemy.orm import Session
    from app.database import engine
    from app.models import Event, Market, RuleVersion

    if os.getenv("RUN_SCHEMA_TESTS") != "1":
        pytest.skip("requires disposable PostgreSQL")
    market_id = str(uuid4())
    now = datetime.now(timezone.utc)
    with Session(engine()) as db, db.begin():
        db.add(Event(id=market_id, title="Test", slug=market_id, created_at=now))
        db.flush()
        db.add(Market(id=market_id, event_id=market_id, condition_id=market_id, question="Question", status="active"))
        db.flush()
        db.add(RuleVersion(market_id=market_id, version=1, original_text="a b c", effective_at=now, content_hash="test"))
    monkeypatch.setenv("LLM_MODEL", "test")
    monkeypatch.setenv("LLM_BASE_URL", "http://provider.invalid")
    expr = scenario("all")["expression"]
    import json
    post = Mock()
    monkeypatch.setattr("app.rules.httpx.post", post)
    def reply():
        post.return_value.json.return_value = {"choices": [{"message": {"content": json.dumps(expr)}}]}
    expr["criteria"][0]["rule_quote"] = "invented"
    reply()
    path = "/rules/" + market_id + "/extract"
    assert client.post(path).status_code == 502
    expr["criteria"][0]["rule_quote"] = "a"
    reply()
    assert client.post(path).status_code == 200
    assert client.post(path).status_code == 200
    assert post.call_count == 2
    assert client.get("/rules/"+market_id).json()["original"] == "a b c"


def test_nested_and_or_share_the_same_window():
    case=scenario("all",window_days=3)
    case["expression"]["group"]={"mode":"all","members":["a",{"mode":"any","members":["b","c"]}]}
    case["findings"]=[{"key":"a","status":"Met","event_at":"2026-01-01T00:00:00Z"},
                      {"key":"b","status":"Met","event_at":"2026-01-07T00:00:00Z"},{"key":"c","status":"Not met"}]
    assert run(case)=="Not met"
    case["findings"][1]["event_at"]="2026-01-04T00:00:00Z"
    assert run(case)=="Met"
