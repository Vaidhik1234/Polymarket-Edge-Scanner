"""Read-only clients for Gamma, CLOB and historical market data."""
import json
import time
from decimal import Decimal
from datetime import datetime
from typing import Optional

import httpx
from pydantic import BaseModel, Field, field_validator

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
DATA = "https://data-api.polymarket.com"


class MarketRecord(BaseModel):
    id: str
    question: str
    conditionId: Optional[str] = None
    active: bool
    closed: bool
    createdAt: Optional[datetime] = None
    closedTime: Optional[datetime] = None
    umaResolutionStatus: Optional[str] = None
    startDate: Optional[datetime] = None
    endDate: Optional[datetime] = None
    volume: Optional[Decimal] = None
    liquidity: Optional[Decimal] = None
    description: Optional[str] = None
    outcomes: list[str]
    clobTokenIds: list[str] = Field(default_factory=list)
    outcomePrices: list[Decimal] = Field(default_factory=list)

    @field_validator("closedTime", mode="before")
    @classmethod
    def normalize_close_time(cls,value):
        if isinstance(value,str):
            if not value.strip():
                return None
            if value.endswith("+00"):
                return value+":00"
        return value

    @field_validator("outcomes", "clobTokenIds", "outcomePrices", mode="before")
    @classmethod
    def parse_list(cls, value):
        return json.loads(value, parse_float=Decimal) if isinstance(value, str) else value


class EventRecord(BaseModel):
    id: str
    slug: str
    title: str
    createdAt: datetime
    markets: list[MarketRecord]


class Level(BaseModel):
    price: Decimal = Field(ge=0, le=1)
    size: Decimal = Field(ge=0)


class Book(BaseModel):
    asset_id: str
    timestamp: int
    bids: list[Level]
    asks: list[Level]

    @property
    def best_bid(self):
        return max((level.price for level in self.bids), default=None)

    @property
    def best_ask(self):
        return min((level.price for level in self.asks), default=None)


class HistoryPoint(BaseModel):
    timestamp: int
    price: Decimal = Field(ge=0, le=1)


class Pagination(BaseModel):
    next_cursor: Optional[str]


class HistoryPage(BaseModel):
    data: list[HistoryPoint]
    pagination: Pagination


def fetch(client, url, params):
    for attempt in range(3):
        try:
            response = client.get(url, params=params, timeout=15)
            response.raise_for_status()
            return json.loads(response.content, parse_float=Decimal)
        except httpx.HTTPStatusError as error:
            if error.response.status_code not in (429, 502, 503, 504) or attempt == 2:
                raise
        except httpx.TransportError:
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def active_events(client: httpx.Client, offset=0, limit=50):
    rows = fetch(client, GAMMA + "/events", {"active": "true", "closed": "false", "offset": offset, "limit": limit})
    return [EventRecord.model_validate(row) for row in rows]


def order_book(client: httpx.Client, token_id: str):
    book = Book.model_validate(fetch(client, CLOB + "/book", {"token_id": token_id}))
    if book.asset_id != token_id:
        raise ValueError("Order book response refers to another outcome")
    return book


def weekly_history(client: httpx.Client, token_id: str):
    params = {"token_id": token_id, "interval": "1w"}
    seen = set()
    while True:
        page = HistoryPage.model_validate(fetch(client, DATA + "/v2/prices-history", params))
        yield from page.data
        cursor = page.pagination.next_cursor
        if cursor is None:
            return
        if cursor in seen:
            raise ValueError("Repeated history cursor")
        seen.add(cursor)
        params = {"cursor": cursor}
