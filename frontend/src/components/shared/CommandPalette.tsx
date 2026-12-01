import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search,
  LayoutDashboard,
  Activity,
  AlertOctagon,
  Briefcase,
  Share2,
  Users,
  Cpu,
  Bot,
  Database,
  ArrowRight,
  X,
  PlusCircle,
  ShieldAlert,
} from 'lucide-react';

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
  onOpenInvestigation?: (txId: string) => void;
}

interface CommandItem {
  id: string;
  title: string;
  category: 'Navigation' | 'Action' | 'Forensic Query';
  icon: React.ComponentType<{ className?: string }>;
  action: () => void;
  shortcut?: string;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  isOpen,
  onClose,
  onOpenInvestigation,
}) => {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        if (isOpen) onClose();
      } else if (e.key === 'Escape' && isOpen) {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const defaultCommands: CommandItem[] = [
    {
      id: 'nav-overview',
      title: 'Command Center',
      category: 'Navigation',
      icon: LayoutDashboard,
      action: () => {
        navigate('/');
        onClose();
      },
      shortcut: 'G O',
    },
    {
      id: 'nav-tx',
      title: 'Transaction Intelligence',
      category: 'Navigation',
      icon: Activity,
      action: () => {
        navigate('/transactions');
        onClose();
      },
      shortcut: 'G T',
    },
    {
      id: 'nav-alerts',
      title: 'Threat Detection Center',
      category: 'Navigation',
      icon: AlertOctagon,
      action: () => {
        navigate('/alerts');
        onClose();
      },
      shortcut: 'G A',
    },
    {
      id: 'nav-cases',
      title: 'Case Management Docket',
      category: 'Navigation',
      icon: Briefcase,
      action: () => {
        navigate('/cases');
        onClose();
      },
      shortcut: 'G C',
    },
    {
      id: 'nav-graph',
      title: 'Graph Intelligence & Network',
      category: 'Navigation',
      icon: Share2,
      action: () => {
        navigate('/graph');
        onClose();
      },
      shortcut: 'G G',
    },
    {
      id: 'nav-entities',
      title: 'Customer & Account Intelligence',
      category: 'Navigation',
      icon: Users,
      action: () => {
        navigate('/entities');
        onClose();
      },
      shortcut: 'G E',
    },
    {
      id: 'nav-ml',
      title: 'ML Anomaly Detection Service',
      category: 'Navigation',
      icon: Cpu,
      action: () => {
        navigate('/ml');
        onClose();
      },
      shortcut: 'G M',
    },
    {
      id: 'nav-assistant',
      title: 'AI Investigation Copilot',
      category: 'Navigation',
      icon: Bot,
      action: () => {
        navigate('/assistant');
        onClose();
      },
      shortcut: 'G I',
    },
    {
      id: 'nav-system',
      title: 'Database & Engine Diagnostics',
      category: 'Navigation',
      icon: Database,
      action: () => {
        navigate('/system');
        onClose();
      },
      shortcut: 'G S',
    },
    {
      id: 'act-new-case',
      title: 'Open New Investigation Case',
      category: 'Action',
      icon: PlusCircle,
      action: () => {
        navigate('/cases');
        onClose();
      },
      shortcut: 'N C',
    },
    {
      id: 'act-ingest',
      title: 'Simulate / Ingest High-Risk Transaction',
      category: 'Action',
      icon: ShieldAlert,
      action: () => {
        navigate('/transactions');
        onClose();
      },
      shortcut: 'I T',
    },
  ];

  const filteredCommands = defaultCommands.filter(
    (cmd) =>
      cmd.title.toLowerCase().includes(query.toLowerCase()) ||
      cmd.category.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-24 px-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-150">
      <div className="w-full max-w-2xl bg-[#0D120F] border border-[#26352D] rounded-xl shadow-[0_0_50px_rgba(0,0,0,0.8)] overflow-hidden">
        {/* Search Input Bar */}
        <div className="flex items-center px-4 py-3.5 border-b border-[#26352D] bg-[#111914]">
          <Search className="w-5 h-5 text-[#55E6A5] mr-3 flex-shrink-0" />
          <input
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setSelectedIndex(0);
            }}
            placeholder="Type a command, route, or search transactions/cases..."
            autoFocus
            className="w-full bg-transparent text-[#E8F0EA] placeholder-[#82968B] text-sm focus:outline-none font-mono"
          />
          <button
            onClick={onClose}
            className="p-1 rounded text-[#82968B] hover:text-[#E8F0EA] hover:bg-[#17211A] transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Results List */}
        <div className="max-h-96 overflow-y-auto p-2 space-y-1">
          {filteredCommands.length > 0 ? (
            filteredCommands.map((cmd, idx) => {
              const Icon = cmd.icon;
              return (
                <div
                  key={cmd.id}
                  onClick={cmd.action}
                  onMouseEnter={() => setSelectedIndex(idx)}
                  className={`flex items-center justify-between px-3 py-2.5 rounded-lg cursor-pointer transition ${
                    idx === selectedIndex
                      ? 'bg-[#17211A] text-[#55E6A5] border border-[#55E6A5]/30'
                      : 'text-[#E8F0EA] hover:bg-[#111914] border border-transparent'
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <div
                      className={`p-1.5 rounded-md border ${
                        idx === selectedIndex
                          ? 'bg-[#55E6A5]/20 text-[#55E6A5] border-[#55E6A5]/40'
                          : 'bg-[#111914] text-[#82968B] border-[#26352D]'
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                    </div>
                    <div>
                      <p className="text-sm font-medium font-heading">{cmd.title}</p>
                      <span className="text-[10px] font-mono uppercase text-[#82968B]">
                        {cmd.category}
                      </span>
                    </div>
                  </div>
                  {cmd.shortcut && (
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#111914] text-[#82968B] border border-[#26352D]">
                      {cmd.shortcut}
                    </span>
                  )}
                </div>
              );
            })
          ) : (
            <div className="py-8 text-center text-[#82968B] font-mono text-xs">
              No matching commands or entities found for "{query}".
            </div>
          )}
        </div>

        {/* Footer shortcuts */}
        <div className="px-4 py-2 border-t border-[#26352D] bg-[#111914] flex items-center justify-between text-[11px] font-mono text-[#82968B]">
          <div className="flex items-center space-x-3">
            <span>
              <kbd className="px-1.5 py-0.5 bg-[#17211A] border border-[#26352D] rounded text-[#E8F0EA]">
                ↑↓
              </kbd>{' '}
              Navigate
            </span>
            <span>
              <kbd className="px-1.5 py-0.5 bg-[#17211A] border border-[#26352D] rounded text-[#E8F0EA]">
                ↵
              </kbd>{' '}
              Execute
            </span>
          </div>
          <span>
            <kbd className="px-1.5 py-0.5 bg-[#17211A] border border-[#26352D] rounded text-[#E8F0EA]">
              ESC
            </kbd>{' '}
            Close
          </span>
        </div>
      </div>
    </div>
  );
};
