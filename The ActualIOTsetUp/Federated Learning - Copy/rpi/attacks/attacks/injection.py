"""
=============================================================================
 injection.py
 Packet Injection / Data Poisoning Attack plugin.
=============================================================================
 Crafts and injects fake sensor-reading packets with a forged node_id
 (or a manipulated vibration magnitude) directly into the RPi TCP server.

 This attack simulates a compromised or spoofed ESP32 node feeding false
 sensor data into the predictive maintenance pipeline.

 Impact on cyber features (if using same node_id as real ESP32):
   - sequence_number_gap    ↑↑ (injected seqs don't follow real node's seq)
   - out_of_order_count     ↑
   - burst_intensity         may ↑ (extra packets in the window)
   - mean_packet_size       unchanged (valid format)
   - crc_failure_count       0  (stealth — CRC is valid)

 Impact on physical features:
   - mean_x/y/z, rms_x/y/z  distorted by injected fake values
   - These fake rows are labeled "InjectionAttack" in physical_data.csv

 Label written: "InjectionAttack"
=============================================================================
"""
import math
import random
import socket
import struct
import time

from core.base_attack import Attack


# ---------------------------------------------------------------------------
# Packet builder (same CRC implementation as FloodAttack)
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


def _build_injected_packet(
    seq: int,
    node_id: int,
    ts_ms: int,
    mean_x: float, mean_y: float, mean_z: float,
    rms_x: float,  rms_y: float,  rms_z: float,
    std_x: float,  std_y: float,  std_z: float,
    max_x: float,  max_y: float,  max_z: float,
    min_x: float,  min_y: float,  min_z: float,
    p2p_x: float,  p2p_y: float,  p2p_z: float,
    skew_x: float, skew_y: float, skew_z: float,
    kurt_x: float, kurt_y: float, kurt_z: float,
    crf_x: float,  crf_y: float,  crf_z: float,
) -> bytes:
    body = struct.pack(
        _PACKET_FMT,
        0xABCD, 1, node_id, seq, ts_ms,
        mean_x, mean_y, mean_z,
        rms_x,  rms_y,  rms_z,
        std_x,  std_y,  std_z,
        max_x,  max_y,  max_z,
        min_x,  min_y,  min_z,
        p2p_x,  p2p_y,  p2p_z,
        skew_x, skew_y, skew_z,
        kurt_x, kurt_y, kurt_z,
        crf_x,  crf_y,  crf_z,
    )
    crc = _crc16_ccitt(body)
    return body + struct.pack("<H", crc)


# ---------------------------------------------------------------------------

