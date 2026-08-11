import { useEffect, useState } from 'react';
import { Bell } from 'lucide-react';
import { fetchNodes } from '../../services/api';
import type { EdgeNode } from '../../types';

export const Header = () => {
  const [nodes, setNodes] = useState<EdgeNode[]>([]);

  useEffect(() => {
    const loadData = async () => {
      try {
        const nodesData = await fetchNodes();
        setNodes(nodesData);
      } catch (err) {
        console.error("Failed to fetch nodes for header", err);
      }
    };
    loadData();
    const interval = setInterval(loadData, 3000);
    return () => clearInterval(interval);
  }, []);

  const hasCritical = nodes.some(n => n.cyber_status === 'critical' || n.physical_status === 'critical');
  const hasWarning = nodes.some(n => n.cyber_status === 'warning' || n.physical_status === 'warning');

  let statusText = 'System Online';
  let statusColor = 'bg-green-500';
  let textColor = 'text-green-700';

  if (hasCritical) {
    statusText = 'Critical Alert';
    statusColor = 'bg-red-500';
    textColor = 'text-red-700';
  } else if (hasWarning) {
    statusText = 'Warning State';
    statusColor = 'bg-amber-500';
    textColor = 'text-amber-700';
  }

  return (
    <header className="h-14 bg-white border-b border-slate-200 flex items-center justify-between px-6 z-10 sticky top-0">
      <div className="flex items-center gap-2">
        <div className={`w-2.5 h-2.5 rounded-full ${statusColor} ${hasCritical ? 'animate-pulse' : ''}`} />
        <span className={`text-sm font-semibold ${textColor}`}>{statusText}</span>
      </div>
      <div className="flex items-center gap-4">
        <button className="text-slate-400 hover:text-slate-600 relative">
          <Bell className="w-5 h-5" />
          {hasCritical && <span className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 bg-red-500 rounded-full border-2 border-white" />}
        </button>
        <div className="h-8 w-8 rounded-md bg-slate-100 flex items-center justify-center text-slate-600 border border-slate-200 font-semibold text-sm">
          OP
        </div>
      </div>
    </header>
  );
};
