from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.node import Node as NodeModel
from app.schemas.node import EdgeNode

router = APIRouter()

@router.get("/", response_model=List[EdgeNode])
def get_nodes(db: Session = Depends(get_db)):
    nodes = db.query(NodeModel).all()
    return nodes

@router.get("/{node_id}", response_model=EdgeNode)
def get_node(node_id: str, db: Session = Depends(get_db)):
    node = db.query(NodeModel).filter(NodeModel.node_id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return node
