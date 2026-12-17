import json
import logging
import os
from datetime import datetime, timezone
from time import monotonic
from typing import Literal

from fastapi import FastAPI, Request
from app.markets import router as markets_router
from app.signals import router as signals_router
from app.notifications import router as notifications_router
from app.rules import router as rules_router
from app.limits import limit_external_requests
from app.assistant_notes import router as notes_router
from app.evidence import router as evidence_router
from app.wallets import router as wallets_router
from app.wallet_watch import router as watch_router
from app.overview import router as overview_router
from app.clarifications import router as clarifications_router
from pydantic import BaseModel

logger = logging.getLogger("edge.requests")
logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
logger.addHandler(logging.StreamHandler())
logger.propagate = False
app = FastAPI(title="Polymarket Edge Scanner")
app.middleware("http")(limit_external_requests)
app.include_router(markets_router)
app.include_router(rules_router)
app.include_router(notes_router)
app.include_router(signals_router)
app.include_router(notifications_router)
app.include_router(evidence_router)
app.include_router(wallets_router)
app.include_router(watch_router)
app.include_router(overview_router)
app.include_router(clarifications_router)


@app.middleware("http")
async def log_request(request: Request, call_next):
    start = monotonic()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        logger.info(json.dumps({
            "time": datetime.now(timezone.utc).isoformat(),
            "method": request.method,
            "path": request.url.path,
            "status": status,
            "duration_ms": round((monotonic() - start) * 1000, 2),
        }))


class Health(BaseModel):
    status: Literal["ok"]


@app.get("/health")
def health() -> Health:
    return Health(status="ok")
