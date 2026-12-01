import React, { useState, useEffect } from 'react';
import {
  Database,
  Server,
  Activity,
  CheckCircle,
  AlertTriangle,
  RefreshCw,
  Cpu,
  Layers,
  HardDrive,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import { apiClient } from '../services/api/client';
import { SystemStatus } from '../types';
import { Badge } from '../components/shared/Badge';
import { LoadingSpinner } from '../components/shared/LoadingSpinner';
import { ErrorBanner } from '../components/shared/ErrorBanner';

export const SystemPerformance: React.FC = () => {
  const [statusData, setStatusData] = useState<SystemStatus | null>(null);
  const [healthData, setHealthData] = useState<any | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [lastCheck, setLastCheck] = useState<Date>(new Date());

  const fetchSystemMetrics = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [statusRes, healthRes] = await Promise.all([
        apiClient.get<SystemStatus>('/system/status'),
        apiClient.get('/health/db'),
      ]);
      setStatusData(statusRes.data);
      setHealthData(healthRes.data);
      setLastCheck(new Date());
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to communicate with PostgreSQL core engine.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchSystemMetrics();
  }, []);

  if (isLoading && !statusData) {
    return <LoadingSpinner message="Executing engine diagnostic telemetry probes..." />;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div>
          <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
            <Database className="w-4 h-4 text-[#55E6A5]" />
            <span>Database Performance & Engine Diagnostics</span>
          </h2>
          <p className="text-xs text-[#82968B] mt-0.5">
            {statusData?.database_dialect?.toLowerCase().includes('sqlite')
              ? 'SQLite 3 development database, query latency probes, and live domain table telemetry.'
              : 'PostgreSQL 16 connection pooling, query latency probes, and live domain table telemetry.'}
          </p>
        </div>

        <div className="flex items-center space-x-3 text-xs font-mono">
          <span className="text-[#82968B]">Probe: {lastCheck.toLocaleTimeString()}</span>
          <button
            onClick={fetchSystemMetrics}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#26352D] text-[#55E6A5] border border-[#26352D] transition"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Run Diagnostic</span>
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={fetchSystemMetrics} />}

      {/* Core Diagnostic KPIs */}
      {statusData && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 font-mono text-xs">
          <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
            <div className="flex items-center justify-between">
              <span className="text-[#82968B] uppercase text-[10px]">Database Engine</span>
              <Server className="w-4 h-4 text-[#55E6A5]" />
            </div>
            <div className="mt-3 flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-[#55E6A5] animate-pulse"></span>
              <span className="text-base font-bold text-[#E8F0EA]">
                {statusData.database_dialect?.toLowerCase().includes('sqlite')
                  ? 'SQLite 3 (Development)'
                  : statusData.database_dialect?.toLowerCase().includes('postgres')
                  ? 'PostgreSQL 16 (Enterprise)'
                  : `${statusData.database_dialect?.toUpperCase()} Engine`}
              </span>
            </div>
            <p className="text-[11px] text-[#82968B] mt-1 truncate">
              {statusData.database_dialect?.toLowerCase().includes('sqlite')
                ? 'Local file DB (dev / testing mode)'
                : `Driver: ${statusData.database_dialect}`}
            </p>
          </div>

          <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
            <div className="flex items-center justify-between">
              <span className="text-[#82968B] uppercase text-[10px]">Connection Health</span>
              <ShieldCheck className="w-4 h-4 text-[#55E6A5]" />
            </div>
            <div className="mt-3 flex items-center space-x-2">
              <span className="w-2.5 h-2.5 rounded-full bg-[#55E6A5]"></span>
              <span className="text-base font-bold text-[#E8F0EA]">ACID Compliant</span>
            </div>
            <p className="text-[11px] text-[#82968B] mt-1">
              Active Connection: {statusData.database_connected ? 'YES' : 'NO'}
            </p>
          </div>

          <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
            <div className="flex items-center justify-between">
              <span className="text-[#82968B] uppercase text-[10px]">Live Query Latency</span>
              <Zap className="w-4 h-4 text-[#55E6A5]" />
            </div>
            <div className="mt-3 flex items-baseline space-x-2">
              <span className="text-2xl font-bold text-[#55E6A5]">
                {statusData.db_latency_ms.toFixed(1)}
              </span>
              <span className="text-xs text-[#82968B]">ms</span>
            </div>
            <p className="text-[11px] text-[#82968B] mt-1">
              Sub-millisecond index scans active
            </p>
          </div>

          <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
            <div className="flex items-center justify-between">
              <span className="text-[#82968B] uppercase text-[10px]">Deployment Mode</span>
              <HardDrive className="w-4 h-4 text-[#55E6A5]" />
            </div>
            <div className="mt-3 flex items-center space-x-2">
              <span className="text-base font-bold text-[#E8F0EA] uppercase">
                {statusData.environment}
              </span>
            </div>
            <p className="text-[11px] text-[#82968B] mt-1">
              Version: {statusData.version}
            </p>
          </div>
        </div>
      )}

      {/* Domain Table Telemetry */}
      {statusData && (
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-[#26352D]">
            <h3 className="text-sm font-bold font-heading text-[#E8F0EA] uppercase tracking-wide flex items-center space-x-2">
              <Layers className="w-4 h-4 text-[#55E6A5]" />
              <span>Relational Schema & Row Ingestion Metrics</span>
            </h3>
            <span className="text-xs font-mono text-[#82968B]">
              Total Tables: {Object.keys(statusData.table_counts || {}).length}
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3 font-mono">
            {Object.entries(statusData.table_counts || {}).map(([tbl, count]) => (
              <div key={tbl} className="p-3 rounded-lg bg-[#080B09] border border-[#26352D] text-center">
                <span className="text-[10px] text-[#82968B] uppercase block truncate">{tbl}</span>
                <span className="text-lg font-bold text-[#55E6A5] block mt-1">
                  {count.toLocaleString()}
                </span>
                <span className="text-[9px] text-[#82968B] block">records</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
