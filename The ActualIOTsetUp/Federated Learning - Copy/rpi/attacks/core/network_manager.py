"""
=============================================================================
 network_manager.py
 Network interface management with Windows/Linux auto-detection.
=============================================================================
"""
import sys
from typing import Optional

try:
    from scapy.all import conf, get_if_list, get_working_ifaces
    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False

from core.config_manager import ConfigManager
from core.logger import Logger


class NetworkManager:
    """
    Manages network interface configuration and validation for Scapy.

    On Windows, 'eth0' is never a valid interface name. This class
    auto-detects the best interface (WiFi or Ethernet) when the config
    value is the Linux default 'eth0', so the framework works
    out-of-the-box on Windows laptops.
    """

    def __init__(self, config_manager: ConfigManager, logger: Logger):
        self.config_manager = config_manager
        self.logger = logger

        configured = self.config_manager.get("network_interface", "eth0")
        self.interface = self._resolve_interface(configured)
        conf.iface = self.interface

    # ------------------------------------------------------------------

    def _resolve_interface(self, configured: str) -> str:
        """
        Return a usable Scapy interface name.

        Logic:
          1. If Scapy is not available → crash early with a clear message.
          2. List all available interfaces and log them.
          3. If the configured name exists verbatim → use it.
          4. If configured == "eth0" (Linux default never valid on Windows)
             → auto-detect the best interface.
          5. Otherwise log a warning and use what was configured (may fail).
        """
        if not SCAPY_AVAILABLE:
            self.logger.error(
                "Scapy is not installed. Run:  pip install scapy\n"
                "On Windows you also need Npcap: https://npcap.com/#download\n"
                "(install with 'WinPcap API-compatible mode' checked)"
            )
            sys.exit(1)

        available = get_if_list()
        self.logger.info(f"Available network interfaces ({len(available)}):")
        for iface in available:
            self.logger.info(f"  • {iface}")

        # Exact match — user already configured the right name
        if configured in available:
            self.logger.info(f"Using configured interface: '{configured}'")
            return configured

        # 'eth0' is a Linux placeholder — attempt auto-detect on Windows
        if configured == "eth0":
            self.logger.warning(
                "'eth0' is not a valid Windows interface name. "
                "Attempting auto-detection..."
            )
            detected = self._auto_detect(available)
            if detected:
                self.logger.info(f"Auto-detected interface: '{detected}'")
                self.logger.info(
                    "TIP: Set 'network_interface' in config/config.json "
                    f"to '{detected}' to skip auto-detection next time."
                )
                return detected
            else:
                self.logger.error(
                    "Auto-detection failed. Available interfaces:\n"
                    + "\n".join(f"  • {i}" for i in available)
                    + "\nSet 'network_interface' in config/config.json to "
                    "the correct name from the list above."
                )
                sys.exit(1)

        # User set a custom name that doesn't match exactly — warn and proceed
        self.logger.warning(
            f"Interface '{configured}' not found in Scapy's list. "
            "Packet capture/injection may fail. "
            f"Available: {available}"
        )
        return configured

    @staticmethod
    def _auto_detect(available: list) -> Optional[str]:
        """
        Heuristic: prefer interfaces whose name contains 'Wi-Fi', 'WiFi',
        'Wireless', or 'Ethernet' (case-insensitive). Falls back to the
        first non-loopback interface.
        """
        keywords = ["wi-fi", "wifi", "wireless", "wlan", "ethernet", "local area connection"]

        for iface in available:
            iface_lower = iface.lower()
            if any(kw in iface_lower for kw in keywords):
                return iface

        # Fallback: first interface that is not a loopback
        for iface in available:
            if "loopback" not in iface.lower() and "lo" != iface.lower():
                return iface

        return None

    def get_interface(self) -> str:
        """Returns the resolved network interface name."""
        return self.interface

