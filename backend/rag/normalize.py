"""Text normalisation + tokenisation for Arabic / French / Darija (Latin or Arabic script)."""
from __future__ import annotations

import re
import unicodedata

_ARABIC_DIACRITICS = re.compile("[ً-ْٰۖ-ۭـ]")  # harakat, superscript alef, tatweel
_ARABIC_INDIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_LETTER_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_TOKEN = re.compile(r"[\w]+", re.UNICODE)
_AR_PREFIXES = ("وال", "فال", "بال", "كال", "لل", "ال")
_ARABIC_CHAR = re.compile("[؀-ۿ]")


def normalize(text: str) -> str:
    """Lowercase, strip diacritics/accents, unify Arabic letter variants and digits."""
    text = text.translate(_ARABIC_INDIC_DIGITS)
    text = _ARABIC_DIACRITICS.sub("", text)
    text = text.translate(_LETTER_MAP)
    # Strip Latin accents (é -> e) without touching Arabic letters.
    text = "".join(
        c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)
    )
    return text.lower()


def _light_stem(tok: str) -> str:
    if _ARABIC_CHAR.search(tok):
        for p in _AR_PREFIXES:
            if tok.startswith(p) and len(tok) - len(p) >= 3:
                return tok[len(p):]
    return tok


def tokenize(text: str) -> list[str]:
    return [_light_stem(t) for t in _TOKEN.findall(normalize(text))]


def detect_lang(text: str) -> str:
    """Crude script-based detection: 'ar' if mostly Arabic script, else 'fr'."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "ar"
    arabic = sum(1 for c in letters if "؀" <= c <= "ۿ")
    return "ar" if arabic / len(letters) >= 0.5 else "fr"
