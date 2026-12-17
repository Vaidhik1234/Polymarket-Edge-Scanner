"""Public wallet snapshots from Polymarket Data API v2."""
import re
from decimal import Decimal
from typing import Literal, Optional

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.polymarket import DATA, GAMMA, fetch

router = APIRouter(prefix="/wallets")
ADDRESS = re.compile(r"0x[0-9a-fA-F]{40}")


class Position(BaseModel):
    proxy_wallet: str
    token_id: str
    condition_id: str
    title: str
    outcome: str
    status: str
    event_title: Optional[str] = None
    event_id: Optional[str] = None
    current_size: Decimal
    avg_price: Optional[Decimal] = None
    total_cost_usdc: Optional[Decimal] = None
    entry_fees_usdc: Optional[Decimal] = None
    realized_pnl: Optional[Decimal] = None
    unrealized_pnl: Optional[Decimal] = None
    total_pnl: Optional[Decimal] = None
    percent_pnl: Optional[Decimal] = None
    percent_realized_pnl: Optional[Decimal] = None


class Activity(BaseModel):
    proxy_wallet: str
    timestamp: int
    type: str
    side: Optional[str] = None
    size: Optional[Decimal] = None
    price: Optional[Decimal] = None
    usdc_size: Optional[Decimal] = None
    transaction_hash: Optional[str] = None
    title: Optional[str] = None
    outcome: Optional[str] = None


def resolve(client, account):
    if ADDRESS.fullmatch(account):
        return account.lower()
    handle = account.removeprefix("@")
    if not re.fullmatch(r"[\w.-]{1,80}", handle):
        raise HTTPException(422, "Enter a public wallet address or profile handle")
    response = fetch(client, GAMMA + "/public-search", {"q": handle, "search_profiles": "true", "limit_per_type": 10})
    addresses = {p["proxyWallet"].lower() for p in response.get("profiles", [])
                 if ADDRESS.fullmatch(p.get("proxyWallet") or "") and
                 handle.casefold() in {(p.get(k) or "").casefold() for k in ("name", "pseudonym")}}
    if len(addresses) != 1:
        raise HTTPException(404, "Could not uniquely match this handle. Use the profile wallet address.")
    return addresses.pop()


@router.get("/{account}")
def portfolio(account: str, view: Literal["open", "closed", "activity"] = "open",
              cursor: Optional[str] = Query(None, max_length=4096)):
    try:
        with httpx.Client() as client:
            address = resolve(client, account)
            params = {"user": address, "limit": 50}
            if view != "activity":
                params["status"] = view
            if cursor:
                params["cursor"] = cursor
            endpoint = "activity" if view == "activity" else "positions"
            payload = fetch(client, DATA + "/v2/" + endpoint, params)
        model = Activity if view == "activity" else Position
        rows = [model.model_validate(row) for row in payload["data"]]
        if any(row.proxy_wallet.lower() != address for row in rows):
            raise ValueError("Mismatched wallet")
        cursor = payload["pagination"]["next_cursor"]
        totals = {}
        if view != "activity":
            for field in ("realized_pnl", "unrealized_pnl", "total_pnl"):
                values = [getattr(row, field) for row in rows]
                totals[field] = str(sum(values, Decimal(0))) if all(v is not None for v in values) else None
        return {"address": address, "view": view, "rows": [r.model_dump(mode="json") for r in rows],
                "page_totals": totals, "next_cursor": cursor}
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(502, "Polymarket wallet data is currently unavailable")


@router.get("/{account}/events/{event_id}")
def event_report(account: str, event_id: str):
    """Aggregate distinct outcome positions across both views of one event."""
    if not event_id.isascii() or not event_id.isdigit():
        raise HTTPException(422, "Enter a numeric event ID")
    positions = {}
    complete = True
    try:
        with httpx.Client() as client:
            address = resolve(client, account)
            for status in ("open", "closed"):
                params = {"user": address, "event_id": event_id, "status": status, "limit": 100}
                seen = set()
                for _ in range(10):
                    page = fetch(client, DATA + "/v2/positions", params)
                    for item in page["data"]:
                        row = Position.model_validate(item)
                        if row.proxy_wallet.lower() != address or row.event_id != event_id:
                            raise ValueError("Unexpected wallet or event")
                        previous = positions.get(row.token_id)
                        if previous and previous != row:
                            complete = False
                        positions[row.token_id] = row
                    cursor = page["pagination"]["next_cursor"]
                    if not cursor:
                        break
                    if cursor in seen:
                        raise ValueError("Repeated position cursor")
                    seen.add(cursor)
                    params["cursor"] = cursor
                else:
                    complete = False
        rows = list(positions.values())
        values = [row.total_pnl for row in rows]
        total = sum(values, Decimal(0)) if all(v is not None for v in values) else None
        return {"event_id": event_id, "title": rows[0].event_title if rows else None,
                "covered_positions": len(rows), "complete": complete, "estimated_pnl": str(total) if total is not None else None}
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(502, "Polymarket event positions are currently unavailable")
