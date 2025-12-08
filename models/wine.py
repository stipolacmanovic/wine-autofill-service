from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from sqlalchemy.sql import func
from datetime import datetime
from db.base import Base


class Wine(Base):
    __tablename__ = "wines"

    id = Column(Integer, primary_key=True)
    display_label = Column(String, nullable=False)
    producer = Column(String)
    wine_name = Column(String)
    vintage = Column(Integer)
    country = Column(String)
    region = Column(String)
    appellation = Column(String)
    style = Column(String)
    colour = Column(String)
    sweetness = Column(String)
    sparkling = Column(Boolean, default=False)
    grapes = Column(JSON)  # Store as JSON: [{"name": "Sangiovese", "percentage": 80}, ...]
    abv = Column(Float)
    notes = Column(Text, nullable=True)
    source = Column(String, default="web+llm")
    confidence = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

