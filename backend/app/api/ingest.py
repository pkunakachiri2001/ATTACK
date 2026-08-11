"""
=============================================================================
 ingest.py  —  Real-time data ingestion endpoint for the RPi edge node.
=============================================================================
 The RPi DataManager calls these endpoints to push real-time data to the
 server so the dashboard can display live attack events.

 Endpoints:
   POST /api/ingest/cyber      — receives a completed 2s cyber feature window
   POST /api/ingest/physical   — receives a single validated physical packet row
   POST /api/ingest/heartbeat  — updates a node's last_seen and live metrics
   POST /api/ingest/label      — *** REMOTE LABEL SETTER ***
                                  Attacker laptop calls this to write the attack
                                  label to the RPi server's local IPC file.
                                  Solves the cross-machine label IPC problem.
   GET  /api/ingest/label      — Read the current active attack label.

 On receiving attack-labeled data the endpoint:
   1. Creates a SecurityEvent in the DB
   2. Updates the node's cyber/physical_status
   3. Broadcasts via WebSocket to the dashboard
=============================================================================
"""
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
import json
import os
from datetime import datetime

from app.core.database import get_db
from app.models.node import Node
from app.models.event import Event
from app.api.websockets import manager

router = APIRouter()

# ---------------------------------------------------------------------------
# Label file location (same path that WindowManager and PhysicalCSVWriter read)
# This path is relative to the working directory where uvicorn is started
# (should be backend/ or the project root).
# ---------------------------------------------------------------------------
_LABEL_FILE = Path(
    os.environ.get(
        "ATTACK_LABEL_FILE",
        # Default: works when uvicorn is started from backend/
        "../The ActualIOTsetUp/Federated Learning - Copy/rpi/src/EdgeNode/state/attack_label.txt"
    )
)

_VALID_LABELS = {
    "Normal",
    "ReplayAttack",
    "FloodAttack",
    "InjectionAttack",
    "FuzzingAttack",
    "SlowDrainAttack",
}


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class CyberWindowPayload(BaseModel):
    """One 2-second cyber observation window from the RPi."""
    node_id:                 int
    window_id:               int
    window_start_time:       str
    window_end_time:         str
    src_ip:                  str
    dst_ip:                  str
    src_port:                int
    dst_port:                int
    total_packets:           int
    total_bytes:             int
    packet_rate:             float
    data_rate:               float
    mean_packet_size:        float
    std_packet_size:         float
    min_packet_size:         int
    max_packet_size:         int
    mean_interarrival_time:  float
    std_interarrival_time:   float
    min_interarrival_time:   float
    max_interarrival_time:   float
    connection_duration:     float
    packet_loss_rate:        float
    duplicate_packet_count:  int
    out_of_order_packet_count: int
    sequence_number_gap:     int
    reconnection_count:      int
    crc_failure_count:       int
    crc_failure_rate:        float
    invalid_packet_count:    int
    invalid_packet_rate:     float
    burst_intensity:         float
    mean_sequence_increment: float
    std_sequence_increment:  float
    AttackLabel:             str


class PhysicalPacketPayload(BaseModel):
    """One validated physical packet row from the RPi."""
    node_id: int
    timestamp: str
    rms_x: float
    rms_y: float
    rms_z: float
    mean_x: float
    mean_y: float
    mean_z: float
    label: str


class HeartbeatPayload(BaseModel):
    """Periodic heartbeat from the RPi (every 10s)."""
    node_id:     int
    src_ip:      str
    packets_sec: float
    label:       str   # current attack label


class AttackLabelPayload(BaseModel):
    """
    Remote label setter — called by the ATTACKER laptop (not the RPi).
    Writes the given label to the shared IPC file on the server machine
    so WindowManager and PhysicalCSVWriter read the correct attack label.
    """
    label: str
    secret: Optional[str] = None   # optional shared secret for basic auth



# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_LABEL_TO_SEVERITY = {
    "Normal":          "normal",
    "ReplayAttack":    "warning",
    "FloodAttack":     "critical",
    "InjectionAttack": "critical",
    "FuzzingAttack":   "warning",
    "SlowDrainAttack": "warning",
}

_LABEL_TO_PREDICTION = {
    "Normal":          "Normal Operation",
    "ReplayAttack":    "Replay / Stale Data Injection",
    "FloodAttack":     "TCP Flood / Denial of Service",
    "InjectionAttack": "Sensor Data Poisoning",
    "FuzzingAttack":   "Protocol Fuzzing Attack",
    "SlowDrainAttack": "Slow Drain / Timing Attack",
}


def _node_id_str(node_id: int) -> str:
    """Map integer node_id to string EDGE-XX used in the DB."""
    return f"EDGE-{node_id:02d}"


async def _broadcast_update(event_type: str, payload: dict):
    await manager.broadcast(json.dumps({"type": event_type, **payload}))


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/cyber")
async def ingest_cyber(
    payload: CyberWindowPayload,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Receive one 2-second cyber observation window from the RPi.
    Creates a SecurityEvent if the label is not 'Normal'.
    Updates node status and broadcasts via WebSocket.
    """
    node_id_str = _node_id_str(payload.node_id)
    label       = payload.AttackLabel
    severity    = _LABEL_TO_SEVERITY.get(label, "warning")
    prediction  = _LABEL_TO_PREDICTION.get(label, label)
    is_attack   = (label != "Normal")

    # Update node cyber status
    node = db.query(Node).filter(Node.node_id == node_id_str).first()
    if node:
        node.cyber_status = severity if is_attack else "normal"
        node.packets_sec  = payload.packet_rate
        node.last_seen    = datetime.utcnow()
        db.commit()

    # Create event for attack windows
    if is_attack:
        event = Event(
            node_id    = node_id_str,
            category   = "CYBER",
            severity   = severity,
            event_desc = (
                f"Attack detected: {label} | "
                f"pkt_rate={payload.packet_rate:.1f}/s | "
                f"burst={payload.burst_intensity:.2f} | "
                f"crc_fail={payload.crc_failure_rate:.3f} | "
                f"invalid={payload.invalid_packet_rate:.3f}"
            ),
            prediction = prediction,
            confidence = min(0.99, 0.70 + payload.burst_intensity * 0.01),
            status     = "detected",
        )
        db.add(event)
        db.commit()

        # Broadcast attack alert to dashboard
        background.add_task(
            _broadcast_update,
            "attack_detected",
            {
                "node_id":    node_id_str,
                "label":      label,
                "severity":   severity,
                "prediction": prediction,
                "packet_rate": payload.packet_rate,
                "burst_intensity": payload.burst_intensity,
                "window_id":  payload.window_id,
            }
        )
    else:
        # Always broadcast telemetry so the dashboard stays live
        background.add_task(
            _broadcast_update,
            "telemetry_update",
            {"node_id": node_id_str, "packet_rate": payload.packet_rate}
        )

    return {"status": "ok", "label": label, "event_created": is_attack}


@router.post("/physical")
async def ingest_physical(
    payload: PhysicalPacketPayload,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Receive a physical packet's sensor reading from the RPi.
    Updates node vibration and creates a physical anomaly event if labelled.
    """
    node_id_str = _node_id_str(payload.node_id)
    label       = payload.label
    is_attack   = (label != "Normal")

    # Compute resultant RMS magnitude
    rms_mag = (payload.rms_x**2 + payload.rms_y**2 + payload.rms_z**2) ** 0.5

    node = db.query(Node).filter(Node.node_id == node_id_str).first()
    if node:
        node.vibration = round(rms_mag, 4)
        node.last_seen = datetime.utcnow()
        if is_attack:
            node.physical_status = "warning"
        db.commit()

    if is_attack:
        severity   = _LABEL_TO_SEVERITY.get(label, "warning")
        prediction = _LABEL_TO_PREDICTION.get(label, label)
        event = Event(
            node_id    = node_id_str,
            category   = "PHYSICAL",
            severity   = severity,
            event_desc = (
                f"Physical anomaly: {label} | "
                f"RMS=({payload.rms_x:.3f},{payload.rms_y:.3f},{payload.rms_z:.3f}) g"
            ),
            prediction = prediction,
            confidence = min(0.99, 0.65 + rms_mag * 0.05),
            status     = "detected",
        )
        db.add(event)
        db.commit()

        background.add_task(
            _broadcast_update,
            "physical_anomaly",
            {
                "node_id":   node_id_str,
                "label":     label,
                "rms_mag":   round(rms_mag, 4),
                "vibration": round(rms_mag, 4),
            }
        )

    return {"status": "ok", "label": label, "rms_mag": round(rms_mag, 4)}


@router.post("/heartbeat")
async def ingest_heartbeat(
    payload: HeartbeatPayload,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Periodic heartbeat from the RPi. Keeps node last_seen fresh.
    """
    node_id_str = _node_id_str(payload.node_id)
    node = db.query(Node).filter(Node.node_id == node_id_str).first()

    if node:
        node.last_seen    = datetime.utcnow()
        node.packets_sec  = payload.packets_sec
        node.ip           = payload.src_ip
        node.status       = "online"
        db.commit()
    else:
        # Auto-create the node if it doesn't exist yet
        new_node = Node(
            node_id          = node_id_str,
            device           = "esp32_rpi_pair",
            esp32_id         = f"esp32-{payload.node_id:02d}",
            ip               = payload.src_ip,
            status           = "online",
            physical_status  = "normal",
            cyber_status     = "normal",
            model_version    = "v0.1",
            federation_round = 0,
            packets_sec      = payload.packets_sec,
        )
        db.add(new_node)
        db.commit()

    background.add_task(
        _broadcast_update,
        "telemetry_update",
        {"node_id": node_id_str, "packets_sec": payload.packets_sec}
    )

    return {"status": "ok", "node_id": node_id_str}


# ---------------------------------------------------------------------------
# Label endpoints — used by REMOTE attacker laptop
# ---------------------------------------------------------------------------

@router.post("/label")
async def set_attack_label(
    payload: AttackLabelPayload,
    background: BackgroundTasks,
):
    """
    Remote attack label setter.

    Called by the attacker laptop (or run_all_attacks.py) to write the
    current attack label to the RPi server's local IPC file.

    The RPi's WindowManager and PhysicalCSVWriter read this file at every
    2-second window flush to stamp each dataset row with the correct label.

    Example curl:
        curl -X POST http://<rpi-laptop-ip>:8000/api/ingest/label \\
             -H "Content-Type: application/json" \\
             -d '{"label": "FloodAttack"}'
    """
    label = payload.label.strip()

    if label not in _VALID_LABELS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid label '{label}'. Valid: {sorted(_VALID_LABELS)}"
        )

    # Write to the IPC file that WindowManager reads
    try:
        _LABEL_FILE.parent.mkdir(parents=True, exist_ok=True)
        _LABEL_FILE.write_text(label, encoding="utf-8")
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to write label file ({_LABEL_FILE}): {e}"
        )

    # Broadcast the label change to the dashboard so it shows live
    background.add_task(
        _broadcast_update,
        "label_changed",
        {"label": label, "is_attack": label != "Normal"}
    )

    return {
        "status": "ok",
        "label":  label,
        "file":   str(_LABEL_FILE),
        "is_attack": label != "Normal",
    }


@router.get("/label")
async def get_attack_label():
    """
    Read the currently active attack label from the IPC file.
    Useful for the dashboard and for debugging.
    """
    try:
        if _LABEL_FILE.exists():
            label = _LABEL_FILE.read_text(encoding="utf-8").strip()
            return {"label": label or "Normal", "file": str(_LABEL_FILE)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"label": "Normal", "file": str(_LABEL_FILE)}

