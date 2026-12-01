-- ============================================================================
-- FraudLens Database Schema Migration
-- Migration: 001_initial_schema.sql
-- Database: PostgreSQL 16
-- Description: Initial schema definition for FraudLens fraud investigation platform.
-- ============================================================================

-- 1. Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================================
-- 2. Enumerated Types (ENUMs)
-- ============================================================================

CREATE TYPE user_role AS ENUM (
    'ADMIN',
    'SENIOR_INVESTIGATOR',
    'ANALYST',
    'AUDITOR'
);

CREATE TYPE kyc_status AS ENUM (
    'UNVERIFIED',
    'PENDING',
    'VERIFIED',
    'REJECTED'
);

CREATE TYPE account_type AS ENUM (
    'CHECKING',
    'SAVINGS',
    'CREDIT_CARD',
    'CRYPTO_WALLET',
    'LOAN'
);

CREATE TYPE account_status AS ENUM (
    'ACTIVE',
    'FROZEN',
    'SUSPENDED',
    'CLOSED'
);

CREATE TYPE risk_level AS ENUM (
    'LOW',
    'MEDIUM',
    'HIGH',
    'CRITICAL'
);

CREATE TYPE transaction_type AS ENUM (
    'DEPOSIT',
    'WITHDRAWAL',
    'TRANSFER',
    'PAYMENT',
    'REFUND'
);

CREATE TYPE transaction_channel AS ENUM (
    'WEB',
    'MOBILE_APP',
    'POS_TERMINAL',
    'ATM',
    'WIRE_TRANSFER',
    'API'
);

CREATE TYPE transaction_status AS ENUM (
    'PENDING',
    'COMPLETED',
    'DECLINED',
    'FLAGGED_BLOCKED'
);

CREATE TYPE rule_severity AS ENUM (
    'LOW',
    'MEDIUM',
    'HIGH',
    'CRITICAL'
);

CREATE TYPE alert_status AS ENUM (
    'NEW',
    'IN_TRIAGE',
    'ESCALATED_TO_CASE',
    'DISMISSED_FALSE_POSITIVE',
    'RESOLVED'
);

CREATE TYPE case_priority AS ENUM (
    'LOW',
    'MEDIUM',
    'HIGH',
    'URGENT'
);

CREATE TYPE case_status AS ENUM (
    'NEW',
    'ASSIGNED',
    'UNDER_INVESTIGATION',
    'PENDING_REVIEW',
    'RESOLVED_CONFIRMED_FRAUD',
    'RESOLVED_FALSE_POSITIVE',
    'CLOSED'
);

-- ============================================================================
-- 3. Utility Trigger Function for updated_at
-- ============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 4. Identity & Access Management (IAM) & Auditing
-- ============================================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role user_role NOT NULL DEFAULT 'ANALYST',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100) NOT NULL,
    resource_id VARCHAR(100),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_address VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_logs_user_id ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);

-- ============================================================================
-- 5. Core Entities (Customers, Accounts, Devices, Merchants)
-- ============================================================================

CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_customer_id VARCHAR(100) NOT NULL UNIQUE,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    kyc_status kyc_status NOT NULL DEFAULT 'PENDING',
    baseline_risk_score NUMERIC(5, 4) DEFAULT 0.0000 CHECK (baseline_risk_score >= 0.0000 AND baseline_risk_score <= 1.0000),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER trg_customers_updated_at
    BEFORE UPDATE ON customers
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE INDEX idx_customers_external_id ON customers(external_customer_id);
CREATE INDEX idx_customers_kyc_status ON customers(kyc_status);
CREATE INDEX idx_customers_risk_score ON customers(baseline_risk_score);

CREATE TABLE accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
    account_number VARCHAR(64) NOT NULL UNIQUE,
    account_type account_type NOT NULL DEFAULT 'CHECKING',
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    balance NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    status account_status NOT NULL DEFAULT 'ACTIVE',
    opened_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER trg_accounts_updated_at
    BEFORE UPDATE ON accounts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE INDEX idx_accounts_customer_id ON accounts(customer_id);
