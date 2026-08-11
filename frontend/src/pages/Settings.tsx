import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Settings as SettingsIcon, Save, Database, Shield, Zap } from 'lucide-react';

export const Settings = () => {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800 tracking-tight flex items-center gap-2">
          <SettingsIcon className="w-7 h-7 text-slate-600" />
          System Settings
        </h1>
        <button className="flex items-center gap-2 px-4 py-2 bg-slate-900 text-white rounded-md text-sm font-medium hover:bg-slate-800 transition-colors">
          <Save className="w-4 h-4" /> Save Changes
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Zap className="w-5 h-5 text-amber-500"/> Anomaly Detection Thresholds</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-2">
              <label className="text-sm font-medium text-slate-700 flex justify-between">
                <span>Vibration Sensitivity (Physical)</span>
                <span className="text-slate-500">7.5g</span>
              </label>
              <input type="range" min="1" max="15" defaultValue="7.5" className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer" />
            </div>
            
            <div className="space-y-2">
              <label className="text-sm font-medium text-slate-700 flex justify-between">
                <span>Traffic Spike Threshold (Cyber)</span>
                <span className="text-slate-500">500 pkts/s</span>
              </label>
              <input type="range" min="100" max="1000" defaultValue="500" step="50" className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer" />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium text-slate-700 flex justify-between">
                <span>Prediction Confidence Minimum</span>
                <span className="text-slate-500">85%</span>
              </label>
              <input type="range" min="50" max="99" defaultValue="85" className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Shield className="w-5 h-5 text-blue-500"/> Federation Configuration</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Aggregation Strategy</label>
              <select className="w-full border border-slate-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-slate-500 focus:border-slate-500 sm:text-sm text-slate-700">
                <option>FedAvg</option>
                <option>FedProx</option>
                <option>FedOpt</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Minimum Clients Per Round</label>
              <input type="number" defaultValue={3} className="w-full border border-slate-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-slate-500 focus:border-slate-500 sm:text-sm text-slate-700" />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Target Accuracy</label>
              <input type="text" defaultValue="98.0%" className="w-full border border-slate-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-slate-500 focus:border-slate-500 sm:text-sm text-slate-700" />
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Database className="w-5 h-5 text-slate-500"/> Connectivity</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">MQTT Broker URL</label>
              <input type="text" defaultValue="mqtt://localhost:1883" className="w-full border border-slate-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-slate-500 focus:border-slate-500 sm:text-sm text-slate-700" />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Backend API URL</label>
              <input type="text" defaultValue="http://localhost:8000/api" className="w-full border border-slate-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-slate-500 focus:border-slate-500 sm:text-sm text-slate-700" />
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
