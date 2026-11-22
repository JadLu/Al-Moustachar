"""Hybrid retrieval: BM25 + dense, fused with Reciprocal Rank Fusion. Degrades to BM25 if no valid dense index."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import config
from .dense import DenseIndex
from .index import BM25Index, _query_article_numbers, ensure_index
from .loader import Chunk

RRF_K = 60


@dataclass
class Hit:
    chunk: Chunk
    score: float  # fused RRF score (ordering only; not a probability)
    bm25_score: float | None  # raw BM25 (None if not in BM25 candidates)
    dense_sim: float | None  # cosine similarity (None if dense unavailable / not in candidates)


class HybridSearcher:
    def __init__(self, bm25: BM25Index, dense: DenseIndex | None):
        self.bm25, self.dense = bm25, dense
        self.chunks = bm25.chunks
        self._domain = np.array([c.domain for c in self.chunks])
        self._kind = np.array([c.kind for c in self.chunks])
        self._pos = {c.id: i for i, c in enumerate(self.chunks)}

    @property
    def mode(self) -> str:
        return "hybrid" if self.dense else "bm25"

    def search(self, query: str, top_k: int = 6, *, domain: str | None = None, kind: str | None = None,
               candidates: int = 50) -> list[Hit]:
        bm = self.bm25.search(query, candidates, domain=domain, kind=kind)
        bm_rank = {self._pos[c.id]: (r, s) for r, (s, c) in enumerate(bm)}

        dn_rank: dict[int, tuple[int, float]] = {}
        if self.dense:
            mask = np.ones(len(self.chunks), dtype=bool)
            if domain:
                mask &= self._domain == domain
            if kind:
                mask &= self._kind == kind
            dn_rank = {i: (r, s) for r, (i, s) in enumerate(self.dense.search(query, mask, candidates))}

        # An explicit "المادة 302 ..." request is a precise lookup: trust the lexical ranker more.
        w_bm = 1.5 if _query_article_numbers(query) else 1.0
        fused: dict[int, float] = {}
        for i, (r, _) in bm_rank.items():
            fused[i] = fused.get(i, 0.0) + w_bm / (RRF_K + r + 1)
        for i, (r, _) in dn_rank.items():
            fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + r + 1)

        best = sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))[:top_k]
        return [
            Hit(self.chunks[i], s, bm_rank[i][1] if i in bm_rank else None, dn_rank[i][1] if i in dn_rank else None)
            for i, s in best
        ]

    def get(self, doc_id: str, reference: str) -> list[Chunk]:
        return self.bm25.get(doc_id, reference)


def ensure_searcher(kb_dir=config.KB_DIR, index_dir=config.INDEX_DIR) -> HybridSearcher:
    bm25 = ensure_index(kb_dir, index_dir)
    return HybridSearcher(bm25, DenseIndex.load(bm25.chunks, index_dir))
