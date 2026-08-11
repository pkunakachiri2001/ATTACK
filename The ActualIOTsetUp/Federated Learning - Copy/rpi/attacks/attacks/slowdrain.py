"""
=============================================================================
 slowdrain.py
 Slow Drain / Low-Rate Timing Attack plugin.
=============================================================================
 Connects as a legitimate TCP client but deliberately sends packets at a
 greatly reduced rate (e.g. one packet every 20 seconds instead of every
 2 seconds). This mimics a degraded or intentionally throttled connection.

 Impact on cyber features:
   - packet_rate              ↓↓ (very few packets per 2s window)
   - data_rate                ↓↓
   - total_packets            ↓↓  (may be 0 in most windows)
   - mean_interarrival_time   ↑↑↑ (large gaps between packets)
   - max_interarrival_time    ↑↑↑
   - connection_duration      ↑ (persistent connection, no traffic)
   - packet_loss_rate          ↑ (windows with 0 packets look like 100% loss)

 This attack is subtle — individual packets look perfectly normal. The
 anomaly only appears in the TIMING and VOLUME features, making it a
 distinct class that tests the temporal discriminative power of the model.

 Label written: "SlowDrainAttack"
=============================================================================
"""
import socket
import struct
import time

from core.base_attack import Attack


# ---------------------------------------------------------------------------
# Packet builder (CRC matches ESP32 firmware)
# ---------------------------------------------------------------------------

_PACKET_FMT = "<HBBIQfffffffffffffffffffffffffff"


def _crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return crc


def _build_normal_packet(seq: int, node_id: int = 1) -> bytes:
    """Build a valid packet with normal-looking vibration values."""
    body = struct.pack(
        _PACKET_FMT,
        0xABCD, 1, node_id, seq, int(time.time() * 1000),
        # Normal baseline vibration (~0.3-0.7 g RMS is typical for a running motor)
        0.05, 0.03, 0.08,   # mean X/Y/Z
        0.45, 0.38, 0.52,   # RMS  X/Y/Z
        0.44, 0.37, 0.51,   # Std  X/Y/Z
        1.20, 1.05, 1.35,   # Max  X/Y/Z
       -1.10,-0.95,-1.25,   # Min  X/Y/Z
        2.30, 2.00, 2.60,   # P2P  X/Y/Z
        0.12, 0.08, 0.15,   # Skew X/Y/Z
        3.10, 2.95, 3.20,   # Kurt X/Y/Z
        2.67, 2.76, 2.60,   # Crest X/Y/Z
    )
    crc = _crc16_ccitt(body)
    return body + struct.pack("<H", crc)


class SlowDrainAttack(Attack):
    """
    Slow Drain / Low-Rate Timing Attack.

    Maintains a persistent TCP connection to the RPi server but
    sends packets at a deeply throttled rate. Each packet is
    individually valid — the attack manifests ONLY in timing features.
    """

    def execute(self) -> None:
        cfg          = self.config_manager.get("slowdrain", {})
        duration_sec = cfg.get("duration_sec", 60)
        interval_sec = cfg.get("interval_sec", 20.0)
        server_ip    = self.config_manager.get("server_ip", "127.0.0.1")
        server_port  = self.config_manager.get("server_port", 9000)

        self.logger.info("=" * 60)
        self.logger.info(f"SLOW DRAIN ATTACK — 1 packet every {interval_sec}s "
                         f"for {duration_sec}s → {server_ip}:{server_port}")
        self.logger.info(f"  (Normal rate ≈ 1 packet/2s = {1/2:.2f} pkt/s, "
                         f"  Attack rate = {1/interval_sec:.3f} pkt/s)")
        self.logger.info("=" * 60)

        self._write_label("SlowDrainAttack")
        try:
            self._run_slow_drain(server_ip, server_port, duration_sec, interval_sec)
            self.logger.info("SLOW DRAIN ATTACK — Finished ✓")
        finally:
            self._clear_label()
            self.logger.info("[Label IPC] Label restored to 'Normal'")

    # ------------------------------------------------------------------

    def _run_slow_drain(
        self,
        ip: str,
        port: int,
        duration: float,
        interval: float,
    ) -> None:
        deadline = time.time() + duration
        seq      = 0
        sent     = 0
        errors   = 0

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5.0)
            sock.connect((ip, port))
            # Important: set a long receive timeout so the socket doesn't
            # time out while we're "slow draining" between sends.
            sock.settimeout(interval + 10.0)
            self.logger.info(f"Slow drain socket connected to {ip}:{port}")
        except Exception as e:
            self.logger.error(f"Cannot connect to {ip}:{port} — {e}")
            return

        last_log = time.time()

        while time.time() < deadline:
            pkt = _build_normal_packet(seq)
            try:
                sock.sendall(pkt)
                # Wait for ACK (server sends 0x06 for valid packets)
                try:
                    ack = sock.recv(1)
                    if ack == b'\x06':
                        self.logger.info(f"  [SlowDrain] Packet #{seq} sent & ACK'd")
                except socket.timeout:
                    self.logger.warning(f"  [SlowDrain] No ACK for packet #{seq} (timeout)")

                sent += 1
                seq  += 1
            except Exception as e:
                errors += 1
                self.logger.error(f"  [SlowDrain] Send error: {e}")
                try:
                    sock.close()
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(5.0)
                    sock.connect((ip, port))
                    sock.settimeout(interval + 10.0)
                except Exception:
                    break

            # Long sleep between packets — this IS the attack
            remaining = deadline - time.time()
            if remaining <= 0:
                break
            sleep_time = min(interval, remaining)
            self.logger.info(
                f"  [SlowDrain] Sleeping {sleep_time:.1f}s before next packet "
                f"({remaining:.0f}s attack time remaining)..."
            )
            time.sleep(sleep_time)

        try:
            sock.close()
        except Exception:
            pass

        self.logger.info(f"Slow drain complete: {sent} packets sent, {errors} errors.")
