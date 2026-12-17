"""Bound external reads and paid provider requests per local API process."""
import os
import time
from collections import deque
from threading import Lock

from starlette.responses import JSONResponse

lock=Lock()
windows={}


def bucket(method,path):
    if method=="POST" and (path.endswith("/extract") or path.endswith("/interpretation") or path=="/source-matches"):
        return "analysis",int(os.getenv("AI_CALLS_PER_MINUTE","12"))
    if path.startswith("/wallets/") or "/quotes/" in path or path.endswith("/books"):
        return "external",int(os.getenv("EXTERNAL_READS_PER_MINUTE","120"))
    return None


async def limit_external_requests(request,call_next):
    quota=bucket(request.method,request.url.path)
    if quota:
        name,limit=quota
        stamp=time.monotonic()
        with lock:
            times=windows.setdefault(name,deque())
            while times and times[0]<=stamp-60:
                times.popleft()
            if len(times)>=limit:
                wait=max(1,int(times[0]+61-stamp)) if times else 60
                return JSONResponse({"detail":"Request limit reached. Retry after the indicated delay."},
                                    status_code=429,headers={"Retry-After":str(wait)})
            times.append(stamp)
    return await call_next(request)
