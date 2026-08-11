from sqlalchemy import Column, Integer, String, Float, DateTime
from app.models.base import Base
import datetime

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    node_id = Column(String, index=True)
    category = Column(String)
    severity = Column(String)
    event_desc = Column(String)
    prediction = Column(String, nullable=True)
    confidence = Column(Float, nullable=True)
    status = Column(String)
