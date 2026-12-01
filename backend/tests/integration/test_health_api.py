from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models.user import User
from app.core.security import get_password_hash


def test_root_endpoint(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "FraudLens"
    assert data["version"] == "1.0.0"
    assert data["status"] == "operational"
    assert "health_url" in data


def test_health_probe_live_db(client: TestClient):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded")
    assert "database" in data
    assert data["database"]["connected"] is True
    assert "latency_ms" in data["database"]
    assert "timestamp" in data


def test_system_status_live_table_counts(client: TestClient, db: Session):
    # Insert a user to make sure row counting works on real tables
    user = User(
        email="test_metrics@fraudlens.internal",
        password_hash=get_password_hash("TestMetric123!"),
        full_name="Metric Verifier",
    )
    db.add(user)
    db.commit()

    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    data = response.json()
    assert data["app_name"] == "FraudLens"
    assert data["database_connected"] is True
    assert "table_counts" in data
    assert "users" in data["table_counts"]
    assert data["table_counts"]["users"] >= 1
    assert "transactions" in data["table_counts"]
    assert "cases" in data["table_counts"]
