"""Text normalization, segmentation, word counting, and language detection.

Arabic-aware: handles tatweel, diacritics, Arabic punctuation, and mixed
Arabic/English text. Invisible characters are counted before they are removed,
because their presence is itself a signal (see structure.py).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Zero-width, bidi-control, and other invisible code points.
INVISIBLE_CHARS = {
    "​": "ZERO WIDTH SPACE",
    "‌": "ZERO WIDTH NON-JOINER",
    "‍": "ZERO WIDTH JOINER",
    "⁠": "WORD JOINER",
    "﻿": "ZERO WIDTH NO-BREAK SPACE",
    "­": "SOFT HYPHEN",
    "᠎": "MONGOLIAN VOWEL SEPARATOR",
    "‪": "LRE",
    "‫": "RLE",
    "‬": "PDF",
    "‭": "LRO",
    "‮": "RLO",
    "⁦": "LRI",
    "⁧": "RLI",
    "⁨": "FSI",
    "⁩": "PDI",
    "‎": "LRM",
    "‏": "RLM",
    "؜": "ALM",
}
# Directional marks that legitimately appear in mixed Arabic/English text.
BENIGN_BIDI = {"‎", "‏", "؜"}

# Unusual space characters sometimes left by generators or copy/paste.
ODD_SPACES = {" ", " ", " ", " ", " ", "　"}

ARABIC_DIACRITICS = re.compile(r"[ً-ٰٟۖ-ۭ]")
TATWEEL = "ـ"
ARABIC_LETTER = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]")
LATIN_LETTER = re.compile(r"[A-Za-zÀ-ɏ]")
WORD = re.compile(r"[\w؀-ۿݐ-ݿࢠ-ࣿ]+(?:['’][\w]+)?", re.UNICODE)
SENTENCE_END = re.compile(r"(?<=[.!?؟。])\s+|(?<=[.!?؟])(?=[؀-ۿA-Z])|\n+")
PARAGRAPH_SPLIT = re.compile(r"\n\s*\n+")


@dataclass(frozen=True)
class NormalizedText:
    text: str
    invisible_counts: dict[str, int]
    odd_space_count: int


def normalize(raw: str) -> NormalizedText:
    """Normalize to NFC, strip invisible characters (counting them), unify whitespace.

    NFC (not NFKC) keeps Arabic presentation semantics intact while composing
    combining sequences. Diacritics are kept here; analysis code strips them.
    """
    counts: dict[str, int] = {}
    for ch in raw:
        if ch in INVISIBLE_CHARS:
            counts[INVISIBLE_CHARS[ch]] = counts.get(INVISIBLE_CHARS[ch], 0) + 1
    odd = sum(raw.count(ch) for ch in ODD_SPACES)
    text = unicodedata.normalize("NFC", raw)
    text = "".join(ch for ch in text if ch not in INVISIBLE_CHARS)
    for ch in ODD_SPACES:
        text = text.replace(ch, " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return NormalizedText(text=text.strip(), invisible_counts=counts, odd_space_count=odd)


def strip_for_analysis(text: str) -> str:
    """Remove tatweel and Arabic diacritics; unify common Arabic letter variants."""
    text = text.replace(TATWEEL, "")
    text = ARABIC_DIACRITICS.sub("", text)
    text = re.sub("[إأآٱ]", "ا", text)
    text = text.replace("ى", "ي")
    return text


def words(text: str) -> list[str]:
    return WORD.findall(text)


def count_words(text: str) -> int:
    return len(words(text))


def paragraphs(text: str) -> list[str]:
    parts = [p.strip() for p in PARAGRAPH_SPLIT.split(text) if p.strip()]
    if len(parts) == 1 and "\n" in parts[0]:
        # Single newlines as paragraph breaks when there are no blank lines.
        lines = [ln.strip() for ln in parts[0].split("\n") if ln.strip()]
        if len(lines) > 1:
            return lines
    return parts


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_END.split(text) if s and len(words(s)) > 0]


def detect_language(text: str) -> str:
    """Return 'ar', 'en', or 'mixed' by letter-script ratio."""
    ar = len(ARABIC_LETTER.findall(text))
    la = len(LATIN_LETTER.findall(text))
    total = ar + la
    if total == 0:
        return "en"
    share = ar / total
    if share >= 0.8:
        return "ar"
    if share <= 0.2:
        return "en"
    return "mixed"
