from chatbot.intent_recognition import KeywordEntry, extract_keyword_matches, extract_keywords


def test_extract_keywords_splits_on_whitespace():
    assert extract_keywords("how much cost") == ["how", "much", "cost"]


def test_extract_keyword_matches_finds_single_token_keyword():
    keywords = [KeywordEntry("INT06", "wifi", "wifi", 2, "Facilities response")]
    matches = extract_keyword_matches("do you have wifi", keywords)
    assert len(matches) == 1
    assert matches[0].intent_code == "INT06"
    assert matches[0].keyword_text == "wifi"
    assert matches[0].weight == 2
    assert matches[0].intent_response == "Facilities response"


def test_extract_keyword_matches_finds_multi_word_phrase():
    keywords = [KeywordEntry("INT03", "how much", "how much", 3, "Pricing response")]
    matches = extract_keyword_matches("how much is a room", keywords)
    assert len(matches) == 1
    assert matches[0].keyword_text == "how much"


def test_extract_keyword_matches_rejects_partial_word_overlap():
    # "see you" must not match inside "see your" -- token subsequence, not
    # raw substring (which would wrongly match: "see your"[:7] == "see you").
    keywords = [KeywordEntry("INT10", "see you", "see you", 2, "Goodbye response")]
    assert extract_keyword_matches("i see your friend", keywords) == []


def test_extract_keyword_matches_finds_multiple_intents():
    keywords = [
        KeywordEntry("INT04", "book", "book", 2, "Reservation response"),
        KeywordEntry("INT07", "taxi", "taxi", 3, "Transport response"),
    ]
    matches = extract_keyword_matches("can i book a taxi", keywords)
    assert {m.intent_code for m in matches} == {"INT04", "INT07"}


def test_extract_keyword_matches_returns_empty_for_no_overlap():
    keywords = [KeywordEntry("INT01", "hello", "hello", 3, "Greeting response")]
    assert extract_keyword_matches("the weather is nice today", keywords) == []
