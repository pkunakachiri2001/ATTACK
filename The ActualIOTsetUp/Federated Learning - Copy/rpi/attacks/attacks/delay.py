import socket
import time
import struct
import random
from attacks.core.base_attack import Attack


class DelayAttack(Attack):
    """
    Simulates Network Latency / Delay attacks (Jitter).
    Introduces artificial, randomized delays between packets.
    Spikes the `mean_interarrival_time` and `std_interarrival_time` features.
    """

    def _run(self) -> None:
        cfg = self.config_manager.get("delay", {})
        duration = cfg.get("duration_sec", 60)
        # Normal is ~100ms or 200ms depending on ESP32, we add up to 500ms jitter
        max_jitter_ms = cfg.get("max_jitter_ms", 500)

        target_ip = self.config_manager.get("server_ip", "127.0.0.1")
        target_port = self.config_manager.get("server_port", 9000)

        self.logger.info(f"Starting Delay Attack (Jitter up to {max_jitter_ms}ms)")
        self._write_label("DelayAttack")

        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((target_ip, target_port))

        start_time = time.time()
        seq_num = 2000
        sent_count = 0

        try:
            while time.time() - start_time < duration:
                # Add randomized delay
                jitter = random.uniform(0, max_jitter_ms / 1000.0)
                time.sleep(0.1 + jitter)

                magic = b"IoT\x00"
                node_id = 1
                version = 1
                timestamp = int(time.time() * 1000)
                
                features = [0.1] * 23
                features_bytes = struct.pack("<23f", *features)

                header = struct.pack("<4s H H I Q", magic, node_id, version, seq_num, timestamp)
                payload = header + features_bytes
                
                crc = sum(payload) & 0xFFFFFFFF
                packet = payload + struct.pack("<I", crc)

                try:
                    s.sendall(packet)
                    sent_count += 1
                except Exception as e:
                    self.logger.warning(f"Failed to send: {e}")
                    break

                seq_num += 1

        finally:
            s.close()
            self._clear_label()
            self.logger.info(f"Delay Attack complete. Sent: {sent_count}")
