import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Network, Activity, ShieldCheck, Database, CheckCircle2 } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';

const mockTrainingHistory = [
  { round: 'Round 1', accuracy: 65, loss: 0.8 },
  { round: 'Round 2', accuracy: 72, loss: 0.65 },
  { round: 'Round 3', accuracy: 81, loss: 0.45 },
  { round: 'Round 4', accuracy: 89, loss: 0.3 },
  { round: 'Round 5', accuracy: 92, loss: 0.22 },
  { round: 'Round 6', accuracy: 94, loss: 0.18 },
  { round: 'Round 7', accuracy: 95, loss: 0.15 },
  { round: 'Round 8', accuracy: 96, loss: 0.12 },
];

export const Federation = () => {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800 tracking-tight flex items-center gap-2">
          <Network className="w-7 h-7 text-blue-600" />
          Federated Learning
        </h1>
        <div className="px-3 py-1 bg-blue-100 text-blue-700 font-semibold rounded-md text-sm border border-blue-200">
          Global Model v0.8
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardContent className="py-5">
            <p className="text-sm font-medium text-slate-500">Current Round</p>
            <h4 className="text-3xl font-bold text-slate-800 mt-1">#08</h4>
            <p className="text-xs text-slate-400 mt-1">Status: Aggregating...</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-5">
            <p className="text-sm font-medium text-slate-500">Participating Nodes</p>
            <h4 className="text-3xl font-bold text-slate-800 mt-1">3 <span className="text-sm font-normal text-slate-500">/ 3</span></h4>
            <p className="text-xs text-slate-400 mt-1">100% participation</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-5">
            <p className="text-sm font-medium text-slate-500">Global Accuracy</p>
            <h4 className="text-3xl font-bold text-green-600 mt-1">96.0%</h4>
            <p className="text-xs text-slate-400 mt-1">+1.0% since last round</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="py-5">
            <p className="text-sm font-medium text-slate-500">Global Loss</p>
            <h4 className="text-3xl font-bold text-blue-600 mt-1">0.12</h4>
            <p className="text-xs text-slate-400 mt-1">-0.03 since last round</p>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Model Convergence (Accuracy vs Loss)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-72 w-full mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={mockTrainingHistory}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis dataKey="round" stroke="#94a3b8" fontSize={12} tickMargin={10} />
                  <YAxis yAxisId="left" stroke="#16a34a" fontSize={12} tickFormatter={(val) => `${val}%`} />
                  <YAxis yAxisId="right" orientation="right" stroke="#3b82f6" fontSize={12} />
                  <Tooltip 
                    contentStyle={{ borderRadius: '8px', border: '1px solid #e2e8f0', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                  />
                  <Legend verticalAlign="top" height={36}/>
                  <Line yAxisId="left" type="monotone" name="Accuracy" dataKey="accuracy" stroke="#16a34a" strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                  <Line yAxisId="right" type="monotone" name="Loss" dataKey="loss" stroke="#3b82f6" strokeWidth={3} dot={{ r: 4 }} activeDot={{ r: 6 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Client Contribution</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-6 mt-2">
              {[
                { node: 'EDGE-01', status: 'Completed', samples: 12400, accuracy: '95.2%' },
                { node: 'EDGE-02', status: 'Completed', samples: 15100, accuracy: '96.8%' },
                { node: 'EDGE-03', status: 'Aggregating', samples: 9800, accuracy: '94.5%' },
              ].map((client) => (
                <div key={client.node} className="flex items-center justify-between p-4 bg-slate-50 border border-slate-100 rounded-lg">
                  <div className="flex items-center gap-3">
                    <Database className="w-5 h-5 text-slate-400" />
                    <div>
                      <p className="font-semibold text-slate-800">{client.node}</p>
                      <p className="text-xs text-slate-500">Trained on {client.samples.toLocaleString()} samples</p>
                    </div>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <div className="flex items-center gap-1.5">
                      {client.status === 'Completed' ? (
                         <CheckCircle2 className="w-4 h-4 text-green-500" />
                      ) : (
                         <Activity className="w-4 h-4 text-blue-500 animate-pulse" />
                      )}
                      <span className={`text-sm font-medium ${client.status === 'Completed' ? 'text-green-700' : 'text-blue-700'}`}>
                        {client.status}
                      </span>
                    </div>
                    <p className="text-xs font-mono text-slate-500">Local Acc: {client.accuracy}</p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
