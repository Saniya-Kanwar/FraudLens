# FraudLens — Entity-Relationship (ER) Model

This document outlines the relational data model for the **FraudLens** platform, detailing entity attributes, primary keys, foreign keys, cardinality, and indexing strategies.

---

## 1. Visual Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ AUDIT_LOGS : performs
    USERS ||--o{ CASES : manages
    USERS ||--o{ CASES : creates
    USERS ||--o{ CASE_NOTES : writes
    USERS ||--o{ CASE_EVIDENCE : uploads
    USERS ||--o{ FRAUD_RULES : authors

    CUSTOMERS ||--o{ ACCOUNTS : owns
    CUSTOMERS ||--o{ DEVICES : uses

    ACCOUNTS ||--o{ TRANSACTIONS : "source of"
    ACCOUNTS ||--o{ TRANSACTIONS : "destination of"
    
    MERCHANTS ||--o{ TRANSACTIONS : receives
    DEVICES ||--o{ TRANSACTIONS : originates_from

    TRANSACTIONS ||--o{ FRAUD_ALERTS : triggers
    FRAUD_RULES ||--o{ FRAUD_ALERTS : activates

    CASES ||--o{ FRAUD_ALERTS : groups
    CASES ||--o{ CASE_TRANSACTIONS : includes
    TRANSACTIONS ||--o{ CASE_TRANSACTIONS : attached_to

    CASES ||--o{ CASE_NOTES : contains
    CASES ||--o{ CASE_EVIDENCE : references

    TRANSACTIONS ||--o{ TRANSACTION_GRAPH_EDGES : manifests_as

    USERS {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        user_role role
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    CUSTOMERS {
        uuid id PK
        string external_customer_id UK
        string first_name
        string last_name
        string email
        string phone
        kyc_status kyc_status
        decimal baseline_risk_score
        jsonb metadata
        timestamp created_at
        timestamp updated_at
    }

    ACCOUNTS {
        uuid id PK
        uuid customer_id FK
        string account_number UK
        account_type account_type
        string currency
        decimal balance
        account_status status
        timestamp opened_at
        timestamp created_at
    }

    DEVICES {
        uuid id PK
        uuid customer_id FK
        string device_fingerprint UK
        string device_type
        string os
        string browser
        string ip_address
        boolean is_trusted
        timestamp first_seen_at
        timestamp last_seen_at
    }

    MERCHANTS {
        uuid id PK
        string merchant_name
        string merchant_category_code
        string country_code
        risk_level risk_level
        timestamp created_at
    }

    TRANSACTIONS {
        uuid id PK
        string external_tx_id UK
        uuid source_account_id FK
        uuid destination_account_id FK
        uuid merchant_id FK
        uuid device_id FK
        decimal amount
        string currency
        transaction_type tx_type
        transaction_channel channel
        transaction_status status
        decimal ml_risk_score
        decimal latitude
        decimal longitude
        jsonb raw_payload
        timestamp tx_timestamp
        timestamp created_at
    }

    FRAUD_RULES {
        uuid id PK
        string rule_code UK
        string name
        text description
        rule_severity severity
        jsonb condition_logic
        boolean is_active
        uuid created_by FK
        timestamp created_at
        timestamp updated_at
    }

    FRAUD_ALERTS {
        uuid id PK
        uuid transaction_id FK
        uuid rule_id FK
        uuid case_id FK
        string alert_title
        rule_severity severity
        decimal risk_score
        alert_status status
        jsonb context_data
        timestamp created_at
        timestamp resolved_at
    }

    CASES {
        uuid id PK
        string case_number UK
        string title
        text description
        case_priority priority
        case_status status
        uuid assigned_to_user_id FK
        uuid created_by_user_id FK
        decimal total_fraud_amount
        string closed_reason
        timestamp created_at
        timestamp updated_at
        timestamp closed_at
    }

    CASE_TRANSACTIONS {
        uuid id PK
        uuid case_id FK
        uuid transaction_id FK
        uuid added_by FK
        text notes
        timestamp added_at
    }

    CASE_NOTES {
        uuid id PK
        uuid case_id FK
        uuid author_id FK
        text content
        boolean is_internal
        timestamp created_at
        timestamp updated_at
    }

    CASE_EVIDENCE {
        uuid id PK
        uuid case_id FK
        uuid uploaded_by FK
        string file_name
        string file_url
        string file_hash
        bigint file_size_bytes
        string evidence_type
        text description
        timestamp created_at
    }

    TRANSACTION_GRAPH_EDGES {
        uuid id PK
        string source_entity_type
        uuid source_entity_id
        string target_entity_type
        uuid target_entity_id
        string edge_type
        decimal weight
        uuid transaction_id FK
        timestamp created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid user_id FK
        string action
        string resource_type
        string resource_id
        jsonb details
        string ip_address
        timestamp created_at
    }
```

---

## 2. Entity Descriptions & Domain Rules

### 2.1. Identity & Access Management (IAM)
- **USERS**: Stores system operators (analysts, investigators, auditors, administrators). Passwords hashed using Argon2id or bcrypt.
- **AUDIT_LOGS**: Append-only log recording every sensitive action (viewing PII, editing case status, modifying detection rules).

### 2.2. Core Entities
- **CUSTOMERS**: The primary real-world parties (individuals or businesses). Holds baseline KYC state and cumulative risk metrics.
- **ACCOUNTS**: Financial instruments (checking, savings, crypto wallet, credit card) owned by a customer.
- **DEVICES**: Hardware/browser fingerprint representations associated with logins and payments for device intelligence and velocity checks.
- **MERCHANTS**: Counterparties receiving card or wire payments, categorized by MCC (Merchant Category Code).

### 2.3. Transaction Ledger
- **TRANSACTIONS**: Immutable transaction records including monetary values, geographical metadata, ML risk scores, and raw JSON payloads for auditing and feature recalculation.
- **TRANSACTION_GRAPH_EDGES**: Pre-materialized directed graph links (e.g., `ACCOUNT_TO_ACCOUNT`, `CUSTOMER_TO_DEVICE`, `ACCOUNT_TO_MERCHANT`) facilitating fast graph queries without expensive multi-table joins.

### 2.4. Detection & Alerting
- **FRAUD_RULES**: Dynamic conditions authored by fraud engineers (e.g., velocity rules, threshold amounts, geographic impossibility).
- **FRAUD_ALERTS**: Real-time alerts generated when a transaction triggers a rule or exceeds an ML risk score threshold.

### 2.5. Investigation & Case Management
- **CASES**: Central dossiers grouping suspicious alerts and transactions under a unified investigation workflow.
- **CASE_TRANSACTIONS**: Association table linking transactions directly to an investigation docket with analyst commentary.
- **CASE_NOTES**: Collaborative commentary and investigative logs.
- **CASE_EVIDENCE**: Pointers to uploaded files (ID proofs, receipts, law enforcement requests) with cryptographic SHA-256 hashes for chain-of-custody verification.
