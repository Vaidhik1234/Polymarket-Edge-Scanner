"""Optional read-only integrations configured by the deployment owner."""
import hashlib
import json
import os
from decimal import Decimal

import httpx
from sqlalchemy.orm import Session

from app.clarifications import Submission as ClarificationInput, record
from app.database import engine
from app.evidence import Submission as EvidenceInput, save
from app.notifications import get_state, now


def reserve_x():
    cap = Decimal(os.getenv("X_DAILY_BUDGET_USD") or "0")
    ceiling = Decimal(os.getenv("X_REQUEST_CEILING_USD") or "0")
    if not ceiling.is_finite() or not cap.is_finite() or ceiling <= 0 or cap < ceiling:
        return False
    with Session(engine()) as db, db.begin():
        usage = get_state(db, "x-usage:"+now().date().isoformat())
        reserved = Decimal(usage.data.get("reserved_usd", "0"))
        if reserved + ceiling > cap:
            return False
        usage.data = {"reserved_usd": str(reserved+ceiling), "requests": usage.data.get("requests",0)+1}
        usage.updated_at = now()
    return True


def poll_x():
    token = os.getenv("X_BEARER_TOKEN")
    if not token:
        return
    for watch in json.loads(os.getenv("X_WATCHES_JSON") or "[]"):
        key = hashlib.sha256(json.dumps(watch,sort_keys=True).encode()).hexdigest()
        with Session(engine()) as db, db.begin():
            state = get_state(db, "x-query:"+key)
            if not reserve_x():
                return
            params = {"query": watch["query"], "max_results": 10, "tweet.fields":"created_at"}
            if state.data.get("since_id"):
                params["since_id"] = state.data["since_id"]
            if state.data.get("next_token"):
                params["next_token"] = state.data["next_token"]
            response = httpx.get("https://api.x.com/2/tweets/search/recent", params=params,
                                 headers={"Authorization":"Bearer "+token},timeout=12)
            response.raise_for_status()
            page = response.json()
            if page.get("errors"):
                raise ValueError("X returned an incomplete result")
            newest = state.data.get("newest") or page.get("meta",{}).get("newest_id")
            for item in page.get("data", []):
                url = "https://x.com/i/web/status/"+str(int(item["id"]))
                entry = EvidenceInput(url=url,title=item["text"][:160],excerpt=item["text"],published_at=item["created_at"],
                                      markets={m:"unreviewed" for m in watch["market_ids"]})
                save(db, entry, "x", "https://x.com")
            cursor = page.get("meta",{}).get("next_token")
            state.data = ({"since_id":state.data.get("since_id"),"next_token":cursor,"newest":newest}
                          if cursor else {"since_id":newest or state.data.get("since_id")})
            state.updated_at = now()


def poll_discord():
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        return
    for watch in json.loads(os.getenv("DISCORD_WATCHES_JSON") or "[]"):
        channel, guild = str(int(watch["channel_id"])), str(int(watch["guild_id"]))
        key = "discord:"+channel
        with Session(engine()) as db, db.begin():
            state = get_state(db,key)
            params = {"limit":100}
            if state.data.get("after"):
                params["after"] = state.data["after"]
            response = httpx.get(f"https://discord.com/api/v10/channels/{channel}/messages",params=params,
                                 headers={"Authorization":"Bot "+token},timeout=12)
            response.raise_for_status()
            items = sorted(response.json(),key=lambda item:int(item["id"]))
            for item in items:
                body = item.get("content","")
                markets = [m for m,words in watch["keywords_by_market"].items()
                           if any(w.strip() and w.casefold() in body.casefold() for w in words)]
                if markets:
                    submission = ClarificationInput(source_url=f"https://discord.com/channels/{guild}/{channel}/{item['id']}",
                                                     text=body, published_at=item["timestamp"],market_ids=markets)
                    with Session(engine()) as write_db:
                        record(submission,write_db)
            if items:
                state.data = {"after":items[-1]["id"]}
                state.updated_at = now()
