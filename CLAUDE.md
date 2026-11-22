# AL-MOUSTACHAR: project notes for Claude

Multi-agent Moroccan legal assistant (see `cahier_des_charges_al_moustachar.md`). Knowledge base = JSON folder `data loi maroc/`, used as a **local file-based RAG** (no vector DB). Code in `backend/`, scripts in `scripts/`, tests in `tests/`.

## KB issues the user will fix by hand (do NOT auto-fix, guess titles, or delete)

Re-run `python scripts/rag_cli.py build` to see the live report. Paths are relative to `data loi maroc/`.

### 0-byte files (6): need re-exporting
- `المادة الاجتماعية/مرسوم بتحديد مبلغ الحد الأدنى القانوني للأجر في الصناعة والتجارة والمهن الحرة الفلاحية.json`
- `المادة الاجتماعية/مرسوم بتحديد مبلغ الحد الأدنى القانوني للأجر في النشاطات الفلاحية وغير الفلاحية.json`
- `المادة الاجتماعية/مرسوم بتطبيق أحكام القانون رقم 45.18 المتعلق بتنظيم مهنة العاملات والعاملين الاجتماعين.json`
- `المادة الاجتماعية/مرسوم برفع مبالغ الإيرادات الممنوحة للمصابين بحوادث الشغل والأمراض المهنية أو لذوي حقوقهم.json`
- `المادة الاجتماعية/مرسوم رقم 2.10.319 بشأن التعريفة المطبقة على تأسيس الإيرادات الممنوحة تعويضا عن حوادث الشغل.json`
- `المهن القانونية والقضائية/مرسوم بتفويض السلطة إلى وزير العدل لتحديد تعريفات عقود المفوضين القضائيين وعقود الموثقين العبرية.json`

### Untitled laws saved as `tmpXXXX.json` (25): need renaming to the real law title
Indexed with `title_known=False` and shown as "نص غير معنون (tmpXXXX)". Rename = the filename becomes the title.
- KB root: `tmp77AA.json`, `tmp9286.json`, `tmp9F69.json` (near-copies, not identical, of the same-named files in `السلطة القضائية/`; keep one), `tmpB118.json` (= Code of Criminal Procedure, 914 articles)
- `التنظيم القضائي/`: tmp1443, tmp4B75, tmp5CEE, tmp71D6, tmp8912, tmpB5E9, tmpFDB7
- `السلطة القضائية/`: tmp20F8, tmp77AA, tmp7817, tmp9286, tmp9F69, tmpEB5A, tmpF632
- `القوانين التنظيمية/`: tmpC6EC
- `المادة التجارية/`: tmp6155, tmp78F0, tmpEA21
- `المهن القانونية والقضائية/`: tmp1DBC
- `النصوص المتعلقة بالماء/`: tmp392C
- `النصوص المنظمة للسير/`: tmpAFE

### Byte-identical duplicates (3): the second file is skipped by the loader; the content is probably mislabeled
- `المادة الإدارية/تبسيط المساطر والإجراءات الإدارية.json` == `الميثاق الوطني للاتمركز الإداري.json`
- `المهن القانونية والقضائية/قرار مشترك لوزير العدل والحريات ووزير الاقتصاد والمالية رقم 2444.12.json` == `قرار لوزير العدل رقم 980.09 بتحديد معايير انتقال العدول.json`
- `النصوص المتعلقة بالماء/مرسوم يتعلق بالمخطط الوطني للماء…` == `مرسوم رقم 2.97.414 يتعلق بكيفيات تحديد وتحصيل الإتاوة…`

### Other
- `المادة الأسرية/مدونة الأسرة.json` has 399 articles; the cahier says 1 506. The cahier figure is probably wrong, or the KB is incomplete.
- 5 entries use the typo key `contenو` (Arabic waw) instead of `contenu`; the loader tolerates it. Fix at the source when convenient.

## Conventions
- Never invent legal citations: every cited article must exist in the retrieved chunks (`BM25Index.get`).
- Run tests: `python -m unittest discover -s tests`. On Windows, Arabic output needs UTF-8 (`PYTHONUTF8=1` or `sys.stdout.reconfigure`).
- Secrets live in `.env` (git-ignored); never commit keys.
