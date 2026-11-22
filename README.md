# AL-MOUSTACHAR

Assistant juridique multi-agents (droit marocain). Cahier des charges : `cahier_des_charges_al_moustachar.md`.

## Local RAG (no vector DB)

The knowledge base is the JSON folder `data loi maroc/` (source of truth, versioned with the project).
The index in `.rag_index/` is a rebuildable cache of plain files (`chunks.jsonl`, `manifest.json`) and is git-ignored.
It is rebuilt automatically when any KB file changes.

```bash
python scripts/rag_cli.py build                       # rebuild + data-quality report
python scripts/rag_cli.py search "المادة 302 مدونة الأسرة" -k 3
python scripts/rag_cli.py search "délai de préavis" --kind faq
python -m unittest discover -s tests                  # tests
```

```python
from backend.rag import ensure_index
idx = ensure_index()
idx.search("حضانة الأطفال", top_k=5, kind="article", domain="المادة الأسرية")  # [(score, Chunk), ...]
idx.get(chunk.doc_id, "المادة 19")                    # exact lookup, to verify a citation
```

Retrieval is hybrid: BM25 over normalised Arabic/French text (plus exact article-number matching) and dense
`multilingual-e5-large` embeddings, fused with Reciprocal Rank Fusion. Without embeddings it falls back to BM25 only.
Each `Chunk` carries `title`, `reference`, `source_path` and `domain`, so every answer can cite its source.

Search `kind="article"` for statutes and `kind="faq"` for practical procedures, and keep them separate:
short FAQ entries otherwise outrank long legal articles in BM25.

## Agents + chat window

```bash
pip install fastembed          # dense embeddings (ONNX, no torch)
python scripts/rag_cli.py embed   # one-off: ~2.2 GB model download, then embeds the KB (cached in .rag_index/)
cp .env.example .env              # optional: add an LLM key + model (otherwise extractive mode)
python scripts/serve.py           # http://127.0.0.1:8000 (localhost only)
```

LangGraph flow (`backend/agents/graph.py`): `perceive → supervisor → legal | faq | static reply → verify → review gate → finalize`.
- **Supervisor** (`router.py`): deterministic, explainable rules → smalltalk / inheritance / faq / legal / refuse.
- **Legal agent**: hybrid retrieval (BM25 + dense, RRF) → LLM answers *only* from numbered sources, or shows the passages verbatim if no LLM is configured.
- **Verify**: every `[n]` citation must resolve to a retrieved KB article. Failure → one broadened retry → abstain. Unverified text is never shown.
- **Review gate**: flags sensitive topics (criminal law). It is a flag only; there is no approval queue yet.
- **Inheritance calculator**: not implemented (rules need expert validation first); the router answers with an honest notice.
- Thresholds in `graph.py` are provisional and uncalibrated.

## KB data-quality notes
See `CLAUDE.md` for the full list of files to fix. Summary:
- 6 files are 0 bytes (5 social-law decrees, 1 notary decree): empty, need re-exporting.
- 25 laws are saved as `tmpXXXX.json`, so their title is unknown (flagged `title_known=False`). They need renaming.
- `tmp77AA/9286/9F69.json` at the KB root are near-copies of files in `السلطة القضائية/`, not identical, so both are indexed.
- `مدونة الأسرة.json` has 399 articles; the cahier's "1 506" figure needs correcting.
