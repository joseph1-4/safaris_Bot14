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

# Phase 8A: a curated, word-for-word plural/alternate-form map, keyed on the
# form a guest might type and valued on whatever form is actually seeded as
# a keyword -- e.g. "attractions" -> "attraction" because the keyword is
# singular, but "facility" -> "facilities" because that keyword is plural.
# Deliberately NOT a general stemmer/pluralizer: every entry is a specific,
# reviewed word pair tied to an existing keyword, so normalize() can never
# merge two different, unrelated words together (the risk with a blanket
# "strip trailing s" rule -- it would also corrupt "address" -> "addres").
_PLURAL_CORRECTIONS = {
    "hotels": "hotel",
    "lodges": "lodge",
    "resorts": "resort",
    "hostels": "hostel",
    "rooms": "room",
    "prices": "price",
    "costs": "cost",
    "charges": "charge",
    "tariffs": "tariff",
    "bookings": "booking",
    "reservations": "reservation",
    "destinations": "destination",
    "attractions": "attraction",
    "tourists": "tourist",
    "visits": "visit",
    "safaris": "safari",
    "pools": "pool",
    "restaurants": "restaurant",
    "gyms": "gym",
    "spas": "spa",
    "bars": "bar",
    "facility": "facilities",
    "airports": "airport",
    "taxis": "taxi",
    "transfers": "transfer",
    "shuttles": "shuttle",
    "payments": "payment",
    "cards": "card",
    "bills": "bill",
    "contacts": "contact",
    "phones": "phone",
    "emails": "email",
    "addresses": "address",
    "numbers": "number",
    "calls": "call",
    # Kiswahili: "hoteli" is the standard loanword for "hotel", not a guess.
    "hoteli": "hotel",
}


def _correct_word(word: str) -> str:
    if word in _SPELLING_CORRECTIONS:
        return _SPELLING_CORRECTIONS[word]
    if word in _PLURAL_CORRECTIONS:
        return _PLURAL_CORRECTIONS[word]
    return word


def normalize(text: str) -> str:
    text = text.strip().lower()
    # Fuse hyphenated compounds ("Wi-Fi" -> "wifi") instead of splitting them
    # into separate tokens -- the seeded keyword is the fused form.
    text = _HYPHEN_BETWEEN_WORDS.sub("", text)
    text = _NON_WORD.sub(" ", text)
    text = _WHITESPACE.sub(" ", text).strip()
    words = [_correct_word(word) for word in text.split()]
    return " ".join(words)
