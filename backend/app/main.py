from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio

from app.core.database import engine
from app.models.base import Base
from app.api import nodes, events, websockets, ingest
from app.mock.generator import mock_telemetry_loop, init_mock_data

# Create DB tables
Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize mock data (creates 3 placeholder nodes if DB is empty)
    init_mock_data()
    # Start mock telemetry background task (keeps dashboard alive when no real data)
    task = asyncio.create_task(mock_telemetry_loop())
    yield
    # Clean up
    task.cancel()

app = FastAPI(
    title="IoT Cyber Security Platform",
    version="0.2.0",
    description="Real-time predictive maintenance security monitoring with attack detection.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For dev only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(nodes.router,   prefix="/api/nodes",   tags=["nodes"])
app.include_router(events.router,  prefix="/api/events",  tags=["events"])
app.include_router(ingest.router,  prefix="/api/ingest",  tags=["ingest"])
app.include_router(websockets.router,                     tags=["websockets"])

@app.get("/")
def root():
    return {
        "message": "IoT Security API is running",
        "version": "0.2.0",
        "endpoints": {
            "nodes":    "/api/nodes/",
            "events":   "/api/events/",
            "ingest":   "/api/ingest/cyber | /api/ingest/physical | /api/ingest/heartbeat",
            "websocket": "/ws",
            "docs":     "/docs",
        }
    }

