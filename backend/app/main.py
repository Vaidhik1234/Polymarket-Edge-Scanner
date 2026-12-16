import json
import logging
import os
from datetime import datetime, timezone
from time import monotonic
from typing import Literal

from fastapi import FastAPI, Request
from pydantic import BaseModel

logger = logging.getLogger("edge.requests")
logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
logger.addHandler(logging.StreamHandler())
logger.propagate = False
app = FastAPI(title="Polymarket Edge Scanner")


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
