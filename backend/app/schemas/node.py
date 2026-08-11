from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class EdgeNodeBase(BaseModel):
    node_id: str
    device: str
    esp32_id: Optional[str] = None
    ip: str
    status: str
    physical_status: str
    cyber_status: str
    model_version: str
    federation_round: int
    packets_sec: Optional[float] = 0.0
    cpu_usage: Optional[float] = 0.0
    memory_usage: Optional[float] = 0.0
    vibration: Optional[float] = 0.0
    temperature: Optional[float] = 0.0
    humidity: Optional[float] = 0.0

class EdgeNodeCreate(EdgeNodeBase):
    last_seen: datetime

class EdgeNode(EdgeNodeBase):
    last_seen: datetime

    class Config:
        from_attributes = True
