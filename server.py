from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import json
import secrets
from lab import db, demo

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
token = secrets.token_hex(24)
pool = ThreadPoolExecutor(1)
lock = Lock()
names = sorted(p.stem for p in Path("fixtures").glob("*.json"))


@app.get("/")
def index():
    return HTMLResponse(
        Path("index.html").read_text(encoding="utf-8-sig").replace("__TOKEN__", token),
        headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY"},
    )


@app.get("/data")
def data():
    runs = {}
    with db() as c:
        for key, at, stage, raw in c.execute("select * from events order by rowid"):
            event = json.loads(raw)
            for k in ["tests", "source"]:
                event.pop(k, None)
            runs.setdefault(key, []).append(dict(at=at, stage=stage, **event))
    path = Path("historical.jsonl")
    hist = []
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                hist.append(json.loads(line))
            except ValueError:
                pass
    return dict(
        runs=runs,
        names=names,
        busy=lock.locked(),
        history=len(hist),
        exact=sum(x["exact"] for x in hist),
    )


@app.post("/run/{name}")
def launch(name: str, request: Request):
    if request.headers.get("x-lab") != token or name not in names:
        raise HTTPException(403)
    if not lock.acquire(False):
        raise HTTPException(409)

    def worker():
        try:
            demo(name, 3)
        finally:
            lock.release()

    pool.submit(worker)
    return {"queued": True}
