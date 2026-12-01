import uuid
import logging
from decimal import Decimal
from datetime import datetime, timezone
from typing import List, Optional, Tuple, Dict, Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.transaction import Transaction
from app.models.customer import Account, Device, Merchant
from app.models.rule import FraudAlert
from app.models.enums import TransactionStatus, RuleSeverity
from app.repositories.transaction_repo import tx_repo
from app.repositories.customer_repo import account_repo, device_repo, merchant_repo
from app.repositories.rule_repo import alert_repo
from app.schemas.transaction import TransactionCreate
from app.services.rule_engine import rule_engine

logger = logging.getLogger(__name__)


def calculate_aggregate_risk(
    rule_alerts: List[FraudAlert], ml_anomaly_score: float
) -> Tuple[float, str]:
    """
    Combines rule-based detection signals and ML Isolation Forest anomaly scores
    using a documented, configurable risk aggregation strategy:

    Aggregate Risk Score = max(Rule Max Risk Score, ML Anomaly Score)

    Risk Level Categorization:
    - CRITICAL: Aggregate Score >= 0.85 OR any CRITICAL rule matched
    - HIGH:     Aggregate Score >= 0.70 OR any HIGH rule matched
    - MEDIUM:   Aggregate Score >= 0.45 OR any MEDIUM rule matched
    - LOW:      Aggregate Score < 0.45 and no severe rule matched

    Safety Principle:
    Neither high anomaly scores nor critical rules automatically label transactions
    as confirmed fraud. High-risk transactions are flagged or blocked for triage;
    confirmed fraud is strictly an investigator disposition on a case dossier.
    """
    rule_max_score = 0.0
    has_critical_rule = False
    has_high_rule = False
    has_medium_rule = False

    for alert in rule_alerts:
        score = float(alert.risk_score) if alert.risk_score is not None else 0.0
        if score > rule_max_score:
            rule_max_score = score
        if alert.severity == RuleSeverity.CRITICAL:
            has_critical_rule = True
        elif alert.severity == RuleSeverity.HIGH:
            has_high_rule = True
        elif alert.severity == RuleSeverity.MEDIUM:
            has_medium_rule = True

    # Aggregate score is the upper bound of deterministic rule risk and ML anomaly score
    aggregate_score = max(rule_max_score, ml_anomaly_score)

    if aggregate_score >= 0.85 or has_critical_rule:
        risk_level = "CRITICAL"
    elif aggregate_score >= 0.70 or has_high_rule:
        risk_level = "HIGH"
    elif aggregate_score >= 0.45 or has_medium_rule:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    return round(aggregate_score, 4), risk_level


