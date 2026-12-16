import json
from unittest.mock import patch

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_missing_route_is_logged_without_query():
    with patch("app.main.logger.info") as log:
        assert client.get("/missing?token=secret").status_code == 404
    record = json.loads(log.call_args.args[0])
    assert record["status"] == 404
    assert record["path"] == "/missing"
    assert "secret" not in str(record)
