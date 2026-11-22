"""LangGraph orchestration: perceive -> supervisor -> {legal | faq | static reply} -> verify -> review gate -> finalize.

Separation of concerns (cahier §6): `supervisor` decides, agents (`legal`, `faq`) execute, `verify` controls.
Self-correction loop is bounded: at most one retrieval retry (MAX_ATTEMPTS).
"""
from __future__ import annotations

import operator
import re
import time
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from backend.rag.normalize import detect_lang, normalize
from backend.rag.search import Hit, HybridSearcher

from . import prompts
from .llm import LLMClient, LLMError
from .router import route

MAX_QUESTION_CHARS = 2000
MAX_ATTEMPTS = 2  # initial try + one broadened retry
EXTRACT_MAX_CHARS = 450

# --- Provisional thresholds: NOT validated. Calibrate on a labelled eval set (cahier §14). ---
LEGAL_DENSE_MIN = 0.78   # min cosine of best legal hit (e5 cosines are compressed; see scripts/calibrate)
LEGAL_BM25_MIN = 8.0     # fallback when dense is unavailable
FAQ_DENSE_MIN = 0.86
FAQ_BM25_MIN = 25.0

_SENSITIVE = re.compile(r"سجن|جريمه|جنايه|عقوبه|اعتقال|حراسه نظريه|قتل|prison|penal|pénal|crime|garde a vue|arrest")
_CITE = re.compile(r"\[(\d+)\]")


class AgentState(TypedDict, total=False):
    question: str
    history: list[dict]
    lang: str
    intent: str
    route_reason: str
    hits: list[Hit]
    attempts: int
    answer: str
    cited: list[int]  # 1-based indices into `hits` that the answer cites
    mode: str  # llm | extractive | faq | static | abstain
    confidence: str  # high | medium | low
    needs_review: bool
    verified: bool
    trace: Annotated[list, operator.add]


def _t(node: str, t0: float, **info: Any) -> list[dict]:
    return [{"node": node, "ms": int((time.time() - t0) * 1000), **info}]


def _strong(hit: Hit, dense_min: float, bm25_min: float) -> bool:
    if hit.dense_sim is not None:
        return hit.dense_sim >= dense_min
    return (hit.bm25_score or 0.0) >= bm25_min


def _retrieval_query(state: AgentState) -> str:
    """Short follow-ups ("et pour les mineurs ?") borrow the previous user turn for retrieval only."""
    q = state["question"]
    prev = [m["content"] for m in state.get("history", []) if m["role"] == "user"]
    return f"{prev[-1]} {q}" if prev and len(q) < 25 else q


def _fmt_sources(hits: list[Hit]) -> str:
    out = []
    for i, h in enumerate(hits, 1):
        c = h.chunk
        label = f"{c.title} — {c.reference}" if c.reference else f"{c.title} (FAQ)"
        out.append(f"[{i}] {label}\n{c.text}")
    return "\n\n".join(out)


