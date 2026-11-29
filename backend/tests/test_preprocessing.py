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