CREATE INDEX idx_accounts_status ON accounts(status);
CREATE INDEX idx_accounts_account_number ON accounts(account_number);

CREATE TABLE devices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id) ON DELETE SET NULL,
    device_fingerprint VARCHAR(255) NOT NULL UNIQUE,
    device_type VARCHAR(50),
    os VARCHAR(50),
    browser VARCHAR(50),
    ip_address VARCHAR(45),
    is_trusted BOOLEAN NOT NULL DEFAULT FALSE,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_devices_customer_id ON devices(customer_id);
CREATE INDEX idx_devices_fingerprint ON devices(device_fingerprint);
CREATE INDEX idx_devices_ip_address ON devices(ip_address);

CREATE TABLE merchants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    merchant_name VARCHAR(200) NOT NULL,
    merchant_category_code VARCHAR(10) NOT NULL,
    country_code VARCHAR(3) NOT NULL DEFAULT 'USA',
    risk_level risk_level NOT NULL DEFAULT 'LOW',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_merchants_mcc ON merchants(merchant_category_code);
CREATE INDEX idx_merchants_risk_level ON merchants(risk_level);

-- ============================================================================
-- 6. Transactions Ledger
-- ============================================================================

CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_tx_id VARCHAR(100) NOT NULL UNIQUE,
    source_account_id UUID REFERENCES accounts(id) ON DELETE RESTRICT,
    destination_account_id UUID REFERENCES accounts(id) ON DELETE RESTRICT,
    merchant_id UUID REFERENCES merchants(id) ON DELETE SET NULL,
    device_id UUID REFERENCES devices(id) ON DELETE SET NULL,
    amount NUMERIC(15, 2) NOT NULL CHECK (amount >= 0.00),
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    tx_type transaction_type NOT NULL,
    channel transaction_channel NOT NULL,
    status transaction_status NOT NULL DEFAULT 'COMPLETED',
    ml_risk_score NUMERIC(5, 4) DEFAULT 0.0000 CHECK (ml_risk_score >= 0.0000 AND ml_risk_score <= 1.0000),
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    tx_timestamp TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_transactions_source ON transactions(source_account_id, tx_timestamp DESC);
CREATE INDEX idx_transactions_dest ON transactions(destination_account_id, tx_timestamp DESC);
CREATE INDEX idx_transactions_merchant ON transactions(merchant_id);
CREATE INDEX idx_transactions_device ON transactions(device_id);
CREATE INDEX idx_transactions_ml_risk_score ON transactions(ml_risk_score DESC);
CREATE INDEX idx_transactions_status ON transactions(status);
CREATE INDEX idx_transactions_timestamp ON transactions(tx_timestamp DESC);

-- ============================================================================
-- 7. Detection Rules & Alert Management
-- ============================================================================

CREATE TABLE fraud_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    description TEXT,
    severity rule_severity NOT NULL DEFAULT 'MEDIUM',
    condition_logic JSONB NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER trg_fraud_rules_updated_at
    BEFORE UPDATE ON fraud_rules
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE INDEX idx_fraud_rules_active ON fraud_rules(is_active);
CREATE INDEX idx_fraud_rules_code ON fraud_rules(rule_code);

-- Cases definition ahead of fraud_alerts foreign key
CREATE TABLE cases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_number VARCHAR(50) NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    priority case_priority NOT NULL DEFAULT 'MEDIUM',
    status case_status NOT NULL DEFAULT 'NEW',
    assigned_to_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    total_fraud_amount NUMERIC(15, 2) NOT NULL DEFAULT 0.00,
    closed_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMPTZ
);

CREATE TRIGGER trg_cases_updated_at
    BEFORE UPDATE ON cases
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE INDEX idx_cases_number ON cases(case_number);
CREATE INDEX idx_cases_status ON cases(status);
CREATE INDEX idx_cases_priority ON cases(priority);
CREATE INDEX idx_cases_assigned_user ON cases(assigned_to_user_id);
CREATE INDEX idx_cases_created_at ON cases(created_at DESC);

