import { apiClient } from './client';
import { InvestigationCase, CaseDetail, CasePriority, CaseStatus } from '../../types';

export interface ListCasesParams {
  status?: CaseStatus | string;
  priority?: CasePriority | string;
  skip?: number;
  limit?: number;
}

export interface CreateCasePayload {
  title: string;
  description?: string;
  priority?: CasePriority;
  assigned_to_user_id?: string;
  alert_ids?: string[];
}

export interface UpdateCasePayload {
  title?: string;
  description?: string;
  priority?: CasePriority;
  status?: CaseStatus;
  assigned_to_user_id?: string;
  closed_reason?: string;
}

export const caseService = {
  async listCases(params: ListCasesParams = {}): Promise<InvestigationCase[]> {
    const response = await apiClient.get<InvestigationCase[]>('/cases/', { params });
    return response.data;
  },

  async getCase(id: string): Promise<CaseDetail> {
    const response = await apiClient.get<CaseDetail>(`/cases/${id}`);
    return response.data;
  },

  async createCase(payload: CreateCasePayload): Promise<InvestigationCase> {
    const response = await apiClient.post<InvestigationCase>('/cases/', payload);
    return response.data;
  },

  async updateCase(id: string, payload: UpdateCasePayload): Promise<InvestigationCase> {
    const response = await apiClient.patch<InvestigationCase>(`/cases/${id}`, payload);
    return response.data;
  },

  async addNote(caseId: string, content: string, isInternal: boolean = true) {
    const response = await apiClient.post(`/cases/${caseId}/notes`, {
      content,
      is_internal: isInternal,
    });
    return response.data;
  },

  async addEvidence(
    caseId: string,
    evidence: {
      file_name: string;
      file_url: string;
      file_hash: string;
      file_size_bytes: number;
      evidence_type: string;
      description?: string;
    }
  ) {
    const response = await apiClient.post(`/cases/${caseId}/evidence`, evidence);
    return response.data;
  },

  async attachTransaction(caseId: string, transactionId: string, notes?: string) {
    const response = await apiClient.post(`/cases/${caseId}/transactions`, {
      transaction_id: transactionId,
      notes,
    });
    return response.data;
  },
};
