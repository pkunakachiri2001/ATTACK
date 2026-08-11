import socket
import time
import struct
from attacks.core.base_attack import Attack


class DuplicatePacketAttack(Attack):
    """
    Simulates an Active Duplicate Packet Attack.
    Sends the exact same packet (with the exact same sequence number) repeatedly.
    Spikes the `duplicate_packet_count` cyber feature rapidly.
    """

    def _run(self) -> None:
        cfg = self.config_manager.get("duplicate", {})
        duration = cfg.get("duration_sec", 30)
        interval = cfg.get("interval_ms", 100) / 1000.0

        target_ip = self.config_manager.get("server_ip", "127.0.0.1")
        target_port = self.config_manager.get("server_port", 9000)

        self.logger.info(f"Starting Duplicate Packet Attack")
        self._write_label("DuplicatePacketAttack")

        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((target_ip, target_port))

        start_time = time.time()
        # We lock the sequence number at 4000
        seq_num = 4000
        sent_count = 0

        try:
            # Pre-build the duplicate packet once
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

            while time.time() - start_time < duration:
                try:
                    s.sendall(packet)
                    sent_count += 1
                except Exception as e:
                    self.logger.warning(f"Failed to send: {e}")
                    break

                time.sleep(interval)

        finally:
            s.close()
            self._clear_label()
            self.logger.info(f"Duplicate Packet Attack complete. Sent: {sent_count}")
