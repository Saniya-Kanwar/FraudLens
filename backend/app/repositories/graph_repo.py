import uuid
from decimal import Decimal
from typing import List, Dict, Set, Tuple, Optional, Any
from sqlalchemy import select, or_, and_, func
from sqlalchemy.orm import Session

from app.models.transaction import TransactionGraphEdge
from app.repositories.base import BaseRepository


class GraphRepository(BaseRepository[TransactionGraphEdge]):
    def __init__(self):
        super().__init__(TransactionGraphEdge)

    def get_edges_for_entity(
        self, db: Session, entity_type: str, entity_id: uuid.UUID
    ) -> List[TransactionGraphEdge]:
        stmt = select(TransactionGraphEdge).where(
            or_(
                and_(
                    TransactionGraphEdge.source_entity_type == entity_type,
                    TransactionGraphEdge.source_entity_id == entity_id,
                ),
                and_(
                    TransactionGraphEdge.target_entity_type == entity_type,
                    TransactionGraphEdge.target_entity_id == entity_id,
                ),
            )
        )
        return list(db.scalars(stmt).all())

    def get_subgraph(
        self,
        db: Session,
        root_type: str,
        root_id: uuid.UUID,
        max_hops: int = 2,
        limit_edges: int = 200,
    ) -> Tuple[Set[Tuple[str, str]], List[TransactionGraphEdge]]:
        """
        Breadth-First Search (BFS) over transaction_graph_edges to discover
        an N-hop connected subnetwork around a target entity.
        Returns:
            nodes: Set of (entity_type, entity_id_str)
            edges: List of TransactionGraphEdge instances
        """
        visited_nodes: Set[Tuple[str, str]] = {(root_type, str(root_id))}
        current_frontier: Set[Tuple[str, str]] = {(root_type, str(root_id))}
        collected_edges: Dict[str, TransactionGraphEdge] = {}

        for _ in range(max_hops):
            if not current_frontier or len(collected_edges) >= limit_edges:
                break

            next_frontier: Set[Tuple[str, str]] = set()

            for ent_type, ent_id_str in current_frontier:
                try:
                    eid = uuid.UUID(ent_id_str)
                except ValueError:
                    continue

                edges = self.get_edges_for_entity(db, ent_type, eid)
                for edge in edges:
                    collected_edges[str(edge.id)] = edge

                    src_tuple = (edge.source_entity_type, str(edge.source_entity_id))
                    tgt_tuple = (edge.target_entity_type, str(edge.target_entity_id))

                    if src_tuple not in visited_nodes:
                        next_frontier.add(src_tuple)
                        visited_nodes.add(src_tuple)

                    if tgt_tuple not in visited_nodes:
                        next_frontier.add(tgt_tuple)
                        visited_nodes.add(tgt_tuple)

            current_frontier = next_frontier

        return visited_nodes, list(collected_edges.values())

    def find_paths_between(
        self,
        db: Session,
        source_type: str,
        source_id: uuid.UUID,
        target_type: str,
        target_id: uuid.UUID,
        max_depth: int = 4,
    ) -> List[List[Dict[str, Any]]]:
        """
        Finds directed paths (money flow routes) between source and target entities
        using BFS traversal up to max_depth.
        """
        target_node = (target_type, str(target_id))
        start_node = (source_type, str(source_id))

        if start_node == target_node:
            return []

        # Queue contains paths of edges: [[edge1, edge2], ...]
        queue: List[Tuple[Tuple[str, str], List[Dict[str, Any]]]] = [
            (start_node, [])
        ]
        found_paths: List[List[Dict[str, Any]]] = []

        while queue:
            current_node, current_path = queue.pop(0)

            if len(current_path) >= max_depth:
                continue

            try:
                curr_id = uuid.UUID(current_node[1])
            except ValueError:
                continue

            # Query outgoing edges from current_node
            stmt = select(TransactionGraphEdge).where(
                TransactionGraphEdge.source_entity_type == current_node[0],
                TransactionGraphEdge.source_entity_id == curr_id,
            )
            outgoing = list(db.scalars(stmt).all())

            for edge in outgoing:
                next_node = (edge.target_entity_type, str(edge.target_entity_id))

                edge_info = {
                    "edge_id": str(edge.id),
                    "source": {"type": edge.source_entity_type, "id": str(edge.source_entity_id)},
                    "target": {"type": edge.target_entity_type, "id": str(edge.target_entity_id)},
                    "edge_type": edge.edge_type,
                    "weight": float(edge.weight),
                    "transaction_id": str(edge.transaction_id) if edge.transaction_id else None,
                }
                new_path = current_path + [edge_info]

                if next_node == target_node:
                    found_paths.append(new_path)
                    if len(found_paths) >= 10:  # Cap at top 10 paths
                        return found_paths
                else:
                    # Avoid circular loops in the path
                    path_nodes = [p["source"] for p in new_path]
                    if {"type": next_node[0], "id": next_node[1]} not in path_nodes:
                        queue.append((next_node, new_path))

        return found_paths

    def get_entity_metrics(
        self, db: Session, entity_type: str, entity_id: uuid.UUID
    ) -> Dict[str, Any]:
        """
        Calculates network metrics for an entity:
        in-degree, out-degree, total in-flow amount, total out-flow amount, distinct partners.
        """
        # Outgoing edges
        stmt_out = select(
            func.count(TransactionGraphEdge.id),
            func.coalesce(func.sum(TransactionGraphEdge.weight), Decimal("0.00")),
        ).where(
            TransactionGraphEdge.source_entity_type == entity_type,
            TransactionGraphEdge.source_entity_id == entity_id,
        )
        out_count, out_volume = db.execute(stmt_out).first() or (0, Decimal("0.00"))

        # Incoming edges
        stmt_in = select(
            func.count(TransactionGraphEdge.id),
            func.coalesce(func.sum(TransactionGraphEdge.weight), Decimal("0.00")),
        ).where(
            TransactionGraphEdge.target_entity_type == entity_type,
            TransactionGraphEdge.target_entity_id == entity_id,
        )
        in_count, in_volume = db.execute(stmt_in).first() or (0, Decimal("0.00"))

        return {
            "entity_type": entity_type,
            "entity_id": str(entity_id),
            "in_degree": in_count,
            "out_degree": out_count,
            "total_degree": in_count + out_count,
            "in_volume": float(in_volume),
            "out_volume": float(out_volume),
            "total_volume": float(out_volume + in_volume),
        }


graph_repo = GraphRepository()
