from chatbot.preprocessing import normalize


def test_normalize_lowercases_and_strips():
    assert normalize("  HELLO there!  ") == "hello there"


def test_normalize_collapses_whitespace():
    assert normalize("how   much?") == "how much"
