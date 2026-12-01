# FraudLens — System Architecture Documentation

## 1. Executive Overview

**FraudLens** is an enterprise-grade financial fraud investigation and detection platform. It enables financial institutions, fintechs, and compliance teams to detect suspicious behavior, analyze complex multi-hop transaction networks, triage alerts, and manage fraud cases with an immutable audit trail.

The architecture is designed to fulfill four primary operational pillars:
1. **High-Throughput Ingestion & Real-Time Scoring**: Ingest transactions via REST APIs or batch files, evaluate deterministic business rules, and execute predictive Machine Learning (ML) inference.
2. **Interactive Entity-Relationship & Graph Intelligence**: Trace the flow of funds across accounts, cards, devices, IP addresses, and merchants to uncover fraud rings, mule networks, and structuring/smurfing patterns.
3. **Investigation & Case Management**: Provide analysts and investigators with actionable dossiers, collaborative notes, evidentiary timeline tracking, and regulatory report generation (e.g., Suspicious Activity Reports - SAR).
4. **Auditability & Zero-Trust Governance**: Maintain end-to-end audit logs, cryptographic record hashing where required, and role-based access control (RBAC).

---

## 2. High-Level Architecture Diagram

```mermaid
flowchart TD
    subgraph Ingestion["1. Ingestion Layer"]
        API[Core Banking / Payment Gateway] -->|REST / Webhooks| IngestAPI[FastAPI Ingestion Endpoint]
        Batch[Batch CSV/Parquet Feeds] -->|S3 / Storage Upload| IngestAPI
    end

    subgraph Messaging["2. Async Queue & Cache"]
        IngestAPI -->|Produce Transaction Events| RedisQueue[(Redis Stream / Celery Broker)]
        IngestAPI -->|Cache Warm Data & Rate Limits| RedisCache[(Redis Cache)]
    end

    subgraph DetectionEngine["3. Detection & Intelligence Engine"]
        RedisQueue --> Worker[Celery Async Workers]
        Worker --> RulesEngine[Deterministic Rule Engine]
        Worker --> MLInference[ML Scoring Service: LightGBM / XGBoost]
        RulesEngine --> AlertAggregator[Alert Evaluator & Aggregator]
        MLInference --> AlertAggregator
    end

    subgraph DataStorage["4. Persistence & Graph Storage"]
        AlertAggregator -->|Persist Transactions & Alerts| Postgres[(PostgreSQL 16 Primary DB)]
        Worker -->|Update Entity Links & Graph Edges| GraphEdges[Transaction Graph Edges in Postgres]
        AuditInterceptor[RBAC & Audit Logger] -->|Write Audit Trail| AuditTable[(Immutable Audit Logs)]
    end

    subgraph Application["5. Core Application & API Layer"]
        FastAPI[FastAPI Core Gateway]
        FastAPI --> Postgres
        FastAPI --> RedisCache
    end

    subgraph UserInterface["6. Investigation Frontend"]
        Investigator[Fraud Analyst / Investigator] -->|HTTPS / WSS| WebUI[React 18 + TypeScript Dashboard]
        WebUI -->|API Requests| FastAPI
        WebUI -->|WebSocket Realtime Alerts| FastAPI
        WebUI --> Cytoscape[Interactive Money Flow Graph]
    end
```

---

## 3. Subsystem Breakdown

### 3.1. Ingestion & Event Pipeline
- **FastAPI Endpoints**: Validates payload schemas using Pydantic V2 for zero-overhead validation.
- **Asynchronous Decoupling**: Ingestion endpoints acknowledge receipt immediately (`202 Accepted`) and enqueue raw transaction payloads into Redis.
- **Idempotency**: Requests carry idempotency keys (`idempotency_key` or unique payment reference) to eliminate duplicate transaction processing.

### 3.2. Hybrid Fraud Detection Engine
FraudLens combines two complementary evaluation methodologies:
1. **Deterministic Rule Engine**:
   - Fast, explainable boolean filters (e.g., velocity checks, rapid geographic displacement / impossible travel, high-amount thresholds, sanctioned merchant MCCs).
   - Rules are version-controlled in the database and dynamic without requiring server restarts.
2. **Machine Learning Model Inference**:
   - Tabular risk scoring models (e.g., XGBoost, LightGBM, Isolation Forest) generating risk percentiles (`0.00` to `1.00`).
   - Feature store inputs: account age, 24h rolling velocity, standard deviation from historical baseline spend, device risk factor.
