"""Phase 3 / Phase 3B knowledge base: the 10 intents from the SafariBot spec.

Weights follow the spec's own worked example (Section 4.3): keywords that
are specific to one intent score higher (3), words shared across several
intents (e.g. "hotel", "room") score lower (1), and anything in between is
2. The spec only gave weights for a few room-pricing keywords, so the rest
below are this project's own extension of that same scale, not something
the spec itself specified -- tune them once Phase 5 scoring is in use.

Phase 3B adds, per keyword:
  - "language": "en" (English), "sw" (Kiswahili) or "mixed" (a common
    code-switched expression, e.g. "bei ya room").
  - normalized_text / match_type are derived here via the same normalize()
    used on incoming messages, not hand-written, so they can never drift
    from the runtime normalization rules.

Deliberately not added: standalone ambiguous/generic words raised in the
Phase 3 audit discussion ("sasa", "nafasi") that are common Kiswahili words
with everyday meanings unrelated to tourism/hotel use -- adding them as
free-standing keywords would create false positives. They're only used
below inside multi-word phrases where context disambiguates them.
"""

from app.database.connection import Base, SessionLocal, engine
from app.database.models import Intent, Keyword
from chatbot.preprocessing import normalize

KNOWLEDGE_BASE = [
    {
        "code": "INT01",
        "name": "Greeting",
        "response": "Karibu! Welcome to Arusha Tourist Hotel. How may I make your stay more enjoyable today?",
        "keywords": {
            "habari": {"weight": 3, "language": "sw"},
            "hello": {"weight": 3, "language": "en"},
            "mambo": {"weight": 3, "language": "sw"},
            "hi": {"weight": 3, "language": "en"},
            # Phase 8B.2 gap closure: casual English greeting synonyms,
            # weighted like "hi"/"hello" since each is a specific,
            # unambiguous greeting word with no other meaning in this
            # context (whole-token matching means "yo" can't match inside
            # "yoga", nor "sup" inside "soup" -- see test_vocabulary_gap_closure.py).
            "yo": {"weight": 3, "language": "en"},
            "sup": {"weight": 3, "language": "en"},
            "good morning": {"weight": 2, "language": "en"},
            "good afternoon": {"weight": 2, "language": "en"},
            "good evening": {"weight": 2, "language": "en"},
            "hujambo": {"weight": 3, "language": "sw"},
            "shikamoo": {"weight": 2, "language": "sw"},
            "vipi": {"weight": 2, "language": "sw"},
        },
    },
    {
        "code": "INT02",
        "name": "Accommodation",
        "response": "We'd be delighted to help you find the right room. Arusha Tourist Hotel offers three categories: the Garden View Room, Deluxe Double Room and Executive Suite, each with an en-suite bathroom and complimentary Wi-Fi. I'm happy to share pricing or reservation details whenever you're ready.",
        "keywords": {
            "hotel": {"weight": 1, "language": "en"},
            "lodge": {"weight": 3, "language": "en"},
            "accommodation": {"weight": 2, "language": "en"},
            "stay": {"weight": 2, "language": "en"},
            "guest house": {"weight": 2, "language": "en"},
            "guesthouse": {"weight": 2, "language": "en"},
            "hostel": {"weight": 2, "language": "en"},
            "resort": {"weight": 2, "language": "en"},
            "makazi": {"weight": 2, "language": "sw"},
            "nyumba ya wageni": {"weight": 2, "language": "sw"},
            # Phase 8B.7, QA-review gap closure: "room" was only ever an
            # INT03 (Pricing) keyword, so a bare "room"/"rooms" question
            # resolved to room rates rather than accommodation info. Added
            # here at the same "fairly specific" weight as this intent's
            # other room-type words (not weight 3 -- it's still shared with
            # INT03's own "room", just no longer *only* Pricing's). INT03's
            # "room" (weight 1) is unchanged, so a message dominated by real
            # pricing words (price/cost/how much) still resolves to Pricing
            # alone -- see decision_engine.SECONDARY_SCORE_RATIO.
            "room": {"weight": 2, "language": "en"},
        },
    },
    {
        "code": "INT03",
        "name": "Pricing Inquiry",
        "response": "Of course! Our room rates are: Garden View Room from $90/night, Deluxe Double Room from $130/night, and Executive Suite from $190/night. I'd be glad to help with the next step whenever you are.",
        "keywords": {
            "price": {"weight": 3, "language": "en"},
            "cost": {"weight": 3, "language": "en"},
            "how much": {"weight": 3, "language": "en"},
            "bei": {"weight": 3, "language": "sw"},
            "gharama": {"weight": 3, "language": "sw"},
            "room": {"weight": 1, "language": "en"},
            # Phase 8B.2 gap closure: the direct Kiswahili translation of
            # "room", mirroring that keyword's own weight/intent placement.
            "chumba": {"weight": 1, "language": "sw"},
            "rate": {"weight": 2, "language": "en"},
            "rates": {"weight": 2, "language": "en"},
            "tariff": {"weight": 2, "language": "en"},
            "charge": {"weight": 2, "language": "en"},
            "budget": {"weight": 2, "language": "en"},
            "per night": {"weight": 2, "language": "en"},
            "bei gani": {"weight": 3, "language": "sw"},
            "bei ya room": {"weight": 2, "language": "mixed"},
        },
    },
    {
        "code": "INT04",
        "name": "Reservation",
        "response": "Certainly! To reserve at Arusha Tourist Hotel, please contact our reservations desk at +255 700 000 000 or info@arushatouristhotel.example with your preferred dates, number of guests and room type, and our front desk will be happy to confirm availability.",
        "keywords": {
            "booking": {"weight": 3, "language": "en"},
            "reserve": {"weight": 3, "language": "en"},
            "reservation": {"weight": 3, "language": "en"},
            "book": {"weight": 2, "language": "en"},
            "book a room": {"weight": 2, "language": "en"},
            "make a reservation": {"weight": 2, "language": "en"},
            "weka nafasi": {"weight": 3, "language": "sw"},
            "book nafasi": {"weight": 2, "language": "mixed"},
        },
    },
    {
        "code": "INT05",
        "name": "Destinations",
        "response": "Arusha Tourist Hotel is wonderfully placed for exploring Tanzania's northern safari circuit, including the Serengeti, Ngorongoro Crater, Lake Manyara and Mount Kilimanjaro. Our front desk would be glad to recommend tours and excursions for your stay.",
        "keywords": {
            "destination": {"weight": 3, "language": "en"},
            "attraction": {"weight": 3, "language": "en"},
            "tourist": {"weight": 2, "language": "en"},
            "visit": {"weight": 1, "language": "en"},
            "places to visit": {"weight": 2, "language": "en"},
            "sightseeing": {"weight": 2, "language": "en"},
            "safari": {"weight": 2, "language": "sw"},
            "mahali pa kutembelea": {"weight": 2, "language": "sw"},
            "kivutio": {"weight": 2, "language": "sw"},
        },
    },
    {
        "code": "INT06",
        "name": "Facilities",
        "response": "We want your stay to be as comfortable as possible. Our facilities include a restaurant & bar, free Wi-Fi throughout, airport shuttle, a conference room, garden terrace, 24-hour front desk, laundry service and free parking.",
        "keywords": {
            "swimming pool": {"weight": 3, "language": "en"},
            "wifi": {"weight": 2, "language": "en"},
            "restaurant": {"weight": 2, "language": "en"},
            "facilities": {"weight": 1, "language": "en"},
            "gym": {"weight": 2, "language": "en"},
            "spa": {"weight": 2, "language": "en"},
            "parking": {"weight": 2, "language": "en"},
            "bar": {"weight": 2, "language": "en"},
            "huduma": {"weight": 1, "language": "sw"},
            "mtandao": {"weight": 2, "language": "sw"},
        },
    },
    {
        "code": "INT07",
        "name": "Transport",
        "response": "We'd be happy to help with your transport. Arusha Tourist Hotel can arrange airport transfers and local transport -- just share your flight details and we'll take care of your pick-up.",
        "keywords": {
            "airport": {"weight": 3, "language": "en"},
            "taxi": {"weight": 3, "language": "en"},
            "transfer": {"weight": 2, "language": "en"},
            "transport": {"weight": 2, "language": "en"},
            "shuttle": {"weight": 2, "language": "en"},
            "pick up": {"weight": 2, "language": "en"},
            "usafiri": {"weight": 2, "language": "sw"},
            "uwanja wa ndege": {"weight": 3, "language": "sw"},
            "gari": {"weight": 1, "language": "sw"},
        },
    },
    {
        "code": "INT08",
        "name": "Payment",
        "response": "Arusha Tourist Hotel accepts cash, major cards and mobile money, so please pay however is most convenient for you. Our front desk can confirm the currently accepted methods.",
        "keywords": {
            "payment": {"weight": 3, "language": "en"},
            "malipo": {"weight": 3, "language": "sw"},
            "cash": {"weight": 2, "language": "en"},
            "card": {"weight": 2, "language": "en"},
            "pay": {"weight": 2, "language": "en"},
            "mpesa": {"weight": 3, "language": "sw"},
            "mobile money": {"weight": 2, "language": "en"},
            "lipa": {"weight": 2, "language": "sw"},
            "bill": {"weight": 2, "language": "en"},
            "lipa kwa card": {"weight": 2, "language": "mixed"},
        },
    },
    {
        "code": "INT09",
        "name": "Contact",
        "response": "We'd love to hear from you! You can reach us at +255 700 000 000, WhatsApp +255 700 000 001, or info@arushatouristhotel.example. We're located on Serengeti Road, Arusha, Tanzania.",
        "keywords": {
            "contact": {"weight": 3, "language": "en"},
            "phone": {"weight": 3, "language": "en"},
            "email": {"weight": 3, "language": "en"},
            "address": {"weight": 2, "language": "en"},
            "number": {"weight": 1, "language": "en"},
            "call": {"weight": 2, "language": "en"},
            "simu": {"weight": 3, "language": "sw"},
            "anwani": {"weight": 2, "language": "sw"},
            "piga simu": {"weight": 2, "language": "sw"},
        },
    },
    {
        "code": "INT10",
        "name": "Goodbye",
        "response": "Asante sana -- thank you for chatting with Arusha Tourist Hotel. It's been a pleasure, and we hope to welcome you soon: safe travels!",
        "keywords": {
            "goodbye": {"weight": 3, "language": "en"},
            "kwaheri": {"weight": 3, "language": "sw"},
            "bye": {"weight": 2, "language": "en"},
            "see you": {"weight": 2, "language": "en"},
            "thank you": {"weight": 2, "language": "en"},
            "thanks": {"weight": 2, "language": "en"},
            "asante": {"weight": 2, "language": "sw"},
            "asante sana": {"weight": 2, "language": "sw"},
            "baadaye": {"weight": 2, "language": "sw"},
        },
    },
]


