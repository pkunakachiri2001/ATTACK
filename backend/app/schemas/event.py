from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class EventBase(BaseModel):
    timestamp: datetime
    node_id: str
    category: str
    severity: str
    event_desc: str
    prediction: Optional[str] = None
    confidence: Optional[float] = None
    status: str

class EventCreate(EventBase):
    pass

class Event(EventBase):
    id: int

    class Config:
        from_attributes = True
