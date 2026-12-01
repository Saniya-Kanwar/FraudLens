import React, { useState, useEffect } from 'react';
import {
  Activity,
  ShieldCheck,
  Clock,
  Search,
  Bell,
  Command,
  Database,
  Radio,
} from 'lucide-react';
import { useAuth } from '../../store/AuthContext';
import { apiClient } from '../../services/api/client';
import { CommandPalette } from './CommandPalette';
import { NotificationCenter } from './NotificationCenter';

interface NavbarProps {
  pageTitle?: string;
  subtitle?: string;
  dbLatencyMs?: number;
  onOpenInvestigation?: (txId: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  pageTitle = 'Command Center',
  subtitle = 'Real-time financial cyber surveillance and risk telemetry',
  dbLatencyMs,
  onOpenInvestigation,
}) => {
  const { user } = useAuth();
  const [isCommandOpen, setIsCommandOpen] = useState(false);
  const [isNotificationOpen, setIsNotificationOpen] = useState(false);
  const [currentTime, setCurrentTime] = useState('');
  const [liveLatency, setLiveLatency] = useState<number | null>(null);
  const [isProbing, setIsProbing] = useState<boolean>(true);

  // Real database latency probe
  useEffect(() => {
    let isMounted = true;
    const fetchLatency = async () => {
      try {
        const res = await apiClient.get('/health');
        if (isMounted) {
          const lat = res.data?.database?.latency_ms;
          if (typeof lat === 'number') {
            setLiveLatency(lat);
          }
          setIsProbing(false);
        }
      } catch {
        if (isMounted) {
          setIsProbing(false);
        }
      }
    };

    fetchLatency();
    const interval = setInterval(fetchLatency, 30000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setCurrentTime(
        now.toLocaleTimeString('en-US', {
          hour12: false,
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
          timeZone: 'UTC',
        })
      );
    };
    updateTime();
    const timer = setInterval(updateTime, 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <>
      <header className="h-16 bg-[#0D120F]/90 backdrop-blur border-b border-[#26352D] px-6 flex items-center justify-between sticky top-0 z-20 select-none">
        {/* Left: Page Title & Breadcrumb */}
        <div className="flex flex-col">
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-mono uppercase tracking-widest text-[#55E6A5]">
              SURVEILLANCE //
            </span>
            <h1 className="text-base font-bold text-[#E8F0EA] tracking-tight font-heading">
              {pageTitle}
            </h1>
          </div>
          <p className="text-xs text-[#82968B] font-sans truncate hidden sm:block">
            {subtitle}
          </p>
        </div>

        {/* Center: Universal Command Search Bar Trigger */}
        <div className="hidden md:flex items-center flex-1 max-w-md mx-6">
          <button
            onClick={() => setIsCommandOpen(true)}
            className="w-full flex items-center justify-between px-3.5 py-1.5 rounded-lg bg-[#111914] hover:bg-[#17211A] border border-[#26352D] hover:border-[#55E6A5]/40 text-xs font-mono text-[#82968B] transition group"
          >
            <div className="flex items-center space-x-2 truncate">
              <Search className="w-3.5 h-3.5 text-[#55E6A5] group-hover:scale-110 transition-transform" />
              <span className="truncate">Quick search transactions, entities, or commands...</span>
            </div>
            <kbd className="px-1.5 py-0.5 rounded bg-[#17211A] border border-[#26352D] text-[10px] text-[#55E6A5] flex items-center space-x-1 ml-2">
              <Command className="w-2.5 h-2.5" />
              <span>K</span>
            </kbd>
          </button>
        </div>

        {/* Right: Telemetry & Actions */}
        <div className="flex items-center space-x-3">
          {/* Mobile search icon */}
          <button
            onClick={() => setIsCommandOpen(true)}
            className="md:hidden p-2 rounded-lg bg-[#111914] border border-[#26352D] text-[#82968B] hover:text-[#55E6A5]"
            title="Search (Ctrl+K)"
          >
            <Search className="w-4 h-4" />
          </button>

          {/* Database latency telemetry */}
          <div className="hidden sm:flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-[#111914] border border-[#26352D] text-xs font-mono">
            <span
              className={`w-2 h-2 rounded-full ${
                isProbing && dbLatencyMs === undefined
                  ? 'bg-[#F5B85C] animate-pulse'
                  : (dbLatencyMs ?? liveLatency) !== null
                  ? 'bg-[#55E6A5] animate-pulse'
                  : 'bg-[#F06A6A]'
              }`}
            ></span>
            <span className="text-[#82968B]">DB:</span>
            <span
              className={`font-semibold ${
                (dbLatencyMs ?? liveLatency) !== null ? 'text-[#55E6A5]' : 'text-[#82968B]'
              }`}
            >
              {isProbing && dbLatencyMs === undefined
                ? 'PROBING...'
                : (dbLatencyMs ?? liveLatency) !== null
                ? `${(dbLatencyMs ?? liveLatency)!.toFixed(1)}ms`
                : 'UNAVAILABLE'}
            </span>
          </div>

          {/* Live Surveillance Badge */}
          <div className="hidden lg:flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#17211A] border border-[#55E6A5]/30 text-xs font-mono text-[#55E6A5]">
            <Radio className="w-3.5 h-3.5 text-[#55E6A5] animate-pulse" />
            <span className="font-semibold tracking-wider text-[11px]">ACTIVE</span>
          </div>

          {/* Live UTC Clock */}
          <div className="hidden xl:flex items-center space-x-1.5 text-xs font-mono text-[#82968B] px-2 py-1">
            <Clock className="w-3.5 h-3.5 text-[#82968B]" />
            <span>{currentTime || '00:00:00'} UTC</span>
          </div>

          {/* Notification Center Trigger */}
          <button
            onClick={() => setIsNotificationOpen(true)}
            className="relative p-2 rounded-lg bg-[#111914] hover:bg-[#17211A] border border-[#26352D] hover:border-[#55E6A5]/40 text-[#82968B] hover:text-[#E8F0EA] transition"
            title="Threat Notifications"
          >
            <Bell className="w-4 h-4" />
            <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-[#F06A6A]"></span>
          </button>
        </div>
      </header>

      {/* Global Modals */}
      <CommandPalette
        isOpen={isCommandOpen}
        onClose={() => setIsCommandOpen(false)}
        onOpenInvestigation={onOpenInvestigation}
      />
      <NotificationCenter
        isOpen={isNotificationOpen}
        onClose={() => setIsNotificationOpen(false)}
      />
    </>
  );
};
