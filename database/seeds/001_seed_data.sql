-- ============================================================================
-- FraudLens Seed Data
-- Seed: 001_seed_data.sql
-- Description: Baseline administrator, default detection rules, and mock data.
-- ============================================================================

-- 1. Insert Default Administrator (Password: Admin@FraudLens2026! - hashed with bcrypt/argon2 placeholder)
INSERT INTO users (id, email, password_hash, full_name, role, is_active)
VALUES (
    'a0000000-0000-0000-0000-000000000001',
    'admin@fraudlens.internal',
    '$2b$12$e6/K8L3X/fQxWnZ6z0uOqe4OQ6n1q7sJ0nFwQO1oJ.6Z/K9xWb4qC',
    'System Administrator',
    'ADMIN',
    TRUE
) ON CONFLICT (email) DO NOTHING;

-- 2. Baseline Fraud Detection Rules
INSERT INTO fraud_rules (rule_code, name, description, severity, condition_logic, is_active, created_by)
VALUES 
(
    'RULE-VEL-001',
    'Rapid Transaction Velocity',
    'Triggers when more than 3 transactions occur from the same account within 60 seconds.',
    'HIGH',
    '{"type": "velocity", "window_seconds": 60, "max_count": 3, "field": "source_account_id"}'::jsonb,
    TRUE,
    'a0000000-0000-0000-0000-000000000001'
),
(
    'RULE-AMT-001',
    'High Value Transfer Threshold',
    'Triggers on single transaction amounts exceeding $10,000 requiring Currency Transaction Report (CTR) compliance review.',
    'MEDIUM',
    '{"type": "threshold", "field": "amount", "operator": ">=", "value": 10000.00}'::jsonb,
    TRUE,
    'a0000000-0000-0000-0000-000000000001'
),
(
    'RULE-GEO-001',
    'Impossible Travel Velocity',
    'Triggers when two consecutive transactions originate from locations further apart than physically possible given the time elapsed.',
    'CRITICAL',
    '{"type": "geo_velocity", "max_speed_kmh": 900}'::jsonb,
    TRUE,
    'a0000000-0000-0000-0000-000000000001'
),
(
    'RULE-DEV-001',
    'Unrecognized Untrusted Device with High Amount',
    'Triggers when an untrusted or new device performs a transaction over $2,500.',
    'HIGH',
    '{"type": "composite", "conditions": [{"field": "device.is_trusted", "operator": "==", "value": false}, {"field": "amount", "operator": ">", "value": 2500.00}]}'::jsonb,
    TRUE,
    'a0000000-0000-0000-0000-000000000001'
)
ON CONFLICT (rule_code) DO NOTHING;
