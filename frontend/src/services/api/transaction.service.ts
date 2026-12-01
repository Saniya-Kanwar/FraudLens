import { apiClient } from './client';
import { Transaction, TransactionIngestPayload, TransactionIngestResponse } from '../../types';

export interface ListTransactionsParams {
  account_id?: string;
  status?: string;
  min_risk_score?: number;
  skip?: number;
  limit?: number;
}

export const transactionService = {
  async listTransactions(params: ListTransactionsParams = {}): Promise<Transaction[]> {
    const response = await apiClient.get<Transaction[]>('/transactions/', { params });
    return response.data;
  },

  async getTransaction(id: string): Promise<Transaction> {
    const response = await apiClient.get<Transaction>(`/transactions/${id}`);
    return response.data;
  },

  async ingestTransaction(payload: TransactionIngestPayload): Promise<TransactionIngestResponse> {
    const response = await apiClient.post<TransactionIngestResponse>('/transactions/ingest', payload);
    return response.data;
  },
};
