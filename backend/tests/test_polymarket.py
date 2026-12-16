from decimal import Decimal

import httpx
import pytest

from app.polymarket import Book, weekly_history


def test_unordered_book():
    book = Book(asset_id="1", timestamp=123, bids=[{"price": "0.15", "size": "2"}, {"price": "0.25", "size": "1"}],
                asks=[{"price": "0.55", "size": "1"}, {"price": "0.35", "size": "2"}])
    assert book.best_bid == Decimal("0.25")
    assert book.best_ask == Decimal("0.35")


def test_history_follows_cursor():
    def handle(request):
        cursor = None if "cursor" in request.url.params else "next"
        return httpx.Response(200, json={"data": [{"timestamp": 2 if cursor is None else 1, "price": 0.15}],
                                         "pagination": {"next_cursor": cursor}})
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        assert [point.timestamp for point in weekly_history(client, "1")] == [1, 2]


def test_repeated_cursor():
    def handle(request):
        return httpx.Response(200, json={"data": [], "pagination": {"next_cursor": "same"}})
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        with pytest.raises(ValueError, match="Repeated"):
            list(weekly_history(client, "1"))
