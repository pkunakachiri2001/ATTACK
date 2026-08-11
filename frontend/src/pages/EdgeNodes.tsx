import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import type { EdgeNode } from '../types';
import { fetchNodes } from '../services/api';
import { Cpu, Server, Activity } from 'lucide-react';

export const EdgeNodes = () => {
  const [nodes, setNodes] = useState<EdgeNode[]>([]);

  useEffect(() => {
    const loadData = async () => {
      try {
        const nodesData = await fetchNodes();
        setNodes(nodesData);
      } catch (err) {
        console.error("Failed to load nodes", err);
      }
    };
    
    loadData();
    const interval = setInterval(loadData, 3000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800 tracking-tight">Edge Nodes</h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {nodes.map(node => (
          <Card key={node.node_id}>
            <CardHeader>
              <div className="flex items-center justify-between w-full">
                <div className="flex items-center gap-2">
                  <Server className="w-5 h-5 text-slate-500" />
                  <CardTitle>{node.node_id}</CardTitle>
                </div>
                <Badge variant={node.status}>{node.status}</Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-slate-500">IP Address</p>
                    <p className="font-medium text-slate-800">{node.ip}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Device</p>
                    <p className="font-medium text-slate-800 uppercase">{node.device.replace('_', ' ')}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Cyber Status</p>
                    <Badge variant={node.cyber_status}>{node.cyber_status}</Badge>
                  </div>
                  <div>
                    <p className="text-slate-500">Physical Status</p>
                    <Badge variant={node.physical_status}>{node.physical_status}</Badge>
                  </div>
                </div>

                <div className="pt-4 border-t border-slate-100 grid grid-cols-2 gap-4">
                  <div className="flex items-center gap-2">
                    <Activity className="w-4 h-4 text-slate-400" />
                    <span className="text-sm text-slate-600 font-mono">{node.packets_sec.toFixed(1)} pkts/s</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-slate-400" />
                    <span className="text-sm text-slate-600 font-mono">CPU: {node.cpu_usage.toFixed(1)}%</span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
};
