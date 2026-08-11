import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import type { EdgeNode, SecurityEvent } from '../types';
import { fetchNodes, fetchEvents } from '../services/api';
import { ShieldAlert, Server, Cpu, Activity, History, ArrowRight, Play, Pause, RefreshCw } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { useNavigate } from 'react-router-dom';

export const Dashboard = () => {
  const [nodes, setNodes] = useState<EdgeNode[]>([]);
  const [events, setEvents] = useState<SecurityEvent[]>([]);
  const [trafficHistory, setTrafficHistory] = useState<{ time: string, traffic: number }[]>([]);
  const [isMonitoring, setIsMonitoring] = useState(true);
  const navigate = useNavigate();

  const loadData = async () => {
    try {
      const [nodesData, eventsData] = await Promise.all([
        fetchNodes(),
        fetchEvents()
      ]);
      setNodes(nodesData);
      setEvents(eventsData.slice(0, 5));
      
      const totalTraffic = nodesData.reduce((acc, node) => acc + node.packets_sec, 0);
      setTrafficHistory(prev => {
        const newHistory = [...prev, { time: new Date().toLocaleTimeString([], { hour12: false }), traffic: Math.round(totalTraffic) }];
        return newHistory.length > 15 ? newHistory.slice(1) : newHistory;
      });
    } catch (err) {
      console.error("Failed to load data", err);
    }
  };

  useEffect(() => {
    loadData();
    let interval: NodeJS.Timeout;
    if (isMonitoring) {
      interval = setInterval(loadData, 3000);
    }
    return () => clearInterval(interval);
  }, [isMonitoring]);

  const onlineNodes = nodes.filter(n => n.status === 'online').length;
  const criticalCyber = nodes.filter(n => n.cyber_status === 'critical').length;
  const warningCyber = nodes.filter(n => n.cyber_status === 'warning').length;
  const criticalPhysical = nodes.filter(n => n.physical_status === 'critical').length;
  const warningPhysical = nodes.filter(n => n.physical_status === 'warning').length;

  const getStatusProps = (criticalCount: number, warningCount: number) => {
    if (criticalCount > 0) return { text: `${criticalCount} CRITICAL`, textColor: 'text-red-600', bgColor: 'bg-red-100', iconPulse: true };
    if (warningCount > 0) return { text: `${warningCount} WARNING`, textColor: 'text-amber-600', bgColor: 'bg-amber-100', iconPulse: false };
    return { text: 'NORMAL', textColor: 'text-green-600', bgColor: 'bg-green-100', iconPulse: false };
  };

  const cyberProps = getStatusProps(criticalCyber, warningCyber);
  const physicalProps = getStatusProps(criticalPhysical, warningPhysical);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <h1 className="text-2xl font-bold text-slate-800 tracking-tight">Command Center</h1>
        <div className="flex items-center gap-2">
          <button 
            onClick={() => loadData()} 
            className="flex items-center gap-2 px-3 py-1.5 text-sm font-medium text-slate-700 bg-white border border-slate-200 rounded-md hover:bg-slate-50 transition-colors"
          >
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
          <button 
            onClick={() => setIsMonitoring(!isMonitoring)} 
            className={`flex items-center gap-2 px-3 py-1.5 text-sm font-medium rounded-md border transition-colors ${
              isMonitoring ? 'text-amber-700 bg-amber-50 border-amber-200 hover:bg-amber-100' : 'text-green-700 bg-green-50 border-green-200 hover:bg-green-100'
            }`}
          >
            {isMonitoring ? <><Pause className="w-4 h-4" /> Pause Feed</> : <><Play className="w-4 h-4" /> Resume Feed</>}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="hover:shadow-md transition-shadow cursor-pointer" onClick={() => navigate('/nodes')}>
          <CardContent className="py-5 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-slate-500">Edge Nodes</p>
              <h4 className="text-3xl font-bold text-slate-800 mt-1">{onlineNodes} <span className="text-sm font-normal text-slate-500">/ {nodes.length} Online</span></h4>
            </div>
            <div className="w-12 h-12 bg-slate-100 rounded-full flex items-center justify-center text-slate-600">
              <Server className="w-6 h-6" />
            </div>
          </CardContent>
        </Card>
        
        <Card className="hover:shadow-md transition-shadow cursor-pointer" onClick={() => navigate('/security')}>
          <CardContent className="py-5 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-slate-500">Cyber Status</p>
              <h4 className={`text-xl font-bold mt-1 ${cyberProps.textColor}`}>
                {cyberProps.text}
              </h4>
            </div>
            <div className={`w-12 h-12 rounded-full flex items-center justify-center ${cyberProps.bgColor} ${cyberProps.textColor} ${cyberProps.iconPulse ? 'animate-pulse' : ''}`}>
              <ShieldAlert className="w-6 h-6" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="py-5 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-slate-500">Physical Status</p>
              <h4 className={`text-xl font-bold mt-1 ${physicalProps.textColor}`}>
                {physicalProps.text}
              </h4>
            </div>
            <div className={`w-12 h-12 rounded-full flex items-center justify-center ${physicalProps.bgColor} ${physicalProps.textColor} ${physicalProps.iconPulse ? 'animate-pulse' : ''}`}>
              <Activity className="w-6 h-6" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="py-5 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-slate-500">Federation Round</p>
              <h4 className="text-3xl font-bold text-slate-800 mt-1">#04</h4>
            </div>
            <div className="w-12 h-12 bg-blue-50 rounded-full flex items-center justify-center text-blue-600">
              <Cpu className="w-6 h-6" />
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="col-span-2">
          <CardHeader>
            <CardTitle>Network Traffic (Global)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-64 w-full mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trafficHistory}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis dataKey="time" stroke="#94a3b8" fontSize={12} tickMargin={10} />
                  <YAxis stroke="#94a3b8" fontSize={12} tickFormatter={(val) => `${val} p/s`} />
                  <Tooltip 
                    contentStyle={{ borderRadius: '8px', border: '1px solid #e2e8f0', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                    itemStyle={{ color: '#0f172a', fontWeight: 500 }}
                  />
                  <Line type="monotone" dataKey="traffic" stroke="#3b82f6" strokeWidth={3} dot={{ r: 4, strokeWidth: 2 }} activeDot={{ r: 6 }} animationDuration={500} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <History className="w-4 h-4 text-slate-500" />
              Recent Events
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {events.length === 0 ? (
                <p className="text-sm text-slate-500 text-center py-4">No recent events</p>
              ) : (
                events.map(event => (
                  <div key={event.id} className="flex gap-3 text-sm p-3 rounded-lg border border-slate-100 hover:bg-slate-50 transition-colors cursor-pointer" onClick={() => navigate('/security')}>
                    <div className="flex-shrink-0 mt-0.5">
                      <div className={`w-2.5 h-2.5 rounded-full mt-1 ${event.severity === 'critical' ? 'bg-red-500' : event.severity === 'warning' ? 'bg-amber-500' : 'bg-blue-500'}`} />
                    </div>
                    <div className="flex-1">
                      <p className="font-medium text-slate-800">
                        {event.node_id}: {event.prediction || event.event_desc}
                      </p>
                      <div className="flex items-center justify-between mt-1">
                        <p className="text-slate-500 text-xs">
                          {new Date(event.timestamp).toLocaleTimeString()} • {event.category}
                        </p>
                        <ArrowRight className="w-3 h-3 text-slate-400" />
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Edge Node Telemetry</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-slate-500 uppercase bg-slate-50 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3 font-semibold">Node</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 font-semibold">Cyber</th>
                  <th className="px-4 py-3 font-semibold">Physical</th>
                  <th className="px-4 py-3 font-semibold text-right">Traffic (pkts/s)</th>
                  <th className="px-4 py-3 font-semibold text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {nodes.map(node => (
                  <tr key={node.node_id} className="hover:bg-slate-50 transition-colors group">
                    <td className="px-4 py-3 font-medium text-slate-800">{node.node_id}</td>
                    <td className="px-4 py-3"><Badge variant={node.status}>{node.status}</Badge></td>
                    <td className="px-4 py-3"><Badge variant={node.cyber_status}>{node.cyber_status}</Badge></td>
                    <td className="px-4 py-3"><Badge variant={node.physical_status}>{node.physical_status}</Badge></td>
                    <td className="px-4 py-3 text-right tabular-nums text-slate-600">{node.packets_sec.toFixed(0)}</td>
                    <td className="px-4 py-3 text-center">
                      <button onClick={() => navigate('/nodes')} className="text-blue-600 hover:text-blue-800 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
                        View Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
