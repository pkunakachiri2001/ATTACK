export interface EdgeNode {
  node_id: string;
  device: string;
  esp32_id?: string;
  ip: string;
  status: 'online' | 'offline';
  physical_status: 'normal' | 'warning' | 'critical';
  cyber_status: 'normal' | 'warning' | 'critical';
  model_version: string;
  federation_round: number;
  packets_sec: number;
  cpu_usage: number;
  memory_usage: number;
  vibration: number;
  temperature: number;
  humidity: number;
  last_seen: string;
}

export interface SecurityEvent {
  id: number;
  timestamp: string;
  node_id: string;
  category: 'CYBER' | 'PHYSICAL' | 'SYSTEM';
  severity: 'normal' | 'warning' | 'critical';
  event_desc: string;
  prediction?: string;
  confidence?: number;
  status: string;
}