def build_graph(searcher: HybridSearcher, llm: LLMClient | None):
    def perceive(s: AgentState):
        t0 = time.time()
        q = (s["question"] or "").strip()[:MAX_QUESTION_CHARS]
        return {"question": q, "lang": detect_lang(q), "attempts": 0, "trace": _t("perceive", t0, chars=len(q))}

    def supervisor(s: AgentState):
        t0 = time.time()
        intent, why = route(s["question"])
        return {"intent": intent, "route_reason": why, "trace": _t("supervisor", t0, intent=intent, reason=why)}

    def static_reply(s: AgentState):
        t0 = time.time()
        key = {"smalltalk": "smalltalk", "inheritance": "inheritance", "refuse": "refuse"}[s["intent"]]
        return {"answer": prompts.STR[s["lang"]][key], "mode": "static", "hits": [], "cited": [],
                "confidence": "high", "verified": True, "trace": _t("static_reply", t0, key=key)}

    def faq_agent(s: AgentState):
        t0 = time.time()
        hits = searcher.search(_retrieval_query(s), 3, kind="faq")
        if hits and _strong(hits[0], FAQ_DENSE_MIN, FAQ_BM25_MIN):
            c = hits[0].chunk
            ans = f"{prompts.STR[s['lang']]['faq_head']}\n{c.extra.get('question', '')}\n\n{c.text.split(chr(10), 1)[-1]}"
            return {"answer": ans, "mode": "faq", "hits": hits[:1], "cited": [1], "confidence": "high",
                    "verified": True, "trace": _t("faq_agent", t0, hit=True, sim=hits[0].dense_sim)}
        return {"trace": _t("faq_agent", t0, hit=False, fallback="legal")}

    def legal_agent(s: AgentState):
        t0 = time.time()
        attempts = s.get("attempts", 0) + 1
        retry = attempts > 1
        # Retry broadens the net: more candidates, FAQ + statutes together.
        hits = searcher.search(_retrieval_query(s), 10 if retry else 6, kind=None if retry else "article")
        update: dict[str, Any] = {"hits": hits, "attempts": attempts}
        if not hits or not _strong(hits[0], LEGAL_DENSE_MIN, LEGAL_BM25_MIN):
            return {**update, "answer": "", "mode": "abstain", "cited": [], "confidence": "low",
                    "trace": _t("legal_agent", t0, attempt=attempts, abstain="weak retrieval")}

        if llm is None:
            return {**update, **_extractive(s, hits), "trace": _t("legal_agent", t0, attempt=attempts, mode="extractive")}
        msgs = [{"role": "system", "content": prompts.LEGAL_SYSTEM.format(lang_name=prompts.LANG_NAME[s["lang"]])}]
        msgs += [{"role": m["role"], "content": m["content"]} for m in s.get("history", [])[-4:]]
        msgs.append({"role": "user", "content": prompts.LEGAL_USER.format(sources=_fmt_sources(hits), question=s["question"])})
        try:
            r = llm.chat(msgs)
        except LLMError as e:
            ex = _extractive(s, hits, head_key="llm_down")
            return {**update, **ex, "trace": _t("legal_agent", t0, attempt=attempts, mode="extractive", llm_error=str(e))}
        return {**update, "answer": r.text, "mode": "llm", "cited": sorted({int(n) for n in _CITE.findall(r.text)}),
                "trace": _t("legal_agent", t0, attempt=attempts, mode="llm", model=r.model, ms_llm=r.latency_ms,
                            tokens_in=r.prompt_tokens, tokens_out=r.completion_tokens, prompt=prompts.PROMPT_VERSION)}

    def _extractive(s: AgentState, hits: list[Hit], head_key: str = "extractive_head") -> dict:
        top = hits[:3]
        lines = [prompts.STR[s["lang"]][head_key]]
        for i, h in enumerate(top, 1):
            c = h.chunk
            body = c.text if len(c.text) <= EXTRACT_MAX_CHARS else c.text[:EXTRACT_MAX_CHARS].rsplit(" ", 1)[0] + " …"  # full text stays in Sources
            lines.append(f"[{i}] {c.title} — {c.reference}\n{body}" if c.reference else f"[{i}] {c.title} (FAQ)\n{body}")
        return {"answer": "\n\n".join(lines), "mode": "extractive", "cited": list(range(1, len(top) + 1)), "hits": hits}

    def verify(s: AgentState):
        """Control step: every citation must resolve to a retrieved, existing article; else retry once, then abstain."""
        t0 = time.time()
        hits = s.get("hits", [])
        ans = s.get("answer", "")
        if s.get("mode") == "abstain" or ans.strip() == "INSUFFICIENT_SOURCES" or "INSUFFICIENT_SOURCES" in ans:
            ok, why = False, "no sufficient sources"
        else:
            cited = s.get("cited", [])
            bad = [n for n in cited if not (1 <= n <= len(hits))]
            resolvable = all(
                (not hits[n - 1].chunk.reference) or searcher.get(hits[n - 1].chunk.doc_id, hits[n - 1].chunk.reference)
                for n in cited if 1 <= n <= len(hits)
            )
            if not cited:
                ok, why = False, "answer has no citations"
            elif bad:
                ok, why = False, f"citation(s) out of range: {bad}"
            elif not resolvable:
                ok, why = False, "citation does not resolve to a KB article"
            else:
                ok, why = True, "all citations resolve"
        return {"verified": ok, "trace": _t("verify", t0, ok=ok, why=why)}

    def review_gate(s: AgentState):
        """Flags sensitive topics for professional review. NOTE: flag only; no approval queue exists yet."""
        t0 = time.time()
        domains = {h.chunk.domain for h in s.get("hits", [])}
        flag = bool(_SENSITIVE.search(normalize(s["question"]))) or "القانون الجنائي" in domains
        return {"needs_review": flag, "trace": _t("review_gate", t0, needs_review=flag)}

    def finalize(s: AgentState):
        t0 = time.time()
        lang = s["lang"]
        mode, ans = s.get("mode", "abstain"), s.get("answer", "")
        if not s.get("verified"):
            mode, ans = "abstain", prompts.STR[lang]["abstain"]
        confidence = s.get("confidence") or ("high" if mode in ("faq", "llm") else "medium" if mode == "extractive" else "low")
        if mode == "abstain":
            confidence = "low"
        if s.get("needs_review") and mode != "abstain":
            ans += f"\n\n{prompts.STR[lang]['review']}"
        if mode not in ("static",):
            ans += f"\n\n{prompts.DISCLAIMER[lang]}"
        return {"answer": ans, "mode": mode, "confidence": confidence, "trace": _t("finalize", t0)}

    # ---- wiring ----
    g = StateGraph(AgentState)
    for name, fn in [("perceive", perceive), ("supervisor", supervisor), ("static_reply", static_reply),
                     ("faq_agent", faq_agent), ("legal_agent", legal_agent), ("verify", verify),
                     ("review_gate", review_gate), ("finalize", finalize)]:
        g.add_node(name, fn)
    g.add_edge(START, "perceive")
    g.add_edge("perceive", "supervisor")
    g.add_conditional_edges("supervisor", lambda s: {"faq": "faq_agent", "legal": "legal_agent"}.get(s["intent"], "static_reply"),
                            ["faq_agent", "legal_agent", "static_reply"])
    g.add_conditional_edges("faq_agent", lambda s: "review_gate" if s.get("mode") == "faq" else "legal_agent",
                            ["review_gate", "legal_agent"])
    g.add_edge("legal_agent", "verify")
    g.add_conditional_edges(
        "verify",
        lambda s: "legal_agent" if (not s["verified"] and s.get("attempts", 0) < MAX_ATTEMPTS) else "review_gate",
        ["legal_agent", "review_gate"],
    )
    g.add_edge("static_reply", "finalize")
    g.add_edge("review_gate", "finalize")
    g.add_edge("finalize", END)
    return g.compile()
