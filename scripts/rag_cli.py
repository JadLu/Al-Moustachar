"""Build the local RAG index and run searches.

    python scripts/rag_cli.py build            # (re)build .rag_index/ and print the KB report
    python scripts/rag_cli.py search "query" [-k 5] [--domain NAME] [--kind article|faq]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

from backend.rag import build_index, ensure_index  # noqa: E402
from backend.rag.search import ensure_searcher  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("embed", help="compute dense embeddings for the current index (slow, one-off)")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--domain")
    s.add_argument("--kind", choices=["article", "faq"])
    a = ap.parse_args()

    if a.cmd == "build":
        _, r = build_index()
        print(f"files seen {r.files_seen} | loaded {r.files_loaded} | chunks {r.chunks}")
        print(f"empty files ({len(r.empty_files)}):", *r.empty_files, sep="\n  ")
        print(f"invalid files ({len(r.invalid_files)}):", *r.invalid_files, sep="\n  ")
        print(f"byte-identical duplicates skipped ({len(r.duplicate_files)}):")
        for skipped, kept in r.duplicate_files:
            print(f"  {skipped}\n    == {kept}")
        print(f"untitled (tmp*) files kept ({len(r.untitled_files)}):", *r.untitled_files, sep="\n  ")
        print(f"unparseable entries skipped: {r.skipped_entries}")
    elif a.cmd == "embed":
        from backend.rag.dense import build_embeddings

        idx = ensure_index()
        build_embeddings(idx.chunks, log=lambda m: print(m, flush=True))
        print("done")
    else:
        s = ensure_searcher()
        print(f"[{s.mode}]")
        for h in s.search(a.query, a.k, domain=a.domain, kind=a.kind):
            c = h.chunk
            head = f"{c.title} — {c.reference}" if c.reference else f"[FAQ] {c.title}"
            sim = f"cos={h.dense_sim:.2f}" if h.dense_sim is not None else "cos=-"
            bm = f"bm25={h.bm25_score:.1f}" if h.bm25_score is not None else "bm25=-"
            print(f"{h.score:.4f} {sim} {bm}  {head}  ({c.domain})\n        {c.text[:160]}\n")


if __name__ == "__main__":
    main()
