// Core Domain Types for FraudLens

export type UserRole = 'ADMIN' | 'SENIOR_INVESTIGATOR' | 'ANALYST';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type RuleSeverity = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type AlertStatus = 'NEW' | 'IN_TRIAGE' | 'ESCALATED_TO_CASE' | 'CLOSED_BENIGN' | 'CLOSED_FALSE_POSITIVE';
export type CaseStatus = 'OPEN' | 'INVESTIGATING' | 'ESCALATED' | 'RESOLVED_FRAUD' | 'RESOLVED_BENIGN' | 'CLOSED';
export type CasePriority = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

export type TransactionType = 'DEPOSIT' | 'WITHDRAWAL' | 'TRANSFER' | 'PAYMENT' | 'REFUND';
export type TransactionChannel = 'WEB' | 'MOBILE_APP' | 'POS_TERMINAL' | 'ATM' | 'WIRE_TRANSFER' | 'API';
export type TransactionStatus = 'PENDING' | 'COMPLETED' | 'DECLINED' | 'FLAGGED_BLOCKED';

export interface Transaction {
  id: string;
  external_tx_id: string;
  source_account_id?: string | null;
  destination_account_id?: string | null;
  merchant_id?: string | null;
  device_id?: string | null;
  amount: number;
  currency: string;
  tx_type: TransactionType;
  channel: TransactionChannel;
  status: TransactionStatus;
  ml_risk_score: number;
  risk_level?: RiskLevel;
  latitude?: number | null;
  longitude?: number | null;
  raw_payload?: Record<string, any>;
  tx_timestamp: string;
  created_at: string;
}

export interface TransactionIngestPayload {
  external_tx_id: string;
  source_account_id?: string | null;
  destination_account_id?: string | null;
  merchant_id?: string | null;
  device_id?: string | null;
  amount: number;
  currency?: string;
  tx_type: TransactionType;
  channel: TransactionChannel;
  latitude?: number | null;
  longitude?: number | null;
  tx_timestamp?: string;
}

export interface TransactionIngestResponse {
  transaction: Transaction;
  alerts: FraudAlert[];
  fraud_detected: boolean;
}

export interface FraudAlert {
  id: string;
  transaction_id: string;
  rule_id?: string | null;
  case_id?: string | null;
  alert_title: string;
  severity: RuleSeverity;
  risk_score: number;
  status: AlertStatus;
  context_data: Record<string, any>;
  created_at: string;
  resolved_at?: string | null;
}

export interface CaseNote {
  id: string;
  case_id: string;
  author_id: string;
  content: string;
  is_internal: boolean;
  created_at: string;
}

export interface CaseEvidence {
  id: string;
  case_id: string;
  uploaded_by?: string | null;
  file_name: string;
  file_url: string;
  file_hash: string;
  file_size_bytes: number;
  evidence_type: string;
  description?: string | null;
  created_at: string;
}

export interface CaseTransactionItem {
  id: string;
  case_id: string;
  transaction_id: string;
  added_by?: string | null;
  notes?: string | null;
  added_at: string;
  transaction?: Transaction | null;
}

export interface InvestigationCase {
  id: string;
  case_number: string;
  title: string;
  description?: string | null;
  status: CaseStatus;
  priority: CasePriority;
  assigned_to_user_id?: string | null;
  created_by_user_id?: string | null;
  total_fraud_amount: number;
  closed_reason?: string | null;
  created_at: string;
  updated_at: string;
  closed_at?: string | null;
}

export interface CaseDetail extends InvestigationCase {
  notes: CaseNote[];
  evidence: CaseEvidence[];
  case_transactions: CaseTransactionItem[];
  alerts: FraudAlert[];
}

export interface Customer {
  id: string;
  external_customer_id: string;
  first_name: string;
  last_name: string;
  email: string;
  kyc_status: string;
  risk_level: string;
  accounts?: Account[];
  devices?: Device[];
}

export interface Account {
  id: string;
  customer_id?: string | null;
  account_number: string;
  account_type: string;
  currency: string;
  balance: number;
  status: string;
  risk_score: number;
  created_at: string;
}

export interface Device {
  id: string;
  customer_id?: string | null;
  device_fingerprint: string;
  device_type?: string | null;
  os?: string | null;
  browser?: string | null;
  ip_address?: string | null;
  is_trusted: boolean;
  first_seen_at: string;
  last_seen_at: string;
}

export interface GraphNode {
  id: string;
  type: string;
  label: string;
  risk_level?: string | null;
  metadata: Record<string, any>;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type: string;
  weight: number;
  transaction_id?: string | null;
  created_at: string;
}

export interface GraphDataResponse {
  root_node_id?: string | null;
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface MoneyFlowPathResponse {
  source: Record<string, string>;
  target: Record<string, string>;
  paths_count: number;
  paths: Array<Array<Record<string, any>>>;
}

export interface MLPrediction {
  transaction_id: string;
  model_version: string;
  anomaly_score: number;
  is_anomaly: boolean;
  risk_category: string;
  feature_snapshot?: Record<string, number>;
  prediction_timestamp?: string;
  explanation?: string;
}

export interface MLStatistics {
  total_scored_transactions: number;
  total_anomalies_detected: number;
  anomaly_rate_percent: number;
  average_anomaly_score: number;
  by_risk_category: {
    LOW: number;
    MEDIUM: number;
    HIGH: number;
    CRITICAL: number;
  };
  top_anomalous_transaction_ids: Array<{
    transaction_id: string;
    anomaly_score: number;
    risk_category: string;
  }>;
}

export interface ModelInfo {
  active_model: {
    model_version: string;
    algorithm: string;
    feature_count: number;
    feature_names: string[];
    hyperparameters: Record<string, any>;
    calibration: Record<string, any>;
    risk_bands: Record<string, string>;
  };
  latest_evaluation?: {
    metrics: {
      precision: number;
      recall: number;
      f1_score: number;
      roc_auc: number;
      accuracy: number;
    };
    confusion_matrix: {
      true_positives: number;
      false_positives: number;
      true_negatives: number;
      false_negatives: number;
    };
    score_separation: {
      mean_normal_score: number;
      mean_anomaly_score: number;
      score_delta: number;
    };
  } | null;
  complementary_architecture_note: string;
}

export interface SystemStatus {
  app_name: string;
  version: string;
  environment: string;
  database_connected: boolean;
  database_dialect: string;
  db_latency_ms: number;
  table_counts: Record<string, number>;
}
