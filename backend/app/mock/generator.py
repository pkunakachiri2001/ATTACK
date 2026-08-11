import asyncio
import random
import json
from datetime import datetime
from app.core.database import SessionLocal
from app.models.node import Node
from app.models.event import Event
from app.api.websockets import manager

nodes_initial_data = [
    {"node_id": "EDGE-01", "device": "raspberry_pi", "esp32_id": "esp32-01", "ip": "192.168.1.21", "status": "online", "physical_status": "normal", "cyber_status": "normal", "model_version": "v0.4", "federation_round": 4, "packets_sec": 12.0, "cpu_usage": 15.0, "memory_usage": 45.0, "vibration": 0.5, "temperature": 24.0, "humidity": 40.0},
    {"node_id": "EDGE-02", "device": "raspberry_pi", "esp32_id": "esp32-02", "ip": "192.168.1.22", "status": "online", "physical_status": "normal", "cyber_status": "normal", "model_version": "v0.4", "federation_round": 4, "packets_sec": 15.0, "cpu_usage": 20.0, "memory_usage": 50.0, "vibration": 0.6, "temperature": 25.0, "humidity": 42.0},
    {"node_id": "EDGE-03", "device": "raspberry_pi", "esp32_id": "esp32-03", "ip": "192.168.1.23", "status": "online", "physical_status": "normal", "cyber_status": "normal", "model_version": "v0.4", "federation_round": 4, "packets_sec": 10.0, "cpu_usage": 12.0, "memory_usage": 40.0, "vibration": 0.4, "temperature": 23.0, "humidity": 38.0},
]

def init_mock_data():
    db = SessionLocal()
    if db.query(Node).count() == 0:
        for node_data in nodes_initial_data:
            node = Node(**node_data)
            db.add(node)
        db.commit()
    db.close()

async def mock_telemetry_loop():
    while True:
        await asyncio.sleep(3)
        db = SessionLocal()
        nodes = db.query(Node).all()
        for node in nodes:
            node.packets_sec = max(10, min(1000, node.packets_sec + random.uniform(-2, 2)))
            node.cpu_usage = max(0, min(100, node.cpu_usage + random.uniform(-2, 2)))
            node.memory_usage = max(0, min(100, node.memory_usage + random.uniform(-1, 1)))
            node.vibration = max(0, min(10, node.vibration + random.uniform(-0.1, 0.1)))
            node.temperature = max(20, min(40, node.temperature + random.uniform(-0.5, 0.5)))
            node.humidity = max(30, min(70, node.humidity + random.uniform(-1, 1)))
            node.last_seen = datetime.utcnow()
            
            # Occasionally inject an anomaly (2% chance)
            if random.random() < 0.02:
                if random.random() < 0.5:
                    node.cyber_status = "warning" if random.random() < 0.7 else "critical"
                    node.packets_sec += random.uniform(200, 800)
                    event = Event(
                        node_id=node.node_id, category="CYBER", severity=node.cyber_status,
                        event_desc="Abnormal network traffic detected", prediction="DoS Attack",
                        confidence=random.uniform(0.8, 0.99), status="investigating"
                    )
                    db.add(event)
                else:
                    node.physical_status = "warning" if random.random() < 0.7 else "critical"
                    node.vibration += random.uniform(5, 15)
                    event = Event(
                        node_id=node.node_id, category="PHYSICAL", severity=node.physical_status,
                        event_desc="High vibration anomaly detected", prediction="Mechanical Fault",
                        confidence=random.uniform(0.7, 0.95), status="investigating"
                    )
                    db.add(event)
            else:
                # recover gradually
                if node.cyber_status != "normal" and random.random() < 0.1:
                    node.cyber_status = "normal"
                    node.packets_sec = 15.0
                if node.physical_status != "normal" and random.random() < 0.1:
                    node.physical_status = "normal"
                    node.vibration = 0.5

        db.commit()
        
        # Broadcast update
        await manager.broadcast(json.dumps({"type": "telemetry_update"}))
        db.close()
