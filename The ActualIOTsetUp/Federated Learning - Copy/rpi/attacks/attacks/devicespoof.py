import socket
import time
import struct
from attacks.core.base_attack import Attack


class DeviceSpoofAttack(Attack):
    """
    Simulates Device Spoofing / Identity impersonation.
    Sends perfectly valid packets, but sets the node_id to a different device.
    This creates an anomaly if that node ID is not expected or if multiple
    nodes appear to have the same IP address.
    """

    def _run(self) -> None:
        cfg = self.config_manager.get("devicespoof", {})
        duration = cfg.get("duration_sec", 30)
        interval = cfg.get("interval_ms", 200) / 1000.0
        spoofed_node_id = cfg.get("spoofed_node_id", 99)

        target_ip = self.config_manager.get("server_ip", "127.0.0.1")
        target_port = self.config_manager.get("server_port", 9000)

        self.logger.info(f"Starting Device Spoof Attack (Impersonating Node {spoofed_node_id})")
        self._write_label("DeviceSpoofAttack")

        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((target_ip, target_port))

        start_time = time.time()
        seq_num = 3000
        sent_count = 0

        try:
            while time.time() - start_time < duration:
                magic = b"IoT\x00"
                version = 1
                timestamp = int(time.time() * 1000)
                
                features = [0.1] * 23
                features_bytes = struct.pack("<23f", *features)

                # Here we use the SPOOFED node ID instead of 1
                header = struct.pack("<4s H H I Q", magic, spoofed_node_id, version, seq_num, timestamp)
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
                time.sleep(interval)

        finally:
            s.close()
            self._clear_label()
            self.logger.info(f"Device Spoof Attack complete. Sent: {sent_count}")
