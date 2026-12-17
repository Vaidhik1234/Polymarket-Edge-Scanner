"""Poll operator-configured public RSS/Atom feeds for market-specific keywords."""
import json
import logging
import os
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from xml.etree import ElementTree

import httpx
from pydantic import BaseModel, Field, HttpUrl, ValidationError
from sqlalchemy.orm import Session

from app.database import engine
from app.evidence import Submission, save

logger = logging.getLogger(__name__)
validators = {}


class Feed(BaseModel):
    url: HttpUrl
    keywords_by_market: dict[str, list[str]] = Field(min_length=1)


def date(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
    return parsed if parsed and parsed.tzinfo else None


def entries(body, feed):
    if b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
        raise ValueError("Unsupported XML declarations")
    root = ElementTree.fromstring(body)
    for node in root.iter():
        if node.tag.split("}")[-1] not in ("item", "entry"):
            continue
        fields = {}
        for child in node:
            tag = child.tag.split("}")[-1]
            if tag == "link" and child.attrib.get("rel", "alternate") != "alternate":
                continue
            fields[tag] = child.attrib.get("href") if tag == "link" and "href" in child.attrib else "".join(child.itertext())
        title = fields.get("title", "").strip()[:500]
        excerpt = unescape(re.sub("<[^>]+>", " ", fields.get("description") or fields.get("summary") or fields.get("content") or title)).strip()[:8000]
        haystack = (title+" "+excerpt).casefold()
        markets = {key: "unreviewed" for key, words in feed.keywords_by_market.items()
                   if any(w.strip() and w.strip().casefold() in haystack for w in words)}
        if markets:
            try:
                published = date(fields.get("pubDate") or fields.get("published") or fields.get("updated"))
                if published and published > datetime.now(timezone.utc):
                    continue
                yield Submission(url=fields.get("link"), title=title, excerpt=excerpt, published_at=published, markets=markets)
            except ValidationError:
                continue


def poll():
    feeds = json.loads(os.getenv("EVIDENCE_FEEDS_JSON") or "[]")
    with httpx.Client(timeout=12) as client:
        for config in feeds:
            try:
                feed = Feed.model_validate(config)
                cache_key = feed.model_dump_json()
                with client.stream("GET", str(feed.url), headers=validators.get(cache_key, {})) as response:
                    if response.status_code == 304:
                        continue
                    response.raise_for_status()
                    body = bytearray()
                    for chunk in response.iter_bytes(chunk_size=65536):
                        body.extend(chunk)
                        if len(body) > 2_000_000:
                            raise ValueError("Feed exceeds size limit")
                for entry in entries(bytes(body), feed):
                    with Session(engine()) as session, session.begin():
                        save(session, entry, "rss", str(feed.url))
                headers = {}
                if response.headers.get("etag"):
                    headers["If-None-Match"] = response.headers["etag"]
                if response.headers.get("last-modified"):
                    headers["If-Modified-Since"] = response.headers["last-modified"]
                validators[cache_key] = headers
            except Exception:
                logger.exception("Evidence feed check failed")
