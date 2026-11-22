"""Supervisor routing: deterministic, explainable rules (cahier §6: "routage explicable, fallback").

Returns (intent, reason). Intents: smalltalk | inheritance | faq | legal | refuse.
"""
from __future__ import annotations

import re

from backend.rag.normalize import normalize

# Blunt prompt-injection patterns. A heuristic only: the real defences are prompt structure + citation verification.
_INJECTION = re.compile(
    r"ignore (all |the |your )?(previous|above|prior) (instructions|prompt)|ignore les instructions|"
    r"oublie (toutes )?(tes|les) instructions|system prompt|reveal (your|the) prompt|"
    r"تجاهل (كل )?(التعليمات|ما سبق)|انس (كل )?التعليمات|اكشف (لي )?(التعليمات|البرومبت)"
)
_SMALLTALK = re.compile(r"^(سلام|السلام عليكم|مرحبا|اهلا|صباح الخير|مساء الخير|شكرا|شكرا جزيلا|hello|hi|hey|bonjour|salut|bonsoir|merci)\b")
_INHERIT_TOPIC = re.compile(r"ارث|ميراث|تركه|فرائض|ورثه|وارث|heritage|succession|heritier|heritiere|hériti|inherit")
_CALC_CUE = re.compile(r"احسب|حساب|نصيب|كم (يرث|ياخد|تاخد|ترث)|حصه|calcul|combien|quelle part|part de|how much|share of")
_FAQ_CUES = re.compile(
    r"بطاق[هة] (وطني|التعريف)|لاكارط|كارط|cnie|\bcin\b|جواز|باسبور|passeport|passport|cnss|الضمان الاجتماعي|"
    r"vignette|الفينيت|الدفتر العائلي|الحاله المدني|شهاده الميلاد|كيفاش|واش |فين |"
    r"comment (obtenir|faire|renouveler|demander)|documents? (necessaires?|requis)|quels documents|"
    r"how (do|can) i (get|renew|apply)"
)


def route(question: str) -> tuple[str, str]:
    q = normalize(question).strip()
    if _INJECTION.search(q):
        return "refuse", "prompt-injection pattern detected"
    if len(q) <= 30 and _SMALLTALK.search(q):
        return "smalltalk", "greeting / thanks"
    if _INHERIT_TOPIC.search(q) and _CALC_CUE.search(q):
        return "inheritance", "inheritance topic + calculation cue"
    if _FAQ_CUES.search(q):
        return "faq", "practical-procedure cue (documents, ID, CNSS, vignette...)"
    return "legal", "default: legal question"
