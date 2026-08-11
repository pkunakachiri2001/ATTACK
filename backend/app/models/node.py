from sqlalchemy import Column, Integer, String, Float, DateTime
from app.models.base import Base
import datetime

class Node(Base):
    __tablename__ = "nodes"

    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(String, unique=True, index=True)
    device = Column(String)
    esp32_id = Column(String, nullable=True)
    ip = Column(String)
    status = Column(String)
    physical_status = Column(String)
    cyber_status = Column(String)
    model_version = Column(String)
    federation_round = Column(Integer)
    packets_sec = Column(Float, default=0.0)
    cpu_usage = Column(Float, default=0.0)
    memory_usage = Column(Float, default=0.0)
    vibration = Column(Float, default=0.0)
    temperature = Column(Float, default=0.0)
    humidity = Column(Float, default=0.0)
    last_seen = Column(DateTime, default=datetime.datetime.utcnow)
