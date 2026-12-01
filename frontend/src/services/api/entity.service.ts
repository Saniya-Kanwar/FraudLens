import { apiClient } from './client';
import { Customer, Account, Device } from '../../types';

export const entityService = {
  async listCustomers(params?: { skip?: number; limit?: number }): Promise<Customer[]> {
    const response = await apiClient.get<Customer[]>('/entities/customers', { params });
    return response.data;
  },

  async listAccounts(params?: { skip?: number; limit?: number }): Promise<Account[]> {
    const response = await apiClient.get<Account[]>('/entities/accounts', { params });
    return response.data;
  },

  async getCustomer(id: string): Promise<Customer> {
    const response = await apiClient.get<Customer>(`/entities/customers/${id}`);
    return response.data;
  },

  async getAccount(id: string): Promise<Account> {
    const response = await apiClient.get<Account>(`/entities/accounts/${id}`);
    return response.data;
  },

  async createCustomer(payload: {
    external_customer_id: string;
    first_name: string;
    last_name: string;
    email: string;
    kyc_status?: string;
  }): Promise<Customer> {
    const response = await apiClient.post<Customer>('/entities/customers', payload);
    return response.data;
  },

  async createAccount(payload: {
    customer_id: string;
    account_number: string;
    account_type: string;
    currency?: string;
    balance?: number;
  }): Promise<Account> {
    const response = await apiClient.post<Account>('/entities/accounts', payload);
    return response.data;
  },

  async registerDevice(payload: {
    customer_id?: string;
    device_fingerprint: string;
    device_type?: string;
    os?: string;
    browser?: string;
    ip_address?: string;
    is_trusted?: boolean;
  }): Promise<Device> {
    const response = await apiClient.post<Device>('/entities/devices', payload);
    return response.data;
  },
};