def seed_knowledge_base() -> None:
    """Upsert the knowledge base by intent code / keyword text.

    Deliberately not delete-all-then-reinsert: upserting preserves each
    existing Intent and Keyword row (same database id) across repeated
    runs, which is required for INT03's rename to keep its existing id
    and relationships, and means re-running this to add vocabulary never
    touches rows it isn't changing.
    """
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        for entry in KNOWLEDGE_BASE:
            intent = session.query(Intent).filter_by(code=entry["code"]).one_or_none()
            if intent is None:
                intent = Intent(code=entry["code"], name=entry["name"], response=entry["response"])
                session.add(intent)
            else:
                intent.name = entry["name"]
                intent.response = entry["response"]

            existing_keywords = {kw.text: kw for kw in intent.keywords}
            for text, meta in entry["keywords"].items():
                normalized = normalize(text)
                match_type = "phrase" if " " in normalized else "token"
                keyword = existing_keywords.get(text)
                if keyword is None:
                    keyword = Keyword(text=text)
                    intent.keywords.append(keyword)
                keyword.weight = meta["weight"]
                keyword.language = meta["language"]
                keyword.normalized_text = normalized
                keyword.match_type = match_type
                keyword.is_active = True
        session.commit()
    finally:
        session.close()


if __name__ == "__main__":
    seed_knowledge_base()
    total_keywords = sum(len(entry["keywords"]) for entry in KNOWLEDGE_BASE)
    print(f"Seeded {len(KNOWLEDGE_BASE)} intents, {total_keywords} keywords.")
