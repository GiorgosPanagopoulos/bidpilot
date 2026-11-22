"""Loose word matching for Greek and English free text.

TED titles and descriptions inflect the same words a supplier lists as capabilities
("ανάπτυξη λογισμικού" vs "ανάπτυξης λογισμικού"), so exact substrings miss them.
"""

from __future__ import annotations

import re
import unicodedata

_WORD = re.compile(r"\w+", re.UNICODE)
_MIN_WORD = 3


def _fold(text: str) -> str:
    stripped = "".join(
        c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn"
    )
    return stripped.replace("ς", "σ")


def _stem(word: str) -> str:
    # drop up to three trailing letters, never below four
    return word[: max(4, len(word) - 3)] if len(word) > 4 else word


def words(text: str) -> list[str]:
    return [w for w in _WORD.findall(_fold(text)) if len(w) >= _MIN_WORD]


def phrase_in(phrase: str, text_words: list[str]) -> bool:
    """True when every meaningful word of the phrase appears, in any inflection."""
    stems = [_stem(w) for w in words(phrase)]
    return bool(stems) and all(any(t.startswith(s) for t in text_words) for s in stems)