3. **Alert Aggregator**:
   - Consolidates rule violations and ML scores into structured **Fraud Alerts** prioritized by severity (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).

### 3.3. Entity Graph Intelligence
- **Graph Model in Relational DB**: Stores graph vertices (Customers, Accounts, Cards, Devices, IP Addresses) and directed edges (`TransactionGraphEdge`).
- **Network Discovery**: Allows investigators to perform $N$-hop path traversals (e.g., finding intermediary accounts bridging two flagged actors).
- **Visualization**: Serves nodes and edges to the React frontend utilizing Cytoscape.js or Force Graph layouts.

### 3.4. Case Management & Workflow
- **Lifecycle States**: `NEW` $\rightarrow$ `ASSIGNED` $\rightarrow$ `UNDER_INVESTIGATION` $\rightarrow$ `PENDING_REVIEW` $\rightarrow$ `RESOLVED_CONFIRMED_FRAUD` / `RESOLVED_FALSE_POSITIVE` $\rightarrow$ `CLOSED`.
- **Evidence Management**: Linking relevant transactions, documents, analyst notes, and IP/device fingerprints to a single investigation docket.
- **Reporting**: Automated compilation of findings for compliance filings (FinCEN SAR / FIU compliant schemas).

### 3.5. Security, RBAC & Immutable Auditing
- **Authentication**: JWT access tokens with short TTLs and rotating refresh tokens stored in secure `HttpOnly` cookies.
- **Authorization (RBAC)**:
  - `ADMIN`: User administration, rule authoring, system configuration.
  - `SENIOR_INVESTIGATOR`: Full access, case disposition approval, export rights.
  - `ANALYST`: Alert triage, evidence attachment, case notes drafting.
  - `AUDITOR`: Read-only access to cases, reports, and system audit logs.
- **Audit Logging**: Every sensitive read, export, state transition, or disposition triggers an automatic write to `audit_logs` storing user ID, action, resource, timestamp, and previous/updated state JSON diff.

---

## 4. Technology Stack Justification

| Layer | Chosen Technology | Rationale |
|---|---|---|
| **Primary Database** | **PostgreSQL 16** | ACID compliance for financial records, rich JSONB support for dynamic transaction metadata, strong indexing options (B-Tree, GIN, BRIN), and standard SQL for team familiarity. |
| **Backend Framework** | **Python 3.11+ / FastAPI** | High performance async capabilities, native Pydantic schema validation, clean modular design, and direct compatibility with Python data science / ML ecosystem. |
| **Async Task Queue** | **Celery + Redis** | Industry-standard async pipeline for rule evaluation, batch ingestion, ML scoring, and periodic aggregation jobs. |
| **Frontend Framework** | **React 18 + TypeScript + Vite** | Predictable state management, strong type safety, component ecosystem, and high performance for data-dense tables and canvas graph rendering. |
| **Graph Visualization** | **Cytoscape.js / Canvas** | Client-side graph exploration of transactions and account relationships with clustering and layout algorithms. |
| **Containerization** | **Docker & Docker Compose** | Reproducible environments across local development and production orchestration. |

---

## 5. End-to-End Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor BankSystem as Core Banking / Payment Source
    participant API as FastAPI Ingestion
    participant Queue as Redis Queue
    participant Worker as Celery Worker
    participant DB as PostgreSQL
    actor Analyst as Fraud Analyst
    participant UI as React Frontend

    BankSystem->>API: POST /api/v1/transactions
    API->>API: Validate Pydantic Schema & Token
    API->>Queue: Push transaction_created event
    API-->>BankSystem: 202 Accepted (Transaction UUID)

    Queue->>Worker: Consume transaction event
    Worker->>DB: Insert Transaction & Graph Edges
    Worker->>Worker: Evaluate Rules & Run ML Model
    alt Suspected Fraud Detected (Score > Threshold or Rule Match)
        Worker->>DB: Insert FraudAlert (status='NEW')
        Worker->>UI: Broadcast Alert via WebSocket
        UI-->>Analyst: Real-time Alert Notification
    end

    Analyst->>UI: View Alert & Create/Attach to Case
    UI->>API: POST /api/v1/cases {alert_id, ...}
    API->>DB: Insert Case & Link Evidence
    API->>DB: Log Action to audit_logs
    API-->>UI: Case Created Dossier
```
