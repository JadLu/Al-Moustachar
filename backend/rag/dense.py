"""Dense embeddings (fastembed / ONNX, CPU) stored as plain files next to the BM25 chunks.

Files in INDEX_DIR:  embeddings.npy (float16, L2-normalised, row i = chunk i)  +  embeddings.json (provenance).
Vectors are only trusted if their provenance matches the current chunks; otherwise search falls back to BM25.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from . import config
from .loader import Chunk

EMB_FILE, EMB_META = "embeddings.npy", "embeddings.json"
_E5 = "e5" in config.EMBED_MODEL.lower()  # E5 models need "query: " / "passage: " prefixes


def _passage_text(c: Chunk) -> str:
    body = f"{c.title}. {c.reference + '. ' if c.reference else ''}{c.text}"
    return f"passage: {body}" if _E5 else body


def _query_text(q: str) -> str:
    return f"query: {q}" if _E5 else q


_model = None


def _get_model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding  # imported lazily: only needed for dense

        cache = config.INDEX_DIR / "models"
        cache.mkdir(parents=True, exist_ok=True)
        _model = TextEmbedding(model_name=config.EMBED_MODEL, cache_dir=str(cache))
    return _model


def _chunks_signature(chunks: list[Chunk]) -> str:
    import hashlib

    h = hashlib.sha256()
    for c in chunks:
        h.update(c.id.encode())
        h.update(b"\0")
        h.update(c.text.encode("utf-8"))
        h.update(b"\1")
    return h.hexdigest()


def build_embeddings(chunks: list[Chunk], index_dir: Path = config.INDEX_DIR, log=print) -> None:
    model = _get_model()
    texts = [_passage_text(c) for c in chunks]
    order = np.argsort([len(t) for t in texts])  # similar lengths per batch = less padding
    vecs: list[np.ndarray | None] = [None] * len(texts)
    t0, done, step = time.time(), 0, 256
    for s in range(0, len(order), step):
        idx = order[s : s + step]
        emb = np.asarray(list(model.embed([texts[i] for i in idx], batch_size=32)), dtype=np.float32)
        emb /= np.linalg.norm(emb, axis=1, keepdims=True).clip(min=1e-9)
        for j, i in enumerate(idx):
            vecs[i] = emb[j]
        done += len(idx)
        rate = done / (time.time() - t0)
        log(f"  embedded {done}/{len(texts)}  ({rate:.1f}/s, eta {(len(texts) - done) / rate / 60:.1f} min)")
    matrix = np.vstack(vecs).astype(np.float16)  # type: ignore[arg-type]
    index_dir.mkdir(parents=True, exist_ok=True)
    np.save(index_dir / EMB_FILE, matrix)
    (index_dir / EMB_META).write_text(
        json.dumps(
            {"model": config.EMBED_MODEL, "dim": int(matrix.shape[1]), "n": int(matrix.shape[0]),
             "chunks_signature": _chunks_signature(chunks)},
            indent=2,
        ),
        encoding="utf-8",
    )


class DenseIndex:
    def __init__(self, matrix: np.ndarray):
        self.matrix = matrix.astype(np.float32)

    @classmethod
    def load(cls, chunks: list[Chunk], index_dir: Path = config.INDEX_DIR) -> "DenseIndex | None":
        """Return the dense index only if it provably matches `chunks` and the configured model."""
        mp, ep = index_dir / EMB_FILE, index_dir / EMB_META
        if not (mp.exists() and ep.exists()):
            return None
        meta = json.loads(ep.read_text(encoding="utf-8"))
        if meta.get("model") != config.EMBED_MODEL or meta.get("n") != len(chunks):
            return None
        if meta.get("chunks_signature") != _chunks_signature(chunks):
            return None
        return cls(np.load(mp))

    def search(self, query: str, mask: np.ndarray | None = None, top_k: int = 50) -> list[tuple[int, float]]:
        """Return [(chunk_index, cosine)] best-first. `mask` (bool per chunk) restricts candidates."""
        q = np.asarray(list(_get_model().embed([_query_text(query)]))[0], dtype=np.float32)
        q /= max(float(np.linalg.norm(q)), 1e-9)
        sims = self.matrix @ q
        if mask is not None:
            sims = np.where(mask, sims, -2.0)
        top = np.argpartition(-sims, min(top_k, len(sims) - 1))[:top_k]
        top = top[np.argsort(-sims[top])]
        return [(int(i), float(sims[i])) for i in top if sims[i] > -1.5]
