from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
address = "0x" + "1" * 40
path = "/wallets/" + address


def page(rows):
    return {"data": rows, "pagination": {"next_cursor": None}}


def position(**fields):
    return dict({"proxy_wallet": address, "condition_id": "condition", "event_id": "7", "token_id": "1",
                 "title": "Market", "outcome": "Yes", "status": "OPEN", "current_size": "10"}, **fields)


def test_missing_profit_is_unknown():
    with patch("app.wallets.fetch", return_value=page([position()])):
        assert client.get(path).json()["page_totals"]["total_pnl"] is None


def test_redemption_is_activity_only():
    with patch("app.wallets.fetch", return_value=page([dict(proxy_wallet=address, timestamp=1, type="REDEEM", usdc_size="100")])):
        data = client.get(path, params={"view": "activity"}).json()
    assert data["page_totals"] == {}
    assert data["rows"][0]["usdc_size"] == "100"


def test_event_totals_across_open_closed():
    with patch("app.wallets.fetch", side_effect=[page([position(total_pnl="2.000000000000000001")]),
                                                page([position(token_id="2", total_pnl="-1.75")])]):
        result = client.get(path + "/events/7").json()
    assert result["estimated_pnl"] == "0.250000000000000001"
    assert result["complete"]


def test_reject_wrong_wallet():
    with patch("app.wallets.fetch", return_value=page([position(proxy_wallet="0x"+"2"*40)])):
        assert client.get(path).status_code == 502


def test_watch_monitor_deduplicates_activity():
    from datetime import datetime, timedelta, timezone
    import os
    from uuid import uuid4
    import pytest
    from app.wallet_watch import poll_wallet
    if os.getenv("RUN_SCHEMA_TESTS") != "1":
        pytest.skip("requires disposable PostgreSQL")
    wallet = "0x00000000" + uuid4().hex
    assert client.put("/wallet-watches/"+wallet).json()["watched"]
    row = dict(proxy_wallet=wallet, timestamp=int((datetime.now(timezone.utc)+timedelta(seconds=1)).timestamp()),
               type="TRADE", side="SELL", size="1.0", transaction_hash="test")
    with patch("app.wallet_watch.fetch", return_value=page([row])):
        poll_wallet(None, wallet)
        poll_wallet(None, wallet)
    alerts = client.get("/wallet-watches/activity").json()
    assert sum(a["wallet_address"] == wallet for a in alerts) == 1
    assert not client.delete("/wallet-watches/"+wallet).json()["watched"]
