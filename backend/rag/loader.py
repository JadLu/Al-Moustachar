"""Load the JSON knowledge base into uniform chunks, reporting every anomaly.

KB facts this handles (verified on the real data):
  * legal texts are lists of {"reference", "contenu"}; the document title is the *filename*;
  * FAQ files are lists of {"question", "reponse", ...} with varying extra keys;
  * some entries use the typo key "contenو" (Arabic waw instead of "u");
  * some files are 0 bytes, some are byte-identical copies under different names;
  * ~21 real laws are stored under temp names (tmpXXXX.json) so their title is unknown.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .normalize import detect_lang

_TMP_NAME = re.compile(r"^tmp[0-9A-Fa-f]+$")
_TEXT_KEYS = ("contenu", "contenو")  # second one is a typo present in the data


@dataclass
class Chunk:
    id: str
    doc_id: str
    kind: str  # "article" | "faq"
    domain: str  # top-level KB folder, e.g. "المادة الأسرية"
    title: str
    title_known: bool
    reference: str | None  # e.g. "المادة 302"
    text: str
    lang: str
    source_path: str  # POSIX path relative to KB root
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class BuildReport:
    files_seen: int = 0
    files_loaded: int = 0
    chunks: int = 0
    empty_files: list[str] = field(default_factory=list)
    invalid_files: list[str] = field(default_factory=list)
    duplicate_files: list[tuple[str, str]] = field(default_factory=list)  # (skipped, kept)
    untitled_files: list[str] = field(default_factory=list)
    skipped_entries: int = 0
    kb_fingerprint: str = ""


def _file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _preference(rel: Path) -> tuple:
    """Lower sorts first = preferred copy when files are byte-identical."""
    return (bool(_TMP_NAME.match(rel.stem)), len(rel.parts) == 1, str(rel))


def _entry_text(entry: dict) -> str | None:
    for k in _TEXT_KEYS:
        v = entry.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def load_kb(kb_dir: Path) -> tuple[list[Chunk], BuildReport]:
    kb_dir = Path(kb_dir)
    report = BuildReport()
    files = sorted(p for p in kb_dir.rglob("*.json") if p.is_file())
    report.files_seen = len(files)

    # 1) classify files: empty / duplicate / usable
    by_hash: dict[str, list[Path]] = {}
    for p in files:
        rel = p.relative_to(kb_dir).as_posix()
        if p.stat().st_size == 0:
            report.empty_files.append(rel)
            continue
        by_hash.setdefault(_file_sha(p), []).append(p)

    keep: list[tuple[Path, str]] = []
    for sha, group in by_hash.items():
        group.sort(key=lambda p: _preference(p.relative_to(kb_dir)))
        keep.append((group[0], sha))
        for dup in group[1:]:
            report.duplicate_files.append(
                (dup.relative_to(kb_dir).as_posix(), group[0].relative_to(kb_dir).as_posix())
            )
    keep.sort(key=lambda t: t[0].relative_to(kb_dir).as_posix())

    # 2) parse
    chunks: list[Chunk] = []
    for path, sha in keep:
        rel = path.relative_to(kb_dir)
        rel_s = rel.as_posix()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            report.invalid_files.append(rel_s)
            continue
        if not isinstance(data, list):
            report.invalid_files.append(rel_s)
            continue

        domain = rel.parts[0] if len(rel.parts) > 1 else "root"
        title_known = not _TMP_NAME.match(rel.stem)
        title = rel.stem if title_known else f"نص غير معنون ({rel.stem})"
        if not title_known:
            report.untitled_files.append(rel_s)
        doc_id = hashlib.sha1(rel_s.encode("utf-8")).hexdigest()[:12]
        report.files_loaded += 1

        for i, entry in enumerate(data):
            if not isinstance(entry, dict):
                report.skipped_entries += 1
                continue
            text = _entry_text(entry)
            ref = entry.get("reference")
            if text and isinstance(ref, str):
                kind, reference, body, extra = "article", ref.strip(), text, {}
            elif isinstance(entry.get("question"), str) and isinstance(entry.get("reponse"), str):
                kind, reference = "faq", None
                body = f"{entry['question'].strip()}\n{entry['reponse'].strip()}"
                extra = {k: v for k, v in entry.items() if k not in ("question", "reponse") and isinstance(v, str)}
                extra["question"] = entry["question"].strip()
            else:
                report.skipped_entries += 1
                continue
            chunks.append(
                Chunk(
                    id=f"{doc_id}:{i}", doc_id=doc_id, kind=kind, domain=domain, title=title,
                    title_known=title_known, reference=reference, text=body,
                    lang=detect_lang(body), source_path=rel_s, extra=extra,
                )
            )

    report.chunks = len(chunks)
    report.kb_fingerprint = kb_fingerprint(kb_dir)
    return chunks, report


def kb_fingerprint(kb_dir: Path) -> str:
    """Hash of every KB file's relative path + bytes (no JSON parsing); changes iff the KB changes."""
    kb_dir = Path(kb_dir)
    h = hashlib.sha256()
    for p in sorted(p for p in kb_dir.rglob("*.json") if p.is_file()):
        h.update(p.relative_to(kb_dir).as_posix().encode("utf-8"))
        h.update(_file_sha(p).encode())
    return h.hexdigest()
