from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db, check_db_connection
from app.schemas.system import SystemStatus
from app.repositories.system_repo import system_repo

router = APIRouter()


@router.get(
    "/system/status",
    response_model=SystemStatus,
    status_code=status.HTTP_200_OK,
    summary="System Diagnostic & Table Row Statistics",
    description="Queries the database for live row counts across all FraudLens domain tables and returns engine diagnostics.",
)
def get_system_status(db: Session = Depends(get_db)) -> SystemStatus:
    db_status = check_db_connection(target_bind=db)
    table_counts = system_repo.get_table_counts(db)

    return SystemStatus(
        app_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.APP_ENV,
        database_connected=db_status.get("connected", False),
        database_dialect=db_status.get("dialect", "unknown"),
        db_latency_ms=db_status.get("latency_ms", 0.0),
        table_counts=table_counts,
    )
