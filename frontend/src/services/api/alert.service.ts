import { apiClient } from './client';
import { FraudAlert, AlertStatus, RuleSeverity } from '../../types';

export interface ListAlertsParams {
  status?: AlertStatus | string;
  severity?: RuleSeverity | string;
  transaction_id?: string;
  skip?: number;
  limit?: number;
}

export const alertService = {
  async listAlerts(params: ListAlertsParams = {}): Promise<FraudAlert[]> {
    const response = await apiClient.get<FraudAlert[]>('/alerts/', { params });
    return response.data;
  },

  async getAlert(id: string): Promise<FraudAlert> {
    const response = await apiClient.get<FraudAlert>(`/alerts/${id}`);
    return response.data;
  },

  async triageAlert(id: string, newStatus: AlertStatus): Promise<FraudAlert> {
    const response = await apiClient.post<FraudAlert>(`/alerts/${id}/triage`, {
      status: newStatus,
    });
    return response.data;
  },
};
