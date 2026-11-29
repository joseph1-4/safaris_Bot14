"""Single source of truth for text normalization.

Used identically for incoming chat messages (response_generator.py) and for
knowledge-base keywords (seed.py, migrate_phase3b.py), so what's stored and
what's matched against are guaranteed to go through the same rules.
"""

import re

_HYPHEN_BETWEEN_WORDS = re.compile(r"(?<=\w)-(?=\w)")
_NON_WORD = re.compile(r"[^\w\s]")
_WHITESPACE = re.compile(r"\s+")

# Common misspellings of words already in the knowledge base. Keyed on the
# misspelling, not the correct form, so normalize() can substitute in place.
_SPELLING_CORRECTIONS = {
    "accomodation": "accommodation",
    "acommodation": "accommodation",
    "reservetion": "reservation",
    "reservaton": "reservation",
    "bokking": "booking",
    "resturant": "restaurant",
    "restarant": "restaurant",
    "kwahery": "kwaheri",
}


def normalize(text: str) -> str:
    text = text.strip().lower()
    # Fuse hyphenated compounds ("Wi-Fi" -> "wifi") instead of splitting them
    # into separate tokens -- the seeded keyword is the fused form.
    text = _HYPHEN_BETWEEN_WORDS.sub("", text)
    text = _NON_WORD.sub(" ", text)
    text = _WHITESPACE.sub(" ", text).strip()
    words = [_SPELLING_CORRECTIONS.get(word, word) for word in text.split()]
    return " ".join(words)
