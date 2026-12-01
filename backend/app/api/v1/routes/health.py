from datetime import datetime, timezone
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import check_db_connection, get_db
from app.schemas.common import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Platform Health & Database Probe",
    description="Executes a live probe against the PostgreSQL database to measure latency and verify operational status.",
)
def get_health(db: Session = Depends(get_db)) -> HealthResponse:
    db_status = check_db_connection(target_bind=db)
    overall_status = "healthy" if db_status.get("connected") else "degraded"
    
    return HealthResponse(
        status=overall_status,
        version=settings.VERSION,
        environment=settings.APP_ENV,
        database=db_status,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
