from abc import ABC, abstractmethod
from pathlib import Path

from core.logger import Logger
from core.config_manager import ConfigManager
from core.network_manager import NetworkManager
from core.packet_capture import PacketCapture
from core.packet_sender import PacketSender


class Attack(ABC):
    """
    Abstract base class for all cyber attack plugins.

    Provides:
      - Common dependency injection for all framework components.
      - _write_label(label) / _clear_label() for automatic label-file IPC
        so the RPi DataManager tags every 2-second window with the correct
        attack class during collection.
    """

    def __init__(self,
                 config_manager: ConfigManager,
                 logger: Logger,
                 network_manager: NetworkManager,
                 packet_capture: PacketCapture,
                 packet_sender: PacketSender):
        self.config_manager   = config_manager
        self.logger           = logger
        self.network_manager  = network_manager
        self.packet_capture   = packet_capture
        self.packet_sender    = packet_sender

        # Resolve the shared label file path from config (with safe default).
        # The RPi DataManager reads this file at every 2-second window flush.
        label_file_str = self.config_manager.get(
            "label_file_path",
            "../src/EdgeNode/state/attack_label.txt"
        )
        self._label_file = Path(label_file_str)

    # ------------------------------------------------------------------
    # Label-file IPC helpers
    # ------------------------------------------------------------------

    def _write_label(self, label: str) -> None:
        """
        Write the attack label so the RPi DataManager stamps dataset rows correctly.

        Supports two modes — automatically selected based on config:

        Mode 1 — LOCAL (attacker is on the same machine as the RPi server):
            Writes the label string to the local IPC file.
            Config: "label_file_path" key.

        Mode 2 — REMOTE (attacker is on a different machine):
            POSTs the label to the FastAPI server's /api/ingest/label endpoint.
            Config: "remote_label_url" key, e.g.:
                "remote_label_url": "http://192.168.1.50:8000/api/ingest/label"

        If both are configured, REMOTE takes priority.

        Args:
            label: The attack class name, e.g. "FloodAttack".
        """
        remote_url = self.config_manager.get("remote_label_url", "")
        if remote_url:
            self._remote_write_label(label, remote_url)
        else:
            self._local_write_label(label)

    def _local_write_label(self, label: str) -> None:
        """Write label to the local IPC file (same-machine mode)."""
        try:
            self._label_file.parent.mkdir(parents=True, exist_ok=True)
            self._label_file.write_text(label, encoding="utf-8")
            self.logger.info(f"[Label IPC] Written '{label}' → {self._label_file}")
        except Exception as e:
            self.logger.error(f"[Label IPC] Failed to write local label '{label}': {e}")

    def _remote_write_label(self, label: str, url: str) -> None:
        """POST label to the FastAPI server's /api/ingest/label endpoint (remote mode)."""
        import json as _json
        import urllib.request
        import urllib.error
        payload = _json.dumps({"label": label}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                result = _json.loads(resp.read())
                self.logger.info(
                    f"[Label IPC] Remote label set → '{label}' "
                    f"(server: {result.get('status', '?')})"
                )
        except urllib.error.URLError as e:
            self.logger.error(
                f"[Label IPC] Cannot reach remote label URL '{url}': {e}\n"
                f"  Make sure the FastAPI server is running and reachable."
            )
        except Exception as e:
            self.logger.error(f"[Label IPC] Remote label POST failed: {e}")

    def _clear_label(self) -> None:
        """
        Reset the label file to 'Normal'.

        Call this AFTER the attack completes (use try/finally in execute()
        to guarantee the label is always reset even if the attack crashes).
        """
        self._write_label("Normal")

    @abstractmethod
    def execute(self) -> None:
        """
        The main execution method for the attack.
        Must be overridden by all subclasses.

        Pattern every subclass must follow::

            def execute(self):
                self._write_label("MyAttack")
                try:
                    # ... attack logic ...
                finally:
                    self._clear_label()
        """
        pass

