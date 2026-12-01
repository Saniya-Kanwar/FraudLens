import uuid
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.repositories.graph_repo import graph_repo
from app.repositories.customer_repo import (
    account_repo,
    customer_repo,
    merchant_repo,
    device_repo,
)
from app.schemas.graph import (
    GraphNode,
    GraphEdge,
    GraphDataResponse,
    MoneyFlowPathResponse,
    EntityRiskMetrics,
)


def _resolve_node_info(db: Session, entity_type: str, entity_id_str: str) -> GraphNode:
    """
    Looks up entity details from database to construct decorated graph node.
    """
    label = f"{entity_type} {entity_id_str[:8]}"
    risk_level = "LOW"
    metadata: Dict[str, Any] = {}

    try:
        eid = uuid.UUID(entity_id_str)
    except ValueError:
        return GraphNode(
            id=entity_id_str, type=entity_type, label=label, risk_level=risk_level
        )

    if entity_type == "ACCOUNT":
        acc = account_repo.get_by_id(db, str(eid))
        if acc:
            label = f"Acc: {acc.account_number}"
            metadata = {
                "account_number": acc.account_number,
                "type": acc.account_type.value,
                "balance": float(acc.balance),
                "status": acc.status.value,
            }
            if acc.status.value in ("FROZEN", "SUSPENDED"):
                risk_level = "CRITICAL"
            elif acc.status.value in ("DORMANT", "CLOSED"):
                risk_level = "MEDIUM"
            elif acc.customer:
                c_score = float(acc.customer.baseline_risk_score or 0.0)
                if c_score >= 0.85:
                    risk_level = "CRITICAL"
                elif c_score >= 0.70:
                    risk_level = "HIGH"
                elif c_score >= 0.45:
                    risk_level = "MEDIUM"
                else:
                    risk_level = "LOW"
            else:
                risk_level = "LOW"

    elif entity_type == "CUSTOMER":
        cust = customer_repo.get_by_id(db, str(eid))
        if cust:
            label = f"{cust.first_name} {cust.last_name}"
            metadata = {
                "external_id": cust.external_customer_id,
                "kyc_status": cust.kyc_status.value,
                "risk_score": float(cust.baseline_risk_score),
            }
            c_score = float(cust.baseline_risk_score or 0.0)
            if getattr(cust.kyc_status, "value", str(cust.kyc_status)) in ("REJECTED", "FAILED") or c_score >= 0.85:
                risk_level = "CRITICAL"
            elif c_score >= 0.70:
                risk_level = "HIGH"
            elif c_score >= 0.45 or getattr(cust.kyc_status, "value", str(cust.kyc_status)) == "PENDING":
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"

    elif entity_type == "MERCHANT":
        merch = merchant_repo.get_by_id(db, str(eid))
        if merch:
            label = f"Store: {merch.merchant_name}"
            risk_level = getattr(merch.risk_level, "value", str(merch.risk_level))
            metadata = {
                "name": merch.merchant_name,
                "mcc": merch.merchant_category_code,
                "country": merch.country_code,
            }

    elif entity_type == "DEVICE":
        dev = device_repo.get_by_id(db, str(eid))
        if dev:
            label = f"Device: {dev.device_fingerprint[:12]}..."
            metadata = {
                "is_trusted": dev.is_trusted,
                "ip": dev.ip_address,
                "os": dev.os,
                "browser": dev.browser,
            }
            if dev.is_trusted:
                risk_level = "LOW"
            else:
                dev_cust_score = float(dev.customer.baseline_risk_score or 0.0) if dev.customer else 0.50
                if dev_cust_score >= 0.85:
                    risk_level = "CRITICAL"
                elif dev_cust_score >= 0.70:
                    risk_level = "HIGH"
                else:
                    risk_level = "MEDIUM"

    return GraphNode(
        id=entity_id_str,
        type=entity_type,
        label=label,
        risk_level=risk_level,
        metadata=metadata,
    )


def get_entity_subgraph(
    db: Session,
    entity_type: str,
    entity_id: uuid.UUID,
    max_hops: int = 2,
) -> GraphDataResponse:
    entity_type_norm = entity_type.upper().strip()
    visited_nodes, edges = graph_repo.get_subgraph(
        db, entity_type_norm, entity_id, max_hops=max_hops
    )

    nodes: List[GraphNode] = []
    for ent_type, ent_id_str in visited_nodes:
        node = _resolve_node_info(db, ent_type, ent_id_str)
        nodes.append(node)

    graph_edges: List[GraphEdge] = []
    for edge in edges:
        graph_edges.append(
            GraphEdge(
                id=str(edge.id),
                source=str(edge.source_entity_id),
                target=str(edge.target_entity_id),
                type=edge.edge_type,
                weight=float(edge.weight),
                transaction_id=str(edge.transaction_id) if edge.transaction_id else None,
                created_at=edge.created_at,
            )
        )

    return GraphDataResponse(
        root_node_id=str(entity_id),
        nodes=nodes,
        edges=graph_edges,
    )


def trace_money_flow(
    db: Session,
    source_type: str,
    source_id: uuid.UUID,
    target_type: str,
    target_id: uuid.UUID,
    max_depth: int = 4,
) -> MoneyFlowPathResponse:
    src_type = source_type.upper().strip()
    tgt_type = target_type.upper().strip()

    paths = graph_repo.find_paths_between(
        db, src_type, source_id, tgt_type, target_id, max_depth=max_depth
    )

    return MoneyFlowPathResponse(
        source={"type": src_type, "id": str(source_id)},
        target={"type": tgt_type, "id": str(target_id)},
        paths_count=len(paths),
        paths=paths,
    )


def get_entity_metrics(
    db: Session, entity_type: str, entity_id: uuid.UUID
) -> EntityRiskMetrics:
    metrics = graph_repo.get_entity_metrics(db, entity_type.upper().strip(), entity_id)
    return EntityRiskMetrics(**metrics)