class InjectionAttack(Attack):
    """
    Packet Injection / Data Poisoning attack.

    Crafts valid packets with exaggerated vibration features to make the
    predictive maintenance model believe the machine is in a fault state.
    Uses either a real node_id (to poison an existing node's window) or
    a fake node_id (to create a ghost node in the dataset).
    """

    def execute(self) -> None:
        cfg         = self.config_manager.get("injection", {})
        num_packets = cfg.get("num_packets", 50)
        interval_ms = cfg.get("interval_ms", 400)
        node_id     = cfg.get("fake_node_id", 1)
        vib_mult    = cfg.get("fake_vibration_multiplier", 5.0)
        server_ip   = self.config_manager.get("server_ip", "127.0.0.1")
        server_port = self.config_manager.get("server_port", 9000)

        self.logger.info("=" * 60)
        self.logger.info(f"INJECTION ATTACK — {num_packets} fake packets, node_id={node_id}, "
                         f"vibration×{vib_mult} → {server_ip}:{server_port}")
        self.logger.info("=" * 60)

        self._write_label("InjectionAttack")
        try:
            self._run_injection(server_ip, server_port, num_packets,
                                interval_ms, node_id, vib_mult)
            self.logger.info("INJECTION ATTACK — Finished ✓")
        finally:
            self._clear_label()
            self.logger.info("[Label IPC] Label restored to 'Normal'")

    # ------------------------------------------------------------------

    def _run_injection(
        self,
        ip: str, port: int,
        num_packets: int,
        interval_ms: int,
        node_id: int,
        vib_mult: float,
    ) -> None:
        interval_sec = interval_ms / 1000.0
        sent         = 0
        errors       = 0

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5.0)
            sock.connect((ip, port))
            sock.settimeout(None)
            self.logger.info(f"Injection socket connected to {ip}:{port}")
        except Exception as e:
            self.logger.error(f"Cannot connect to {ip}:{port} — {e}")
            return

        base_normal_rms = 0.5   # typical normal vibration RMS (g)

        for i in range(num_packets):
            # Generate amplified vibration values to simulate a fault
            rms_x = base_normal_rms * vib_mult * (1.0 + random.uniform(-0.1, 0.1))
            rms_y = base_normal_rms * vib_mult * (1.0 + random.uniform(-0.1, 0.1))
            rms_z = base_normal_rms * vib_mult * (1.0 + random.uniform(-0.1, 0.1))

            mean_x = rms_x * 0.1   # slight offset from zero
            mean_y = rms_y * 0.1
            mean_z = rms_z * 0.1

            std_x  = rms_x * 0.9
            std_y  = rms_y * 0.9
            std_z  = rms_z * 0.9

            max_x  =  rms_x * 1.8
            max_y  =  rms_y * 1.8
            max_z  =  rms_z * 1.8

            min_x  = -rms_x * 1.6
            min_y  = -rms_y * 1.6
            min_z  = -rms_z * 1.6

            p2p_x  = max_x - min_x
            p2p_y  = max_y - min_y
            p2p_z  = max_z - min_z

            skew_x = random.uniform(-0.5, 0.5)
            skew_y = random.uniform(-0.5, 0.5)
            skew_z = random.uniform(-0.5, 0.5)

            kurt_x = random.uniform(3.0, 6.0)   # elevated kurtosis = impulsive events
            kurt_y = random.uniform(3.0, 6.0)
            kurt_z = random.uniform(3.0, 6.0)

            crf_x  = max_x / rms_x if rms_x > 0 else 1.0
            crf_y  = max_y / rms_y if rms_y > 0 else 1.0
            crf_z  = max_z / rms_z if rms_z > 0 else 1.0

            pkt = _build_injected_packet(
                seq=i, node_id=node_id,
                ts_ms=int(time.time() * 1000),
                mean_x=mean_x,  mean_y=mean_y,  mean_z=mean_z,
                rms_x=rms_x,    rms_y=rms_y,    rms_z=rms_z,
                std_x=std_x,    std_y=std_y,    std_z=std_z,
                max_x=max_x,    max_y=max_y,    max_z=max_z,
                min_x=min_x,    min_y=min_y,    min_z=min_z,
                p2p_x=p2p_x,    p2p_y=p2p_y,    p2p_z=p2p_z,
                skew_x=skew_x,  skew_y=skew_y,  skew_z=skew_z,
                kurt_x=kurt_x,  kurt_y=kurt_y,  kurt_z=kurt_z,
                crf_x=crf_x,    crf_y=crf_y,    crf_z=crf_z,
            )

            try:
                sock.sendall(pkt)
                # Drain ACK byte
                sock.setblocking(False)
                try:
                    sock.recv(1)
                except BlockingIOError:
                    pass
                sock.setblocking(True)
                sent += 1
                self.logger.info(f"  [Injection] Injected fake packet #{i + 1}/{num_packets} "
                                 f"(rms=({rms_x:.2f},{rms_y:.2f},{rms_z:.2f}))")
            except Exception as e:
                errors += 1
                self.logger.error(f"  [Injection] Send error on packet #{i + 1}: {e}")

            time.sleep(interval_sec)

        sock.close()
        self.logger.info(f"Injection complete: {sent}/{num_packets} packets sent, {errors} errors.")
