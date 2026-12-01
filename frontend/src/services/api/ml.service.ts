import { apiClient } from './client';
import { MLPrediction, MLStatistics, ModelInfo } from '../../types';

export const mlService = {
  async predictTransaction(transactionId: string, persist: boolean = true): Promise<MLPrediction> {
    const response = await apiClient.post<MLPrediction>(
      `/ml/predict/${transactionId}`,
      null,
      { params: { persist } }
    );
    return response.data;
  },

  async getPrediction(transactionId: string): Promise<MLPrediction> {
    const response = await apiClient.get<MLPrediction>(`/ml/predictions/${transactionId}`, {
      params: { auto_generate: true },
    });
    return response.data;
  },

  async getStatistics(): Promise<MLStatistics> {
    const response = await apiClient.get<MLStatistics>('/ml/statistics');
    return response.data;
  },

  async getModelInfo(): Promise<ModelInfo> {
    const response = await apiClient.get<ModelInfo>('/ml/model-info');
    return response.data;
  },

  async trainModel(payload: {
    n_samples?: number;
    anomaly_ratio?: number;
    anomaly_threshold?: number;
    new_version?: string;
  }) {
    const response = await apiClient.post('/ml/train', payload);
    return response.data;
  },
};
