from sqlalchemy import Column, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.connection import Base


class Intent(Base):
    __tablename__ = "intents"

    id = Column(Integer, primary_key=True)
    code = Column(String(10), unique=True, nullable=False)
    name = Column(String(50), unique=True, nullable=False)
    response = Column(Text, nullable=False)

    keywords = relationship(
        "Keyword", back_populates="intent", cascade="all, delete-orphan"
    )


class Keyword(Base):
    __tablename__ = "keywords"
    __table_args__ = (UniqueConstraint("intent_id", "text", name="uq_intent_keyword"),)

    id = Column(Integer, primary_key=True)
    intent_id = Column(Integer, ForeignKey("intents.id"), nullable=False)
    text = Column(String(50), nullable=False)
    weight = Column(Integer, nullable=False, default=1)

    intent = relationship("Intent", back_populates="keywords")
