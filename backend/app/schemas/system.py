from typing import Dict, Any, List
from pydantic import BaseModel


class TableStat(BaseModel):
    table_name: str
    row_count: int


class SystemStatus(BaseModel):
    app_name: str
    version: str
    environment: str
    database_connected: bool
    database_dialect: str
    db_latency_ms: float
    table_counts: Dict[str, int]
