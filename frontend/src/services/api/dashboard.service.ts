import { apiClient } from './client';
import { SystemStatus, FraudAlert, Transaction, MLStatistics, InvestigationCase } from '../../types';

export interface OverviewDashboardData {
  system: SystemStatus | null;
  alerts: FraudAlert[];
  transactions: Transaction[];
  mlStats: MLStatistics | null;
  cases: InvestigationCase[];
  metrics: {
    totalTransactions: number;
    activeAlerts: number;
    criticalAlerts: number;
    openCases: number;
    anomalyRate: number;
    dbLatencyMs: number;
  };
}

export const dashboardService = {
  async getOverviewData(): Promise<OverviewDashboardData> {
    // Parallel queries to real backend endpoints
    const [systemRes, alertsRes, txRes, mlRes, casesRes] = await Promise.allSettled([
      apiClient.get<SystemStatus>('/system/status'),
      apiClient.get<FraudAlert[]>('/alerts/?limit=10'),
      apiClient.get<Transaction[]>('/transactions/?limit=10'),
      apiClient.get<MLStatistics>('/ml/statistics'),
      apiClient.get<InvestigationCase[]>('/cases/?limit=5'),
    ]);

    const system = systemRes.status === 'fulfilled' ? systemRes.value.data : null;
    const alerts = alertsRes.status === 'fulfilled' ? alertsRes.value.data : [];
    const transactions = txRes.status === 'fulfilled' ? txRes.value.data : [];
    const mlStats = mlRes.status === 'fulfilled' ? mlRes.value.data : null;
    const cases = casesRes.status === 'fulfilled' ? casesRes.value.data : [];

    const totalTx = system?.table_counts?.transactions ?? transactions.length;
    const activeAlerts = alerts.filter(a => a.status === 'NEW' || a.status === 'IN_TRIAGE').length;
    const criticalAlerts = alerts.filter(a => a.severity === 'CRITICAL').length;
    const openCases = cases.filter(c => c.status === 'OPEN' || c.status === 'INVESTIGATING').length;
    const anomalyRate = mlStats?.anomaly_rate_percent ?? 0.0;
    const dbLatencyMs = system?.db_latency_ms ?? 0.0;

    return {
      system,
      alerts,
      transactions,
      mlStats,
      cases,
      metrics: {
        totalTransactions: totalTx,
        activeAlerts,
        criticalAlerts,
        openCases,
        anomalyRate,
        dbLatencyMs,
      },
    };
  },
};