def ingest_transaction(
    db: Session, payload: TransactionCreate
) -> Tuple[Transaction, List[FraudAlert], Optional[Dict[str, Any]], float, str]:
    """
    Ingests a financial transaction with full lifecycle verification:
    1. Idempotency validation via external_tx_id.
    2. Entity validation (source account, destination account, beneficiary merchant, device).
    3. Ledger entry creation with transactional safety and rollback guard.
    4. Materialization of financial network graph edges.
    5. Real-time deterministic SQL fraud rule evaluation.
    6. Machine Learning Anomaly Detection (Isolation Forest) with graceful degradation.
    7. Documented risk aggregation strategy combining rule and ML signals.
    8. Alert generation and deduplication.
    """
    # 1. Idempotency check
    existing = tx_repo.get_by_external_id(db, payload.external_tx_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Transaction with external_tx_id '{payload.external_tx_id}' already exists",
        )

    # 2. Validate source account if provided
    source_acc: Optional[Account] = None
    if payload.source_account_id:
        source_acc = account_repo.get_by_id(db, str(payload.source_account_id))
        if not source_acc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Source account '{payload.source_account_id}' not found",
            )

    # Validate destination account if provided
    dest_acc: Optional[Account] = None
    if payload.destination_account_id:
        dest_acc = account_repo.get_by_id(db, str(payload.destination_account_id))
        if not dest_acc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Destination account '{payload.destination_account_id}' not found",
            )

    # Validate merchant if provided
    merchant: Optional[Merchant] = None
    if payload.merchant_id:
        merchant = merchant_repo.get_by_id(db, str(payload.merchant_id))
        if not merchant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Merchant '{payload.merchant_id}' not found",
            )

    # Validate device if provided
    device: Optional[Device] = None
    if payload.device_id:
        device = device_repo.get_by_id(db, str(payload.device_id))
        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Device '{payload.device_id}' not found",
            )

    try:
        # 3. Create transaction record
        tx_timestamp = payload.tx_timestamp or datetime.now(timezone.utc)
        tx = Transaction(
            id=uuid.uuid4(),
            external_tx_id=payload.external_tx_id,
            source_account_id=payload.source_account_id,
            destination_account_id=payload.destination_account_id,
            merchant_id=payload.merchant_id,
            device_id=payload.device_id,
            amount=payload.amount,
            currency=payload.currency,
            tx_type=payload.tx_type,
            channel=payload.channel,
            status=TransactionStatus.COMPLETED,
            ml_risk_score=payload.ml_risk_score or Decimal("0.0000"),
            latitude=payload.latitude,
            longitude=payload.longitude,
            raw_payload=payload.raw_payload or {},
            tx_timestamp=tx_timestamp,
        )
        db.add(tx)
        db.flush()

        # 4. Materialize Network Graph Edges
        # Edge A: Account to Account (Money Transfer)
        if source_acc and dest_acc:
            tx_repo.create_graph_edge(
                db=db,
                source_type="ACCOUNT",
                source_id=source_acc.id,
                target_type="ACCOUNT",
                target_id=dest_acc.id,
                edge_type="TRANSFERRED_TO",
                weight=payload.amount,
                transaction_id=tx.id,
            )

        # Edge B: Account to Merchant (Purchase Payment)
        if source_acc and merchant:
            tx_repo.create_graph_edge(
                db=db,
                source_type="ACCOUNT",
                source_id=source_acc.id,
                target_type="MERCHANT",
                target_id=merchant.id,
                edge_type="PAID_TO",
                weight=payload.amount,
                transaction_id=tx.id,
            )

        # Edge C: Device to Account (Origination Link)
        if device and source_acc:
            tx_repo.create_graph_edge(
                db=db,
                source_type="DEVICE",
                source_id=device.id,
                target_type="ACCOUNT",
                target_id=source_acc.id,
                edge_type="USED_BY_ACCOUNT",
                weight=Decimal("1.00"),
                transaction_id=tx.id,
            )

        # 5. Run Deterministic SQL Fraud Rules Engine
        alerts = rule_engine.evaluate_transaction(db, tx)

        # 6. Run Machine Learning Anomaly Detection (Isolation Forest)
        ml_prediction: Optional[Dict[str, Any]] = None
        ml_anomaly_score = 0.0
        try:
            from ml.service import ml_service
            ml_prediction = ml_service.predict_transaction(db, tx.id, persist=True)
            ml_anomaly_score = float(ml_prediction.get("anomaly_score", 0.0))
            tx.ml_risk_score = Decimal(str(ml_anomaly_score))
        except Exception as ml_err:
            logger.warning(
                "ML anomaly scoring encountered an exception; falling back to rule baseline: %s",
                ml_err,
            )
            ml_anomaly_score = float(tx.ml_risk_score or Decimal("0.0000"))

        # 7. Documented Risk Aggregation Strategy
        aggregate_score, risk_level = calculate_aggregate_risk(alerts, ml_anomaly_score)

        # 8. High ML Anomaly Alert Generation (with deduplication)
        # If ML score indicates high or critical anomaly (>= 0.70) and no matching alert exists:
        if ml_anomaly_score >= 0.70:
            ml_severity = RuleSeverity.CRITICAL if ml_anomaly_score >= 0.85 else RuleSeverity.HIGH
            ml_alert = alert_repo.create_alert(
                db=db,
                transaction_id=tx.id,
                alert_title=f"ML-ANOMALY: Isolation Forest Anomaly ({ml_prediction.get('risk_category', risk_level) if ml_prediction else risk_level})",
                severity=ml_severity,
                risk_score=ml_anomaly_score,
                context_data={
                    "type": "ml_isolation_forest",
                    "anomaly_score": ml_anomaly_score,
                    "is_anomaly": ml_prediction.get("is_anomaly", True) if ml_prediction else True,
                    "risk_category": ml_prediction.get("risk_category", risk_level) if ml_prediction else risk_level,
                    "feature_snapshot": ml_prediction.get("feature_snapshot", {}) if ml_prediction else {},
                },
                rule_id=None,
            )
            # Add to alerts list if newly created
            if not any(a.id == ml_alert.id for a in alerts):
                alerts.append(ml_alert)

        # If critical severity or critical rule matched, mark transaction as FLAGGED_BLOCKED
        if risk_level == "CRITICAL" and (alerts and any(a.severity == RuleSeverity.CRITICAL for a in alerts)):
            tx.status = TransactionStatus.FLAGGED_BLOCKED

        db.commit()
        db.refresh(tx)
        return tx, alerts, ml_prediction, aggregate_score, risk_level

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError as ie:
        db.rollback()
        err_msg = str(ie).lower()
        if "external_tx_id" in err_msg or "unique" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Transaction with external_tx_id '{payload.external_tx_id}' already exists",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Integrity constraint violation: {str(ie)}",
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transaction processing failed: {str(exc)}",
        )


def get_transaction_or_404(db: Session, tx_id: uuid.UUID) -> Transaction:
    tx = tx_repo.get_by_id(db, str(tx_id))
    if not tx:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found"
        )
    return tx


def list_transactions(
    db: Session,
    account_id: Optional[str] = None,
    status: Optional[str] = None,
    min_risk_score: Optional[float] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[Transaction]:
    return tx_repo.list_filtered(
        db,
        account_id=account_id,
        status=status,
        min_risk_score=min_risk_score,
        skip=skip,
        limit=limit,
    )
