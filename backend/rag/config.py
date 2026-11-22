"""Paths and settings for the local (file-based) RAG."""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

# The knowledge base is the source of truth; the index is a rebuildable cache.
KB_DIR = Path(os.environ.get("AL_MOUSTACHAR_KB_DIR", REPO_ROOT / "data loi maroc"))
INDEX_DIR = Path(os.environ.get("AL_MOUSTACHAR_INDEX_DIR", REPO_ROOT / ".rag_index"))

# Dense model (fastembed/ONNX, CPU). Strong multilingual incl. Arabic; ~2.2 GB download, cached in INDEX_DIR/models.
# Lighter alternative: "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" (220 MB, weaker retrieval).
EMBED_MODEL = os.environ.get("AL_MOUSTACHAR_EMBED_MODEL", "intfloat/multilingual-e5-large")

# BM25 parameters (standard defaults; tune after a measured baseline).
BM25_K1 = 1.5
BM25_B = 0.75
