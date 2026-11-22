"""Local test server: `python scripts/serve.py` then open http://127.0.0.1:8000"""
from __future__ import annotations

import re
import uuid
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.agents.graph import build_graph
from backend.agents.llm import LLMClient
from backend.rag.search import ensure_searcher

FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "index.html"
MAX_SESSIONS, MAX_TURNS = 200, 8
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    searcher = ensure_searcher()
    llm = LLMClient.from_env()
    state.update(searcher=searcher, llm=llm, graph=build_graph(searcher, llm), sessions=OrderedDict())
    yield


app = FastAPI(title="AL-MOUSTACHAR (local test)", lifespan=lifespan)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = None


@app.get("/")
def index():
    return FileResponse(FRONTEND)


@app.get("/api/health")
def health():
    s, llm = state["searcher"], state["llm"]
    return {"retrieval": s.mode, "llm": llm.model if llm else None, "chunks": len(s.chunks)}


@app.post("/api/chat")
def chat(body: ChatIn):
    sid = body.session_id or str(uuid.uuid4())
    if not _UUID.match(sid):  # sessions are ephemeral UUIDs (cahier §10.2); reject anything else
        raise HTTPException(422, "invalid session_id")
    sessions: OrderedDict = state["sessions"]
    history = sessions.get(sid, [])
    sessions[sid] = history
    sessions.move_to_end(sid)
    while len(sessions) > MAX_SESSIONS:
        sessions.popitem(last=False)

    out = state["graph"].invoke({"question": body.message, "history": history[-MAX_TURNS:]})
    history += [{"role": "user", "content": body.message}, {"role": "assistant", "content": out["answer"]}]
    del history[:-2 * MAX_TURNS]

    hits = out.get("hits", [])
    sources = []
    for n in out.get("cited", []):
        if out.get("mode") != "abstain" and 1 <= n <= len(hits):
            c = hits[n - 1].chunk
            sources.append({"n": n, "title": c.title, "title_known": c.title_known, "reference": c.reference,
                            "domain": c.domain, "kind": c.kind, "text": c.text, "file": c.source_path})
    return {
        "session_id": sid, "answer": out["answer"], "mode": out["mode"], "intent": out["intent"],
        "confidence": out["confidence"], "needs_review": out.get("needs_review", False), "lang": out["lang"],
        "sources": sources, "trace": out["trace"],
    }
