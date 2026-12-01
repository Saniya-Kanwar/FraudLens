import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  ShieldAlert,
  LayoutDashboard,
  Activity,
  AlertOctagon,
  Briefcase,
  Users,
  Share2,
  Cpu,
  Bot,
  Database,
  LogOut,
  UserCheck,
  ChevronLeft,
  ChevronRight,
  Terminal,
} from 'lucide-react';
import { useAuth } from '../../store/AuthContext';
import { Badge } from './Badge';

interface NavItem {
  name: string;
  to: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
}

interface NavGroup {
  group: string;
  items: NavItem[];
}

export const Sidebar: React.FC = () => {
  const { user, logout } = useAuth();
  const [isCollapsed, setIsCollapsed] = useState<boolean>(() => {
    return localStorage.getItem('fraudlens_sidebar_collapsed') === 'true';
  });

  const toggleCollapse = () => {
    const nextState = !isCollapsed;
    setIsCollapsed(nextState);
    localStorage.setItem('fraudlens_sidebar_collapsed', String(nextState));
  };

  const navGroups: NavGroup[] = [
    {
      group: 'Monitoring',
      items: [
        { name: 'Command Center', to: '/', icon: LayoutDashboard },
        { name: 'Transactions', to: '/transactions', icon: Activity },
        { name: 'Threat Detection', to: '/alerts', icon: AlertOctagon },
      ],
    },
    {
      group: 'Investigation',
      items: [
        { name: 'Case Management', to: '/cases', icon: Briefcase },
        { name: 'Graph Intelligence', to: '/graph', icon: Share2 },
        { name: 'Entity Intelligence', to: '/entities', icon: Users },
        { name: 'AI Copilot', to: '/assistant', icon: Bot },
      ],
    },
    {
      group: 'System',
      items: [
        { name: 'ML Intelligence', to: '/ml', icon: Cpu },
        { name: 'Database Analytics', to: '/system', icon: Database },
      ],
    },
  ];

  return (
    <aside
      className={`bg-[#0D120F] border-r border-[#26352D] flex flex-col justify-between h-screen sticky top-0 flex-shrink-0 select-none z-30 transition-all duration-300 ${isCollapsed ? 'w-20' : 'w-64'
        }`}
    >
      {/* Brand Header */}
      <div>
        <div className="px-4 py-4 border-b border-[#26352D] flex items-center justify-between">
          <div className="flex items-center space-x-3 overflow-hidden">
            <div className="p-2 bg-[#17211A] border border-[#55E6A5]/40 rounded-lg text-[#55E6A5] shadow-[0_0_15px_-3px_rgba(85,230,165,0.25)] flex-shrink-0">
              <ShieldAlert className="w-5 h-5" />
            </div>
            {!isCollapsed && (
              <div className="truncate">
                <span className="text-base font-bold tracking-tight text-[#E8F0EA] font-heading block">
                  FraudLens
                </span>
                <span className="block text-[9px] uppercase font-mono tracking-widest text-[#55E6A5]">
                  CYBER INTEL // SEC
                </span>
              </div>
            )}
          </div>
          <button
            onClick={toggleCollapse}
            title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="p-1.5 rounded-md text-[#82968B] hover:text-[#55E6A5] hover:bg-[#111914] border border-transparent hover:border-[#26352D] transition ml-1"
          >
            {isCollapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        {/* Navigation Groups */}
        <nav className="p-3 space-y-4 overflow-y-auto max-h-[calc(100vh-210px)]">
          {navGroups.map((group) => (
            <div key={group.group} className="space-y-1">
              {!isCollapsed ? (
                <div className="px-2.5 py-1 text-[10px] font-mono uppercase tracking-wider text-[#82968B] font-semibold flex items-center justify-between">
                  <span>{group.group}</span>
                </div>
              ) : (
                <div className="h-2 border-b border-[#26352D]/60 my-1"></div>
              )}
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  title={isCollapsed ? item.name : undefined}
                  className={({ isActive }) =>
                    `flex items-center space-x-3 px-3 py-2 rounded-lg text-xs font-medium transition-all ${isActive
                      ? 'bg-[#55E6A5]/10 text-[#55E6A5] border border-[#55E6A5]/30 font-semibold shadow-[0_0_12px_-2px_rgba(85,230,165,0.15)]'
                      : 'text-[#82968B] hover:text-[#E8F0EA] hover:bg-[#111914] border border-transparent'
                    } ${isCollapsed ? 'justify-center px-0' : ''}`
                  }
                >
                  <item.icon className="w-4 h-4 flex-shrink-0" />
                  {!isCollapsed && <span className="truncate">{item.name}</span>}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
      </div>

      {/* User profile & Logout Footer */}
      <div className="p-3 border-t border-[#26352D] bg-[#111914]/80">
        {!isCollapsed ? (
          <div>
            <div className="flex items-center space-x-2.5 mb-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-lg bg-[#17211A] border border-[#26352D] flex items-center justify-center text-[#55E6A5] font-mono text-xs font-semibold flex-shrink-0">
                <UserCheck className="w-4 h-4" />
              </div>
              <div className="truncate">
                <p className="text-xs font-semibold text-[#E8F0EA] truncate font-heading">
                  {user?.full_name || 'Investigator'}
                </p>
                <p className="text-[10px] text-[#82968B] font-mono truncate">
                  {user?.email || 'analyst@fraudlens.io'}
                </p>
              </div>
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-[#26352D]">
              <Badge value={user?.role || 'ANALYST'} size="sm" variant="subtle" />
              <button
                onClick={logout}
                title="Sign out of intelligence session"
                className="flex items-center space-x-1 text-xs text-[#F06A6A] hover:text-white font-mono px-2 py-1 rounded hover:bg-[#F06A6A]/20 transition border border-transparent hover:border-[#F06A6A]/40"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Exit</span>
              </button>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center space-y-2">
            <div className="w-8 h-8 rounded-lg bg-[#17211A] border border-[#26352D] flex items-center justify-center text-[#55E6A5]">
              <UserCheck className="w-4 h-4" />
            </div>
            <button
              onClick={logout}
              title="Sign Out"
              className="p-1.5 text-[#F06A6A] hover:bg-[#F06A6A]/20 rounded transition"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </aside>
  );
};
