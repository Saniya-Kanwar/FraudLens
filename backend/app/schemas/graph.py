import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class GraphNode(BaseModel):
    id: str
    type: str  # ACCOUNT, CUSTOMER, MERCHANT, DEVICE
    label: str
    risk_level: Optional[str] = None
    metadata: Dict[str, Any] = {}


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: str  # TRANSFERRED_TO, PAID_TO, USED_BY_ACCOUNT
    weight: float
    transaction_id: Optional[str] = None
    created_at: datetime


class GraphDataResponse(BaseModel):
    root_node_id: Optional[str] = None
    nodes: List[GraphNode]
    edges: List[GraphEdge]


class MoneyFlowPathResponse(BaseModel):
    source: Dict[str, str]
    target: Dict[str, str]
    paths_count: int
    paths: List[List[Dict[str, Any]]]


class EntityRiskMetrics(BaseModel):
    entity_type: str
    entity_id: str
    in_degree: int
    out_degree: int
    total_degree: int
    in_volume: float
    out_volume: float
    total_volume: float
