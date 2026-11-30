from chatbot.preprocessing import normalize


def test_normalize_lowercases_and_strips():
    assert normalize("  HELLO there!  ") == "hello there"


def test_normalize_collapses_whitespace():
    assert normalize("how   much?") == "how much"


def test_normalize_fuses_hyphenated_compounds():
    assert normalize("Wi-Fi") == "wifi"
    assert normalize("Do you have Wi-Fi?") == "do you have wifi"


def test_normalize_corrects_common_misspellings():
    assert normalize("I need accomodation") == "i need accommodation"
    assert normalize("reservetion please") == "reservation please"
    assert normalize("bokking a room") == "booking a room"


def test_normalize_corrects_plural_to_singular_keyword_form():
    assert normalize("What attractions are nearby?") == "what attraction are nearby"
    assert normalize("Do you have any rooms?") == "do you have any room"
    assert normalize("Can I see the prices?") == "can i see the price"


def test_normalize_corrects_singular_to_plural_keyword_form():
    # The seeded keyword is "facilities" (plural); a guest asking about a
    # single "facility" should still normalize to the form that's seeded.
    assert normalize("Is there a facility for meetings?") == (
        "is there a facilities for meetings"
    )


def test_normalize_plural_correction_does_not_affect_already_singular_words():
    # A naive "strip trailing s" rule would corrupt "address" -> "addres";
    # the curated map must leave already-correct singular keywords alone.
    assert normalize("What is your address?") == "what is your address"
    assert normalize("Is there a bar?") == "is there a bar"


def test_normalize_corrects_kiswahili_hotel_loanword():
    assert normalize("Hoteli ina huduma gani?") == "hotel ina huduma gani"
