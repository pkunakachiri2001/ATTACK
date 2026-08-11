"""
=============================================================================
 fuzzing.py
 Protocol Fuzzing Attack plugin.
=============================================================================
 Sends malformed / randomized-content byte streams to the RPi TCP server
 to test parser robustness and generate integrity anomaly features.

 Impact on cyber features:
   - crc_failure_count      ↑↑ (random bytes rarely produce valid CRC)
   - crc_failure_rate       ↑↑
   - invalid_packet_count   ↑↑
   - invalid_packet_rate    ↑↑
   - mean_packet_size       varies (random lengths)
   - std_packet_size        ↑ (high variance due to random sizes)
   - burst_intensity         ↑ (rapid irregular arrivals)

 Impact on physical features:
   - No physical rows written (all packets are invalid — no physical CSV row)
   - The attack is visible ONLY in the cyber dataset (integrity features)

 This makes FuzzingAttack a distinct class from FloodAttack in feature space.

 Label written: "FuzzingAttack"
=============================================================================
"""
import os
import random
import socket
import struct
import time

from core.base_attack import Attack

# Expected real packet size — fuzzer sends packets of varying sizes,
# some deliberately matching the expected 126 bytes with wrong content.
_REAL_PACKET_SIZE = 126


def _random_payload(min_size: int, max_size: int) -> bytes:
    """Generate a completely random byte sequence."""
    length = random.randint(min_size, max_size)
    return os.urandom(length)


def _almost_valid_payload() -> bytes:
    """
    Build a 126-byte packet with valid magic and version but corrupt CRC.
    Tests if the parser specifically checks CRC vs. only size/magic.
    """
    magic   = 0xABCD
    version = 1
    node_id = random.randint(0, 255)
    seq     = random.randint(0, 0xFFFFFF)
    ts_ms   = int(time.time() * 1000)
    floats  = [random.uniform(-50, 50) for _ in range(27)]
    body    = struct.pack("<HBBIQfffffffffffffffffffffffffff",
                          magic, version, node_id, seq, ts_ms, *floats)
    # Deliberate wrong CRC
    wrong_crc = random.randint(0x0000, 0xFFFF)
    return body + struct.pack("<H", wrong_crc)


class FuzzingAttack(Attack):
    """
    Protocol fuzzing attack: sends malformed packets of various types.

    Fuzzing strategy (rotated randomly):
      - Pure random bytes (random length)
      - Correct size (126 bytes) but pure random content
      - Valid magic + version but wrong CRC
      - Zero-length payload (tests empty-read handling)
      - Oversized payload (tests buffer overflow handling)
    """

    def execute(self) -> None:
        cfg         = self.config_manager.get("fuzzing", {})
        num_packets = cfg.get("num_packets", 100)
        interval_ms = cfg.get("interval_ms", 100)
        min_size    = cfg.get("min_size", 10)
        max_size    = cfg.get("max_size", 300)
        server_ip   = self.config_manager.get("server_ip", "127.0.0.1")
        server_port = self.config_manager.get("server_port", 9000)

        self.logger.info("=" * 60)
        self.logger.info(f"FUZZING ATTACK — {num_packets} malformed packets → {server_ip}:{server_port}")
        self.logger.info("=" * 60)

        self._write_label("FuzzingAttack")
        try:
            self._run_fuzzing(server_ip, server_port, num_packets,
                              interval_ms, min_size, max_size)
            self.logger.info("FUZZING ATTACK — Finished ✓")
        finally:
            self._clear_label()
            self.logger.info("[Label IPC] Label restored to 'Normal'")

    # ------------------------------------------------------------------

    def _run_fuzzing(
        self,
        ip: str, port: int,
        num_packets: int,
        interval_ms: int,
        min_size: int,
        max_size: int,
    ) -> None:
        interval_sec = interval_ms / 1000.0
        sent         = 0
        errors       = 0
        fuzz_types   = ["random", "correct_size_random", "almost_valid", "zero", "oversized"]

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5.0)
            sock.connect((ip, port))
            sock.settimeout(None)
            self.logger.info(f"Fuzzing socket connected to {ip}:{port}")
        except Exception as e:
            self.logger.error(f"Cannot connect to {ip}:{port} — {e}")
            return

        for i in range(num_packets):
            strategy = random.choice(fuzz_types)

            if strategy == "random":
                payload = _random_payload(min_size, max_size)
            elif strategy == "correct_size_random":
                payload = os.urandom(_REAL_PACKET_SIZE)
            elif strategy == "almost_valid":
                payload = _almost_valid_payload()
            elif strategy == "zero":
                payload = b""   # empty — tests recv(0) handling
            else:  # oversized
                payload = os.urandom(random.randint(max_size, max_size * 3))

            try:
                if payload:
                    sock.sendall(payload)
                # Don't wait for ACK — server may not send one for malformed packets
                sent += 1
                if (i + 1) % 25 == 0:
                    self.logger.info(
                        f"  [Fuzzing] {i + 1}/{num_packets} malformed packets sent "
                        f"(last strategy: {strategy})"
                    )
            except (BrokenPipeError, ConnectionResetError):
                errors += 1
                self.logger.warning("  [Fuzzing] Connection reset — reopening socket")
                try:
                    sock.close()
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(5.0)
                    sock.connect((ip, port))
                    sock.settimeout(None)
                except Exception as ce:
                    self.logger.error(f"  [Fuzzing] Reconnect failed: {ce}")
                    break
            except Exception as e:
                errors += 1
                self.logger.warning(f"  [Fuzzing] Send error: {e}")

            time.sleep(interval_sec)

        try:
            sock.close()
        except Exception:
            pass

        self.logger.info(f"Fuzzing complete: {sent}/{num_packets} packets sent, {errors} errors.")
