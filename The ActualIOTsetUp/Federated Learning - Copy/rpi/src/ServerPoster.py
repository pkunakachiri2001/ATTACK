"""
=============================================================================
 ServerPoster.py
 Background HTTP uploader — sends real-time data from the RPi to the
 FastAPI aggregation server for live dashboard updates.
=============================================================================
 Architecture:
   - A single background thread drains a queue of dictionaries.
   - Each dict is a cyber feature window or a physical packet row.
   - Uses only stdlib (urllib) — no extra dependencies needed.
   - Failures are logged but NEVER block the main data pipeline.
   - If the server is unreachable, data is still saved to local CSV.
=============================================================================
"""
import json
import queue
import threading
import time
import urllib.request
import urllib.error
from typing import Optional


class ServerPoster:
    """
    Non-blocking HTTP uploader to the FastAPI aggregation server.

    Posts cyber windows to   POST /api/ingest/cyber
    Posts physical rows to   POST /api/ingest/physical
    Posts heartbeats to      POST /api/ingest/heartbeat  (every 10s)
    """

    def __init__(self, config_manager, logger):
        self.logger        = logger
        self.running       = True

        server_ip   = config_manager.get("server_host", "127.0.0.1")
        server_port = config_manager.get("server_http_port", 8000)
        self._base  = f"http://{server_ip}:{server_port}/api/ingest"

        # Internal queue — holds (endpoint_suffix, payload_dict) tuples
        self._queue: queue.Queue = queue.Queue(maxsize=500)

        self._thread = threading.Thread(
            target=self._worker,
            name="ServerPosterThread",
            daemon=True,
        )
        self._thread.start()
        self.logger.log(f"ServerPoster started → {self._base}", severity="INFO")

    # ------------------------------------------------------------------
    # Public submit methods (called from DataManager / WindowManager)
    # ------------------------------------------------------------------

    def post_cyber(self, features: dict) -> None:
        """Submit a cyber feature window for upload. Non-blocking."""
        self._enqueue("/cyber", features)

    def post_physical(self, parsed: dict) -> None:
        """Submit a physical packet row for upload. Non-blocking."""
        try:
            f = parsed.get("features", {})
            payload = {
                "node_id":    parsed.get("node_id", -1),
                "timestamp":  str(parsed.get("arrival_time", 0)),
                "rms_x":      f.get("rms_x", 0.0),
                "rms_y":      f.get("rms_y", 0.0),
                "rms_z":      f.get("rms_z", 0.0),
                "mean_x":     f.get("mean_x", 0.0),
                "mean_y":     f.get("mean_y", 0.0),
                "mean_z":     f.get("mean_z", 0.0),
                "label":      parsed.get("label", "Normal"),
            }
            self._enqueue("/physical", payload)
        except Exception as e:
            self.logger.log(f"ServerPoster.post_physical prep error: {e}", severity="WARNING")

    def post_heartbeat(self, node_id: int, src_ip: str, packets_sec: float, label: str) -> None:
        """Submit a heartbeat for a node. Non-blocking."""
        self._enqueue("/heartbeat", {
            "node_id":     node_id,
            "src_ip":      src_ip,
            "packets_sec": packets_sec,
            "label":       label,
        })

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _enqueue(self, endpoint: str, payload: dict) -> None:
        try:
            self._queue.put_nowait((endpoint, payload))
        except queue.Full:
            pass   # silently drop — local CSV is the ground truth

    def _post(self, endpoint: str, payload: dict) -> bool:
        url  = self._base + endpoint
        data = json.dumps(payload).encode("utf-8")
        req  = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                return resp.status == 200
        except urllib.error.URLError:
            return False   # server not reachable — don't spam logs
        except Exception as e:
            self.logger.log(f"ServerPoster HTTP error [{endpoint}]: {e}", severity="WARNING")
            return False

    def _worker(self) -> None:
        while self.running or not self._queue.empty():
            try:
                endpoint, payload = self._queue.get(timeout=0.5)
            except queue.Empty:
                continue
            self._post(endpoint, payload)
            self._queue.task_done()

    def stop(self) -> None:
        self.running = False
        self._thread.join(timeout=5.0)
        self.logger.log("ServerPoster stopped.", severity="INFO")
