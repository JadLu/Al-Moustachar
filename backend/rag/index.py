"""File-based BM25 index. No database: chunks.jsonl + manifest.json in INDEX_DIR.

The inverted index is rebuilt in memory at load (~1-2s for the full KB), so the only
persisted artefacts are plain, diffable text files.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from . import config
from .loader import BuildReport, Chunk, kb_fingerprint, load_kb
from .normalize import normalize, tokenize

MANIFEST = "manifest.json"
CHUNKS = "chunks.jsonl"


REFERENCE_BOOST = 10.0
# Matched against normalize(query), where ة -> ه, so the Arabic words are written in normalised form.
_ARTICLE_WORDS = r"(?:الماده|الفصل|ماده|فصل|articles?|art\.?)"
_QUERY_ARTICLE = re.compile(_ARTICLE_WORDS + r"\s*(\d+(?:[-.]\d+)*)")
_ARTICLE_TOKENS = frozenset({"ماده", "فصل", "article", "articles", "art"})
_REF_NUMBER = re.compile(r"(\d+(?:[-.]\d+)*)")


def _query_article_numbers(query: str) -> set[str]:
    return set(_QUERY_ARTICLE.findall(normalize(query)))


def _reference_number(reference: str) -> str | None:
    m = _REF_NUMBER.search(normalize(reference))
    return m.group(1) if m else None


def _index_text(c: Chunk) -> str:
    # Title and reference are searchable so "مدونة الأسرة المادة 302" finds the right article.
    return f"{c.title} {c.reference or ''} {c.text}"


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = config.BM25_K1, b: float = config.BM25_B):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.postings: dict[str, list[tuple[int, int]]] = {}
        self.doc_len: list[int] = []
        self.title_tokens: list[frozenset[str]] = [frozenset(tokenize(c.title)) for c in chunks]
        for i, c in enumerate(chunks):
            tf = Counter(tokenize(_index_text(c)))
            self.doc_len.append(sum(tf.values()))
            for tok, n in tf.items():
                self.postings.setdefault(tok, []).append((i, n))
        n_docs = max(len(chunks), 1)
        self.avgdl = (sum(self.doc_len) / n_docs) or 1.0
        self.idf = {
            t: math.log(1 + (n_docs - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.postings.items()
        }
        self._by_key: dict[tuple[str, str], list[int]] = {}
        for i, c in enumerate(chunks):
            if c.reference:
                self._by_key.setdefault((c.doc_id, c.reference), []).append(i)

    def search(
        self, query: str, top_k: int = 5, *, domain: str | None = None, kind: str | None = None
    ) -> list[tuple[float, Chunk]]:
        scores: dict[int, float] = {}
        for tok in set(tokenize(query)):
            idf = self.idf.get(tok)
            if idf is None:
                continue
            for i, tf in self.postings[tok]:
                denom = tf + self.k1 * (1 - self.b + self.b * self.doc_len[i] / self.avgdl)
                scores[i] = scores.get(i, 0.0) + idf * tf * (self.k1 + 1) / denom
        # Explicit article numbers ("المادة 302", "article 12", "الفصل 5-1"): boost exact reference matches,
        # scaled by how much of the query's topic words (idf-weighted) appear in the document *title*.
        # Otherwise article 302 of an unrelated code would get the same boost as the one the user meant.
        wanted = _query_article_numbers(query)
        if wanted:
            topic = [t for t in set(tokenize(query)) if not t[0].isdigit() and t not in _ARTICLE_TOKENS and t in self.idf]
            topic_mass = sum(self.idf[t] for t in topic)
            for i in list(scores):
                ref = self.chunks[i].reference
                if ref and _reference_number(ref) in wanted:
                    in_title = sum(self.idf[t] for t in topic if t in self.title_tokens[i])
                    scores[i] += REFERENCE_BOOST * (in_title / topic_mass if topic_mass else 1.0)
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        out: list[tuple[float, Chunk]] = []
        for i, s in ranked:
            c = self.chunks[i]
            if (domain and c.domain != domain) or (kind and c.kind != kind):
                continue
            out.append((s, c))
            if len(out) >= top_k:
                break
        return out

    def get(self, doc_id: str, reference: str) -> list[Chunk]:
        """Exact lookup, used to verify that a cited article really exists in a document."""
        return [self.chunks[i] for i in self._by_key.get((doc_id, reference), [])]


def build_index(kb_dir: Path = config.KB_DIR, index_dir: Path = config.INDEX_DIR) -> tuple[BM25Index, BuildReport]:
    chunks, report = load_kb(kb_dir)
    index_dir.mkdir(parents=True, exist_ok=True)
    with (index_dir / CHUNKS).open("w", encoding="utf-8", newline="\n") as f:
        for c in chunks:
            f.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
    (index_dir / MANIFEST).write_text(
        json.dumps(asdict(report), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return BM25Index(chunks), report


def load_index(index_dir: Path = config.INDEX_DIR) -> BM25Index:
    with (index_dir / CHUNKS).open(encoding="utf-8") as f:
        chunks = [Chunk(**json.loads(line)) for line in f if line.strip()]
    return BM25Index(chunks)


def ensure_index(kb_dir: Path = config.KB_DIR, index_dir: Path = config.INDEX_DIR) -> BM25Index:
    """Load the cached index, rebuilding it when the KB changed (fingerprint mismatch)."""
    manifest_path = index_dir / MANIFEST
    if manifest_path.exists() and (index_dir / CHUNKS).exists():
        stored = json.loads(manifest_path.read_text(encoding="utf-8")).get("kb_fingerprint")
        if stored == kb_fingerprint(kb_dir):
            return load_index(index_dir)
    return build_index(kb_dir, index_dir)[0]
