import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Briefcase,
  Cpu,
  Database,
  RefreshCw,
  TrendingUp,
  ShieldAlert,
  ArrowUpRight,
  Server,
  Layers,
  Pause,
  Play,
  ExternalLink,
  Radio,
  Search,
} from 'lucide-react';
import { dashboardService, OverviewDashboardData } from '../services/api/dashboard.service';
import { MetricCard } from '../components/shared/MetricCard';
import { Badge } from '../components/shared/Badge';
import { LoadingSpinner } from '../components/shared/LoadingSpinner';
import { ErrorBanner } from '../components/shared/ErrorBanner';
import { InvestigationModal } from '../components/investigation/InvestigationModal';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
} from 'recharts';

export const Overview: React.FC = () => {
  const navigate = useNavigate();
  const [data, setData] = useState<OverviewDashboardData | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [lastRefreshed, setLastRefreshed] = useState<Date>(new Date());
  const [isAutoPolling, setIsAutoPolling] = useState<boolean>(true);

  // Investigation Mode Signature Feature
  const [investigatingTxId, setInvestigatingTxId] = useState<string | null>(null);

  const fetchData = async (showLoading = false) => {
    if (showLoading) setIsLoading(true);
    setError(null);
    try {
      const res = await dashboardService.getOverviewData();
      setData(res);
      setLastRefreshed(new Date());
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          'Failed to connect to FraudLens intelligence backend. Ensure FastAPI server is running on port 8000.'
      );
    } finally {
      if (showLoading) setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData(true);
  }, []);

  // Controlled polling interval (15 seconds)
  useEffect(() => {
    if (!isAutoPolling) return;
    const interval = setInterval(() => {
      fetchData(false);
    }, 15000);
    return () => clearInterval(interval);
  }, [isAutoPolling]);

  // Format charts data from real transaction list
  const transactionChartData = (data?.transactions || [])
    .slice()
    .reverse()
    .map((t) => ({
      name: new Date(t.tx_timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      amount: Number(t.amount),
      riskScore: Math.round(Number(t.ml_risk_score) * 100),
    }));

  // Risk bands chart data from ML statistics
  const riskDistributionData = [
    { name: 'Low', count: data?.mlStats?.by_risk_category?.LOW ?? 0, color: '#55E6A5' },
    { name: 'Medium', count: data?.mlStats?.by_risk_category?.MEDIUM ?? 0, color: '#F5B85C' },
    { name: 'High', count: data?.mlStats?.by_risk_category?.HIGH ?? 0, color: '#F5B85C' },
    { name: 'Critical', count: data?.mlStats?.by_risk_category?.CRITICAL ?? 0, color: '#F06A6A' },
  ];

  if (isLoading && !data) {
    return <LoadingSpinner message="Establishing connection with Cyber Forensics engine..." />;
  }

  return (
    <div className="space-y-6">
      {/* Top Action Toolbar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-[#111914] p-4 rounded-xl border border-[#26352D] card-glow">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-[#17211A] border border-[#55E6A5]/40 text-[#55E6A5] shadow-[0_0_15px_-3px_rgba(85,230,165,0.25)]">
            <Radio className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h2 className="text-sm font-bold font-heading text-[#E8F0EA] tracking-wide uppercase flex items-center space-x-2">
              <span>Financial Threat Intelligence Command Center</span>
            </h2>
            <p className="text-xs text-[#82968B] font-sans">
              Live multi-dimensional telemetry aggregated across deterministic SQL rules & Isolation Forest models.
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-2.5 text-xs font-mono">
          {/* Polling toggle */}
          <button
            onClick={() => setIsAutoPolling((p) => !p)}
            className={`flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg border transition ${
              isAutoPolling
                ? 'bg-[#17211A] text-[#55E6A5] border-[#55E6A5]/30'
                : 'bg-[#17211A] text-[#82968B] border-[#26352D]'
            }`}
            title={isAutoPolling ? 'Pause 15s auto-polling' : 'Resume 15s auto-polling'}
          >
            {isAutoPolling ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            <span>{isAutoPolling ? 'Live (15s)' : 'Paused'}</span>
          </button>

          <span className="text-[#82968B] hidden sm:inline">
            Sync: {lastRefreshed.toLocaleTimeString()}
          </span>

          <button
            onClick={() => fetchData(false)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-[#17211A] hover:bg-[#26352D] text-[#55E6A5] border border-[#26352D] transition"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Sync Telemetry</span>
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={() => fetchData(true)} />}

      {/* KPI Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Monitored Transactions"
          value={data?.metrics.totalTransactions.toLocaleString() ?? '—'}
          subtitle="Processed via dual SQL + ML engine"
          icon={Activity}
          glowColor="emerald"
          trend={{ value: 'Realtime', isPositive: true }}
        />
        <MetricCard
          title="Active Fraud Alerts"
          value={data?.metrics.activeAlerts ?? '—'}
          subtitle={`${data?.metrics.criticalAlerts ?? 0} Critical priority violations`}
          icon={AlertTriangle}
          glowColor={data?.metrics.criticalAlerts ? 'rose' : 'amber'}
          trend={{
            value: `${data?.metrics.criticalAlerts ?? 0} Critical`,
            isPositive: false,
          }}
        />
        <MetricCard
          title="Open Case Dossiers"
          value={data?.metrics.openCases ?? '—'}
          subtitle="Under active investigator review"
          icon={Briefcase}
          glowColor="amber"
          trend={{ value: 'Active', isPositive: true }}
        />
        <MetricCard
          title="ML Anomaly Rate"
          value={data?.mlStats ? `${data.mlStats.anomaly_rate_percent.toFixed(1)}%` : '—'}
          subtitle={`Avg Anomaly Score: ${data?.mlStats?.average_anomaly_score.toFixed(3) ?? '0.000'}`}
          icon={Cpu}
          glowColor="emerald"
          trend={{
            value: 'Isolation Forest',
            isPositive: true,
          }}
        />
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Transaction Ingestion & Risk Velocity Trend */}
        <div className="lg:col-span-2 bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#26352D]">
            <div>
              <h3 className="text-sm font-semibold font-heading text-[#E8F0EA] tracking-wide uppercase">
                Transaction Volume & Anomaly Velocity
              </h3>
              <p className="text-xs text-[#82968B]">
                Recent transaction throughput with continuous risk velocity telemetry ($ Amount vs Risk %)
              </p>
            </div>
            <div className="flex items-center space-x-3 text-xs font-mono">
              <span className="flex items-center space-x-1.5 text-[#55E6A5]">
                <span className="w-2 h-2 rounded-full bg-[#55E6A5]"></span>
                <span>Amount ($)</span>
              </span>
            </div>
          </div>

          <div className="h-64 w-full">
            {transactionChartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={transactionChartData}>
                  <defs>
                    <linearGradient id="cyberColorAmount" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#55E6A5" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#55E6A5" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#26352D" />
                  <XAxis dataKey="name" stroke="#82968B" fontSize={11} fontFamily="JetBrains Mono" />
                  <YAxis stroke="#82968B" fontSize={11} fontFamily="JetBrains Mono" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#111914',
                      borderColor: '#26352D',
                      borderRadius: '8px',
                      color: '#E8F0EA',
                      fontSize: '12px',
                      fontFamily: 'JetBrains Mono',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="amount"
                    stroke="#55E6A5"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#cyberColorAmount)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-[#82968B] text-xs font-mono">
                No recent transaction telemetry recorded. Ingest transactions to view live charts.
              </div>
            )}
          </div>
        </div>

        {/* Right: ML Risk Distribution */}
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5 card-glow">
          <div className="mb-4 pb-3 border-b border-[#26352D]">
            <h3 className="text-sm font-semibold font-heading text-[#E8F0EA] tracking-wide uppercase">
              ML Anomaly Distribution
            </h3>
            <p className="text-xs text-[#82968B]">
              Isolation Forest risk category segregation
            </p>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={riskDistributionData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#26352D" />
                <XAxis type="number" stroke="#82968B" fontSize={11} fontFamily="JetBrains Mono" />
                <YAxis dataKey="name" type="category" stroke="#82968B" fontSize={11} fontFamily="JetBrains Mono" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#111914',
                    borderColor: '#26352D',
                    borderRadius: '8px',
                    color: '#E8F0EA',
                    fontSize: '12px',
                    fontFamily: 'JetBrains Mono',
                  }}
                />
                <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                  {riskDistributionData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Two Surveillance Feeds: Alerts & Transactions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Alerts Feed */}
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#26352D]">
            <div className="flex items-center space-x-2">
              <ShieldAlert className="w-4 h-4 text-[#F06A6A]" />
              <h3 className="text-sm font-semibold font-heading text-[#E8F0EA] tracking-wide uppercase">
                Active Threat Alerts Feed
              </h3>
            </div>
            <button
              onClick={() => navigate('/alerts')}
              className="text-xs font-mono text-[#55E6A5] hover:underline flex items-center space-x-1"
            >
              <span>View All ({data?.alerts.length ?? 0})</span>
              <ExternalLink className="w-3 h-3" />
            </button>
          </div>

          <div className="overflow-x-auto">
            {data?.alerts && data.alerts.length > 0 ? (
              <table className="w-full text-left text-xs font-sans">
                <thead className="text-[10px] font-mono uppercase text-[#82968B] bg-[#080B09] border-b border-[#26352D]">
                  <tr>
                    <th className="py-2.5 px-3">Alert Rule</th>
                    <th className="py-2.5 px-3">Severity</th>
                    <th className="py-2.5 px-3">Risk Score</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#26352D]/60 font-mono">
                  {data.alerts.slice(0, 5).map((a) => (
                    <tr key={a.id} className="hover:bg-[#17211A] transition">
                      <td className="py-2.5 px-3 font-semibold text-[#E8F0EA] truncate max-w-[180px]">
                        {a.alert_title}
                      </td>
                      <td className="py-2.5 px-3">
                        <Badge value={a.severity} size="sm" />
                      </td>
                      <td className="py-2.5 px-3 font-semibold text-[#55E6A5]">
                        {Number(a.risk_score).toFixed(2)}
                      </td>
                      <td className="py-2.5 px-3">
                        <Badge value={a.status} size="sm" variant="outline" />
                      </td>
                      <td className="py-2.5 px-3 text-right">
                        <button
                          onClick={() => setInvestigatingTxId(a.transaction_id)}
                          className="px-2 py-0.5 text-[10px] rounded bg-[#17211A] hover:bg-[#55E6A5]/20 text-[#55E6A5] border border-[#26352D] transition"
                        >
                          Investigate
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="text-xs text-[#82968B] py-8 text-center font-mono">
                No active fraud alerts detected. System is running cleanly.
              </p>
            )}
          </div>
        </div>

        {/* Recent Ingested Transactions */}
        <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#26352D]">
            <div className="flex items-center space-x-2">
              <Activity className="w-4 h-4 text-[#55E6A5]" />
              <h3 className="text-sm font-semibold font-heading text-[#E8F0EA] tracking-wide uppercase">
                Recent Ingested Transactions
              </h3>
            </div>
            <button
              onClick={() => navigate('/transactions')}
              className="text-xs font-mono text-[#55E6A5] hover:underline flex items-center space-x-1"
            >
              <span>View All ({data?.transactions.length ?? 0})</span>
              <ExternalLink className="w-3 h-3" />
            </button>
          </div>

          <div className="overflow-x-auto">
            {data?.transactions && data.transactions.length > 0 ? (
              <table className="w-full text-left text-xs font-sans">
                <thead className="text-[10px] font-mono uppercase text-[#82968B] bg-[#080B09] border-b border-[#26352D]">
                  <tr>
                    <th className="py-2.5 px-3">Reference ID</th>
                    <th className="py-2.5 px-3">Type</th>
                    <th className="py-2.5 px-3">Amount</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3 text-right">Forensics</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#26352D]/60 font-mono">
                  {data.transactions.slice(0, 5).map((t) => (
                    <tr
                      key={t.id}
                      onClick={() => setInvestigatingTxId(t.id)}
                      className="hover:bg-[#17211A] transition cursor-pointer"
                    >
                      <td className="py-2.5 px-3 font-semibold text-[#55E6A5] truncate max-w-[130px]">
                        {t.external_tx_id}
                      </td>
                      <td className="py-2.5 px-3 text-[#82968B]">{t.tx_type}</td>
                      <td className="py-2.5 px-3 text-[#E8F0EA] font-semibold">
                        ${Number(t.amount).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                      </td>
                      <td className="py-2.5 px-3">
                        <Badge value={t.status} size="sm" />
                      </td>
                      <td className="py-2.5 px-3 text-right">
                        <span className="text-[10px] text-[#55E6A5] hover:underline">
                          Examine →
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="text-xs text-[#82968B] py-8 text-center font-mono">
                No recent transactions recorded in database.
              </p>
            )}
          </div>
        </div>
      </div>

      {/* System & Database Architecture Snapshot */}
      <div className="bg-[#111914] border border-[#26352D] rounded-xl p-5">
        <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#26352D]">
          <div className="flex items-center space-x-2.5">
            <Server className="w-4 h-4 text-[#55E6A5]" />
            <h3 className="text-sm font-semibold font-heading text-[#E8F0EA] tracking-wide uppercase">
              Database Core & Domain Table Storage
            </h3>
          </div>
          <div className="flex items-center space-x-2 text-xs font-mono text-[#55E6A5]">
            <span className="w-2 h-2 rounded-full bg-[#55E6A5] animate-pulse"></span>
            <span>PostgreSQL 16 ({data?.system?.database_dialect || 'psycopg'})</span>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3">
          {data?.system?.table_counts ? (
            Object.entries(data.system.table_counts).map(([tableName, count]) => (
              <div
                key={tableName}
                className="bg-[#080B09] border border-[#26352D] rounded-lg p-3 text-center"
              >
                <span className="block text-[10px] font-mono uppercase text-[#82968B] truncate">
                  {tableName}
                </span>
                <span className="block mt-1 text-base font-bold font-mono text-[#55E6A5]">
                  {count.toLocaleString()}
                </span>
              </div>
            ))
          ) : (
            <p className="text-xs text-[#82968B] col-span-full py-4 text-center font-mono">
              Retrieving domain table telemetry...
            </p>
          )}
        </div>
      </div>

      {/* Signature Feature: Investigation Mode Workspace */}
      {investigatingTxId && (
        <InvestigationModal
          transactionId={investigatingTxId}
          onClose={() => setInvestigatingTxId(null)}
        />
      )}
    </div>
  );
};
