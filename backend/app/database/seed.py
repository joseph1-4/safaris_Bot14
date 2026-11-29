"""Phase 3 knowledge base: the 10 intents from the SafariBot spec.

Weights follow the spec's own worked example (Section 4.3): keywords that
are specific to one intent score higher (3), words shared across several
intents (e.g. "hotel", "room") score lower (1), and anything in between is
2. The spec only gave weights for a few room-pricing keywords, so the rest
below are this project's own extension of that same scale, not something
the spec itself specified -- tune them once Phase 5 scoring is in use.
"""

from app.database.connection import Base, SessionLocal, engine
from app.database.models import Intent, Keyword

KNOWLEDGE_BASE = [
    {
        "code": "INT01",
        "name": "Greeting",
        "response": "Welcome to SafariBot! How can I help you?",
        "keywords": {"habari": 3, "hello": 3, "mambo": 3, "hi": 3},
    },
    {
        "code": "INT02",
        "name": "Accommodation",
        "response": "We provide accommodation information and available room categories.",
        "keywords": {"hotel": 1, "lodge": 3, "accommodation": 2, "stay": 2},
    },
    {
        "code": "INT03",
        "name": "Room pricing",
        "response": "Our sample room prices depend on the selected room category.",
        "keywords": {
            "price": 3,
            "cost": 3,
            "how much": 3,
            "bei": 3,
            "gharama": 3,
            "room": 1,
        },
    },
    {
        "code": "INT04",
        "name": "Reservation",
        "response": "You can contact our reservations desk to make a booking.",
        "keywords": {"booking": 3, "reserve": 3, "reservation": 3, "book": 2},
    },
    {
        "code": "INT05",
        "name": "Destinations",
        "response": "We can provide information about nearby tourist attractions.",
        "keywords": {"destination": 3, "attraction": 3, "tourist": 2, "visit": 1},
    },
    {
        "code": "INT06",
        "name": "Facilities",
        "response": "Please check our facilities information for available services.",
        "keywords": {
            "swimming pool": 3,
            "wifi": 2,
            "restaurant": 2,
            "facilities": 1,
        },
    },
    {
        "code": "INT07",
        "name": "Transport",
        "response": "We provide information about airport transfer arrangements.",
        "keywords": {"airport": 3, "taxi": 3, "transfer": 2, "transport": 2},
    },
    {
        "code": "INT08",
        "name": "Payment",
        "response": "Our sample payment methods include cash and mobile money.",
        "keywords": {"payment": 3, "malipo": 3, "cash": 2, "card": 2, "pay": 2},
    },
    {
        "code": "INT09",
        "name": "Contact",
        "response": "Please refer to our sample contact information.",
        "keywords": {"contact": 3, "phone": 3, "email": 3, "address": 2},
    },
    {
        "code": "INT10",
        "name": "Goodbye",
        "response": "Thank you for visiting SafariBot. Have a wonderful day!",
        "keywords": {"goodbye": 3, "kwaheri": 3, "bye": 2, "see you": 2},
    },
]


def seed_knowledge_base() -> None:
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        session.query(Keyword).delete()
        session.query(Intent).delete()
        for entry in KNOWLEDGE_BASE:
            intent = Intent(
                code=entry["code"], name=entry["name"], response=entry["response"]
            )
            intent.keywords = [
                Keyword(text=text, weight=weight)
                for text, weight in entry["keywords"].items()
            ]
            session.add(intent)
        session.commit()
    finally:
        session.close()


if __name__ == "__main__":
    seed_knowledge_base()
    print(f"Seeded {len(KNOWLEDGE_BASE)} intents.")