CREATE TABLE fraud_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_id UUID NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,
    rule_id UUID REFERENCES fraud_rules(id) ON DELETE SET NULL,
    case_id UUID REFERENCES cases(id) ON DELETE SET NULL,
    alert_title VARCHAR(255) NOT NULL,
    severity rule_severity NOT NULL DEFAULT 'MEDIUM',
    risk_score NUMERIC(5, 4) NOT NULL DEFAULT 0.0000 CHECK (risk_score >= 0.0000 AND risk_score <= 1.0000),
    status alert_status NOT NULL DEFAULT 'NEW',
    context_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMPTZ
);

CREATE INDEX idx_fraud_alerts_tx ON fraud_alerts(transaction_id);
CREATE INDEX idx_fraud_alerts_rule ON fraud_alerts(rule_id);
CREATE INDEX idx_fraud_alerts_case ON fraud_alerts(case_id);
CREATE INDEX idx_fraud_alerts_status ON fraud_alerts(status);
CREATE INDEX idx_fraud_alerts_severity ON fraud_alerts(severity);
CREATE INDEX idx_fraud_alerts_created_at ON fraud_alerts(created_at DESC);

-- ============================================================================
-- 8. Case Evidentiary Tables (Associations, Notes, Documents)
-- ============================================================================

CREATE TABLE case_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    transaction_id UUID NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,
    added_by UUID REFERENCES users(id) ON DELETE SET NULL,
    notes TEXT,
    added_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_case_transaction UNIQUE (case_id, transaction_id)
);

CREATE INDEX idx_case_transactions_case ON case_transactions(case_id);
CREATE INDEX idx_case_transactions_tx ON case_transactions(transaction_id);

CREATE TABLE case_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    author_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    content TEXT NOT NULL,
    is_internal BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER trg_case_notes_updated_at
    BEFORE UPDATE ON case_notes
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE INDEX idx_case_notes_case ON case_notes(case_id);
CREATE INDEX idx_case_notes_author ON case_notes(author_id);

CREATE TABLE case_evidence (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    file_name VARCHAR(255) NOT NULL,
    file_url VARCHAR(1000) NOT NULL,
    file_hash VARCHAR(64) NOT NULL, -- SHA-256 for chain of custody
    file_size_bytes BIGINT NOT NULL,
    evidence_type VARCHAR(100) NOT NULL, -- e.g. ID_DOCUMENT, TRANSACTION_RECEIPT, POLICE_REPORT
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_case_evidence_case ON case_evidence(case_id);
CREATE INDEX idx_case_evidence_hash ON case_evidence(file_hash);

-- ============================================================================
-- 9. Transaction & Entity Graph Analysis
-- ============================================================================

CREATE TABLE transaction_graph_edges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_entity_type VARCHAR(50) NOT NULL, -- e.g., 'ACCOUNT', 'CUSTOMER', 'DEVICE'
    source_entity_id UUID NOT NULL,
    target_entity_type VARCHAR(50) NOT NULL, -- e.g., 'ACCOUNT', 'MERCHANT', 'DEVICE'
    target_entity_id UUID NOT NULL,
    edge_type VARCHAR(50) NOT NULL,          -- e.g., 'TRANSFERRED_TO', 'LOGGED_IN_WITH', 'PAID_TO'
    weight NUMERIC(15, 2) NOT NULL DEFAULT 1.00,
    transaction_id UUID REFERENCES transactions(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_graph_edges_source ON transaction_graph_edges(source_entity_type, source_entity_id);
CREATE INDEX idx_graph_edges_target ON transaction_graph_edges(target_entity_type, target_entity_id);
CREATE INDEX idx_graph_edges_type ON transaction_graph_edges(edge_type);
CREATE INDEX idx_graph_edges_tx ON transaction_graph_edges(transaction_id);
