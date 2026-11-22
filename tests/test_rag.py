"""Runs with `python -m unittest discover -s tests` (pytest also works).

Loader tests use a tiny synthetic KB; retrieval smoke tests use the real KB if present.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.rag import build_index, config, load_kb  # noqa: E402
from backend.rag.index import BM25Index, _query_article_numbers  # noqa: E402
from backend.rag.normalize import normalize, tokenize  # noqa: E402


def _write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False), encoding="utf-8")


class NormalizeTests(unittest.TestCase):
    def test_arabic_variants_and_diacritics_collapse(self):
        self.assertEqual(normalize("الأُسْرَة"), normalize("الاسره"))
        self.assertEqual(normalize("المادة ٣٠٢"), normalize("الماده 302"))

    def test_french_accents_and_case(self):
        self.assertEqual(tokenize("Préavis"), tokenize("preavis"))

    def test_article_prefix_stripped_but_short_words_kept(self):
        self.assertEqual(tokenize("الطلاق"), tokenize("طلاق"))
        self.assertEqual(tokenize("الم"), ["الم"])

    def test_query_article_numbers(self):
        self.assertEqual(_query_article_numbers("ما هي المادة 302؟"), {"302"})
        self.assertEqual(_query_article_numbers("Article 12 du code"), {"12"})
        self.assertEqual(_query_article_numbers("الفصل ٥-١"), {"5-1"})
        self.assertEqual(_query_article_numbers("سن 18 سنة"), set())


class LoaderTests(unittest.TestCase):
    def test_edge_cases(self):
        with tempfile.TemporaryDirectory() as d:
            kb = Path(d)
            arts = [{"reference": "المادة 1", "contenu": "نص أول"}]
            _write(kb / "dom" / "قانون.json", arts)
            _write(kb / "dom" / "copy.json", arts)  # byte-identical -> dropped
            _write(kb / "dom" / "empty.json", "")  # 0 bytes -> reported
            _write(kb / "dom" / "bad.json", "{not json")  # invalid -> reported
            _write(kb / "dom" / "tmpAB12.json", [{"reference": "المادة 2", "contenو": "typo key"}])
            _write(kb / "FaQ" / "f.json", [{"question": "س؟", "reponse": "ج", "categorie": "x"}, 5])
            chunks, r = load_kb(kb)
            self.assertEqual(len(chunks), 3)
            self.assertEqual(r.empty_files, ["dom/empty.json"])
            self.assertEqual(r.invalid_files, ["dom/bad.json"])
            self.assertEqual(len(r.duplicate_files), 1)
            self.assertEqual(r.skipped_entries, 1)
            self.assertEqual(r.untitled_files, ["dom/tmpAB12.json"])
            by_kind = {c.kind for c in chunks}
            self.assertEqual(by_kind, {"article", "faq"})
            untitled = next(c for c in chunks if c.source_path.endswith("tmpAB12.json"))
            self.assertFalse(untitled.title_known)
            self.assertEqual(untitled.text, "typo key")

    def test_same_article_number_in_two_docs_stays_distinct(self):
        with tempfile.TemporaryDirectory() as d:
            kb = Path(d)
            _write(kb / "a" / "A.json", [{"reference": "المادة 1", "contenu": "alpha"}])
            _write(kb / "a" / "B.json", [{"reference": "المادة 1", "contenu": "beta"}])
            chunks, _ = load_kb(kb)
            self.assertEqual(len({c.doc_id for c in chunks}), 2)
            self.assertEqual(len({c.id for c in chunks}), 2)


@unittest.skipUnless(config.KB_DIR.exists(), "real KB not present")
class RealKBTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chunks, cls.report = load_kb(config.KB_DIR)
        cls.idx = BM25Index(chunks)

    def test_exact_article_number_ranks_first(self):
        top = self.idx.search("المادة 302 مدونة الأسرة", 1)[0][1]
        self.assertEqual((top.title, top.reference), ("مدونة الأسرة", "المادة 302"))

    def test_marriage_age_found_in_family_code(self):
        hits = self.idx.search("سن أهلية الزواج", 5, kind="article")
        self.assertTrue(any(c.title == "مدونة الأسرة" and c.reference == "المادة 19" for _, c in hits))

    def test_french_query_hits_french_faq(self):
        hits = self.idx.search("délai de préavis licenciement", 3, kind="faq")
        self.assertTrue(hits and hits[0][1].lang == "fr")

    def test_domain_filter(self):
        hits = self.idx.search("الزواج", 10, domain="المادة الأسرية")
        self.assertTrue(hits and all(c.domain == "المادة الأسرية" for _, c in hits))

    def test_get_verifies_citation(self):
        c = next(c for c in self.idx.chunks if c.title == "مدونة الأسرة" and c.reference == "المادة 19")
        self.assertEqual(self.idx.get(c.doc_id, "المادة 19"), [c])
        self.assertEqual(self.idx.get(c.doc_id, "المادة 99999"), [])

    def test_no_chunk_is_empty_and_ids_unique(self):
        ids = [c.id for c in self.idx.chunks]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(c.text.strip() for c in self.idx.chunks))


if __name__ == "__main__":
    unittest.main()
