import { apiClient } from './client';
import { GraphDataResponse, MoneyFlowPathResponse } from '../../types';

export const graphService = {
  async getEntityGraph(
    entityType: 'ACCOUNT' | 'CUSTOMER' | 'DEVICE' | 'MERCHANT' | string,
    entityId: string,
    depth: number = 2
  ): Promise<GraphDataResponse> {
    const response = await apiClient.get<GraphDataResponse>(
      `/graph/entity/${entityType.toUpperCase()}/${entityId}`,
      { params: { max_hops: depth } }
    );
    return response.data;
  },

  async traceMoneyFlow(
    sourceAccountId: string,
    destinationAccountId: string,
    maxDepth: number = 4
  ): Promise<MoneyFlowPathResponse> {
    const response = await apiClient.get<MoneyFlowPathResponse>('/graph/trace', {
      params: {
        source_type: 'ACCOUNT',
        source_id: sourceAccountId,
        target_type: 'ACCOUNT',
        target_id: destinationAccountId,
        max_depth: maxDepth,
      },
    });
    return response.data;
  },
};
