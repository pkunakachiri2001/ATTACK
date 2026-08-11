import type { EdgeNode, SecurityEvent } from '../types';

const API_BASE = 'http://localhost:8000/api';

export const fetchNodes = async (): Promise<EdgeNode[]> => {
  const res = await fetch(`${API_BASE}/nodes/`);
  return res.json();
};

export const fetchNode = async (nodeId: string): Promise<EdgeNode> => {
  const res = await fetch(`${API_BASE}/nodes/${nodeId}`);
  return res.json();
};

export const fetchEvents = async (category?: string): Promise<SecurityEvent[]> => {
  const url = category ? `${API_BASE}/events/?category=${category}` : `${API_BASE}/events/`;
  const res = await fetch(url);
  return res.json();
};
