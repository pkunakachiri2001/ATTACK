import { NavLink } from 'react-router-dom';
import { Activity, ShieldAlert, Cpu, Network, Settings } from 'lucide-react';
import clsx from 'clsx';

const navItems = [
  { name: 'Command Center', path: '/dashboard', icon: Activity },
  { name: 'Edge Nodes', path: '/nodes', icon: Cpu },
  { name: 'Security Center', path: '/security', icon: ShieldAlert },
  { name: 'Federated Learning', path: '/federation', icon: Network },
  { name: 'Settings', path: '/settings', icon: Settings },
];

export const Sidebar = () => {
  return (
    <div className="w-64 bg-slate-900 text-slate-300 flex flex-col border-r border-slate-800">
      <div className="h-14 flex items-center px-4 font-semibold text-slate-100 border-b border-slate-800">
        IoT Cyber Research
      </div>
      <nav className="flex-1 py-4 space-y-1 px-2">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.name}
              to={item.path}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors',
                  isActive ? 'bg-slate-800 text-white' : 'hover:bg-slate-800/50 hover:text-white'
                )
              }
            >
              <Icon className="w-4 h-4" />
              {item.name}
            </NavLink>
          );
        })}
      </nav>
      <div className="p-4 text-xs text-slate-500 border-t border-slate-800">
        v0.1.0 Research Prototype
      </div>
    </div>
  );
};
