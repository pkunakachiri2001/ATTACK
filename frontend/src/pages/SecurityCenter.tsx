import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import type { SecurityEvent } from '../types';
import { fetchEvents } from '../services/api';
import { ShieldAlert } from 'lucide-react';

export const SecurityCenter = () => {
  const [events, setEvents] = useState<SecurityEvent[]>([]);

  useEffect(() => {
    const loadData = async () => {
      try {
        const eventsData = await fetchEvents('CYBER');
        setEvents(eventsData);
      } catch (err) {
        console.error("Failed to load events", err);
      }
    };
    
    loadData();
    const interval = setInterval(loadData, 3000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800 tracking-tight flex items-center gap-2">
          <ShieldAlert className="w-7 h-7 text-red-600" />
          Security Center
        </h1>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Active Threats & Events</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-slate-500 uppercase bg-slate-50 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3 font-semibold">Timestamp</th>
                  <th className="px-4 py-3 font-semibold">Severity</th>
                  <th className="px-4 py-3 font-semibold">Node</th>
                  <th className="px-4 py-3 font-semibold">Event</th>
                  <th className="px-4 py-3 font-semibold">Prediction</th>
                  <th className="px-4 py-3 font-semibold">Confidence</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {events.map(event => (
                  <tr key={event.id} className="hover:bg-slate-50/50">
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">{new Date(event.timestamp).toLocaleString()}</td>
                    <td className="px-4 py-3"><Badge variant={event.severity}>{event.severity}</Badge></td>
                    <td className="px-4 py-3 font-medium text-slate-800">{event.node_id}</td>
                    <td className="px-4 py-3 text-slate-600">{event.event_desc}</td>
                    <td className="px-4 py-3 font-medium text-red-600">{event.prediction || '-'}</td>
                    <td className="px-4 py-3 text-slate-600">{event.confidence ? `${(event.confidence * 100).toFixed(1)}%` : '-'}</td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-xs font-medium bg-amber-50 text-amber-700 border border-amber-200">
                        {event.status}
                      </span>
                    </td>
                  </tr>
                ))}
                {events.length === 0 && (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                      <div className="flex flex-col items-center justify-center">
                        <ShieldAlert className="w-8 h-8 text-green-500 mb-2 opacity-50" />
                        <p>No cyber security events detected.</p>
                      </div>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
