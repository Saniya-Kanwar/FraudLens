# FraudLens — Financial Fraud Investigation Platform

FraudLens is an enterprise financial fraud detection and investigation platform designed for risk teams, compliance analysts, and investigators. It combines deterministic rule engines, machine learning anomaly scoring, entity graph analytics, and end-to-end case management.

---

## 📁 Project Directory Structure

```text
FraudLens/
├── .env.example               # Template for environment configuration
├── .gitignore                 # Ignore patterns for Python, Node, ML artifacts
├── docker-compose.yml         # Container orchestration (Postgres, Redis, API, UI)
├── README.md                  # Project root documentation
│
├── backend/                   # FastAPI Backend Application
│   ├── app/
│   │   ├── api/v1/routes/     # REST API route handlers
│   │   ├── core/              # Config, security, database session setup
│   │   ├── models/            # SQLAlchemy / SQLModel ORM models
│   │   ├── schemas/           # Pydantic request/response validation schemas
│   │   ├── services/          # Business logic (case triage, rules evaluation)
│   │   ├── repositories/      # Database data-access layer
│   │   ├── ml/                # Model inference wrappers & scoring pipelines
│   │   ├── workers/           # Celery asynchronous worker tasks
│   │   └── utils/             # Helper utilities & common functions
│   ├── tests/
│   │   ├── unit/              # Isolated unit test suites
│   │   └── integration/       # API and database integration tests
│   └── migrations/            # Alembic database migration scripts
│
├── frontend/                  # React + TypeScript Web Dashboard
│   ├── public/                # Static public assets
│   └── src/
│       ├── components/        # Reusable UI components
│       │   ├── shared/        # Modals, buttons, data tables, badges
│       │   ├── cases/         # Case management & dossier views
│       │   ├── transactions/  # Ledger tables, filtering, timeline view
│       │   ├── network/       # Cytoscape graph network visualization
│       │   └── alerts/        # Real-time alert feed & triage drawers
│       ├── pages/             # Route-level views & dashboards
│       ├── hooks/             # Custom React hooks (auth, websockets)
│       ├── store/             # Global state management
│       ├── services/api/      # Axios / Fetch client wrappers
│       ├── utils/             # Formatters, currency & date helpers
│       └── types/             # TypeScript data contracts & interfaces
│
├── ml/                        # Data Science & Machine Learning
│   ├── notebooks/             # Exploratory analysis & model prototyping
│   ├── models/                # Trained model binaries (XGBoost, LightGBM)
│   ├── pipelines/             # Feature engineering & training pipelines
│   └── features/              # Feature definition definitions & store
│
├── database/                  # Relational Database Assets
│   ├── migrations/            # PostgreSQL DDL migrations (001_initial_schema.sql)
│   ├── seeds/                 # Baseline seed datasets (rules, admin users)
│   └── scripts/               # DB backup, restore, and maintenance scripts
│
├── infra/                     # Infrastructure & Deployment
│   ├── docker/                # Dockerfiles for backend and frontend
│   ├── nginx/                 # Reverse proxy & SSL termination config
│   └── k8s/                   # Kubernetes deployment manifests
│
└── docs/                      # Architectural & Engineering Documentation
    ├── architecture/          # System design & component architecture specs
    ├── api/                   # API contract definitions & specs
    └── diagrams/              # ER diagrams and workflow sequence charts
```

---

## 🏛 System Architecture & Design

Comprehensive architecture documentation and diagrams are located in:
- [System Architecture Specification](file:///c:/Users/Saniya%20Kanwar/OneDrive/Desktop/FraudLens/docs/architecture/system-architecture.md)
- [Entity-Relationship (ER) Diagram & Data Dictionary](file:///c:/Users/Saniya%20Kanwar/OneDrive/Desktop/FraudLens/docs/diagrams/er-diagram.md)

### Key Architectural Layers
1. **Ingestion & Queuing**: Asynchronous ingestion of transactions via FastAPI enqueued into Redis streams.
2. **Hybrid Detection Engine**:
   - **Deterministic Rules**: Sub-millisecond rule evaluation (velocity, geo-displacement, blacklists).
   - **ML Scoring**: Predictive anomaly models calculating risk probability ($0.00$ to $1.00$).
3. **Graph Analysis**: Relational graph edge mapping linking Customers, Accounts, Devices, and Merchants for multi-hop money laundering discovery.
4. **Case Management**: Complete investigation workflow from alert triage to dossier export and regulatory compliance reporting (SAR/CTR).
5. **Auditing**: Append-only audit logging recording all analyst actions and PII access.

---

## 🗄 Database Schema

The production-grade PostgreSQL 16 schema is defined in:
- [001_initial_schema.sql](file:///c:/Users/Saniya%20Kanwar/OneDrive/Desktop/FraudLens/database/migrations/001_initial_schema.sql)
- Baseline Seed Data: [001_seed_data.sql](file:///c:/Users/Saniya%20Kanwar/OneDrive/Desktop/FraudLens/database/seeds/001_seed_data.sql)

### Core Relational Entities
- `users`: Operators, investigators, and administrators with Role-Based Access Control (RBAC).
- `customers` & `accounts`: Financial account owners and monetary instruments.
- `devices` & `merchants`: Digital footprint metadata and transaction counterparties.
- `transactions`: High-throughput financial ledger entries with risk scores.
- `fraud_rules` & `fraud_alerts`: Dynamic rule evaluation and alert triage engine.
- `cases`, `case_transactions`, `case_notes`, `case_evidence`: Collaborative investigation docket.
- `transaction_graph_edges`: Directional graph topology for money flow analysis.
- `audit_logs`: Immutable security tracking for compliance.

---

## 🚀 Getting Started (Initial Environment)

### 1. Copy Environment Variables
```bash
cp .env.example .env
```

### 2. Start PostgreSQL and Redis Containers
```bash
docker compose up -d postgres redis
```

The database container automatically applies the initial migration script in `database/migrations/` upon initialization.
