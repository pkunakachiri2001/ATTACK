import socket
import time
import struct
import random
from attacks.core.base_attack import Attack


class PacketLossAttack(Attack):
    """
    Simulates packet loss / drop attacks.
    Since we can't easily drop ESP32 packets in mid-air from a 3rd laptop, 
    we simulate it by sending legitimate-looking packets but intentionally 
    skipping sequence numbers.
    This spikes the `sequence_number_gap` and `packet_loss_rate` features.
    """

    def _run(self) -> None:
        cfg = self.config_manager.get("packetloss", {})
        duration = cfg.get("duration_sec", 60)
        interval = cfg.get("interval_ms", 200) / 1000.0
        drop_probability = cfg.get("drop_probability", 0.3)

        target_ip = self.config_manager.get("server_ip", "127.0.0.1")
        target_port = self.config_manager.get("server_port", 9000)

        self.logger.info(f"Starting Packet Loss simulation ({drop_probability*100}% drop rate)")
        self._write_label("PacketLossAttack")

        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((target_ip, target_port))

        start_time = time.time()
        seq_num = 1000
        sent_count = 0
        dropped_count = 0

        try:
            while time.time() - start_time < duration:
                # Decide if this packet "dropped"
                if random.random() < drop_probability:
                    dropped_count += 1
                    seq_num += 1
                    time.sleep(interval)
                    continue

                # Build a valid-looking packet but with our jumping sequence number
                magic = b"IoT\x00"
                node_id = 1
                version = 1
                timestamp = int(time.time() * 1000)
                
                features = [0.1] * 23 # Dummy sensor data
                features_bytes = struct.pack("<23f", *features)

                header = struct.pack("<4s H H I Q", magic, node_id, version, seq_num, timestamp)
                payload = header + features_bytes
                
                # Dummy CRC
                crc = sum(payload) & 0xFFFFFFFF
                packet = payload + struct.pack("<I", crc)

                try:
                    s.sendall(packet)
                    sent_count += 1
                except Exception as e:
                    self.logger.warning(f"Failed to send: {e}")
                    break

                seq_num += 1
                time.sleep(interval)

        finally:
            s.close()
            self._clear_label()
            self.logger.info(f"Packet Loss complete. Sent: {sent_count}, 'Dropped': {dropped_count}")
