from chatbot.intent_recognition import extract_keywords


def test_extract_keywords_splits_on_whitespace():
    assert extract_keywords("how much cost") == ["how", "much", "cost"]
