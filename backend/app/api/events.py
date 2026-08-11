from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.event import Event as EventModel
from app.schemas.event import Event

router = APIRouter()

@router.get("/", response_model=List[Event])
def get_events(
    skip: int = 0, limit: int = 100, 
    node_id: Optional[str] = None, 
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(EventModel)
    if node_id:
        query = query.filter(EventModel.node_id == node_id)
    if category:
        query = query.filter(EventModel.category == category)
    events = query.order_by(EventModel.timestamp.desc()).offset(skip).limit(limit).all()
    return events
