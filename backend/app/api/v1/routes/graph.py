import uuid
from typing import Optional
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_analyst_or_above
from app.models.user import User
from app.schemas.graph import (
    GraphDataResponse,
    MoneyFlowPathResponse,
    EntityRiskMetrics,
)
from app.services import graph_service

router = APIRouter(prefix="/graph", tags=["Network Graph Intelligence"])


@router.get(
    "/entity/{entity_type}/{entity_id}",
    response_model=GraphDataResponse,
    summary="Get multi-hop network subgraph centered around a target entity",
    description="Traverses transaction graph edges to construct an N-hop visual subgraph for Cytoscape.js or Force Graph.",
)
def get_entity_subgraph(
    entity_type: str,
    entity_id: uuid.UUID,
    max_hops: int = Query(2, ge=1, le=4, description="Depth of network traversal"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> GraphDataResponse:
    return graph_service.get_entity_subgraph(
        db, entity_type=entity_type, entity_id=entity_id, max_hops=max_hops
    )


@router.get(
    "/trace",
    response_model=MoneyFlowPathResponse,
    summary="Trace money flow paths between two entities",
    description="Finds directed payment/transfer routes bridging two entities up to N hops to detect mule accounts.",
)
def trace_money_flow(
    source_type: str = Query(..., description="Source entity type (e.g., ACCOUNT)"),
    source_id: uuid.UUID = Query(..., description="Source entity UUID"),
    target_type: str = Query(..., description="Target entity type (e.g., ACCOUNT, MERCHANT)"),
    target_id: uuid.UUID = Query(..., description="Target entity UUID"),
    max_depth: int = Query(4, ge=1, le=6, description="Maximum path search depth"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> MoneyFlowPathResponse:
    return graph_service.trace_money_flow(
        db,
        source_type=source_type,
        source_id=source_id,
        target_type=target_type,
        target_id=target_id,
        max_depth=max_depth,
    )


@router.get(
    "/metrics/{entity_type}/{entity_id}",
    response_model=EntityRiskMetrics,
    summary="Get network degree centrality and volume metrics for an entity",
)
def get_entity_metrics(
    entity_type: str,
    entity_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> EntityRiskMetrics:
    return graph_service.get_entity_metrics(
        db, entity_type=entity_type, entity_id=entity_id
    )
