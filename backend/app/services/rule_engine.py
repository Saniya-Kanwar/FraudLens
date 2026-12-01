import math
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.models.rule import FraudRule, FraudAlert
from app.models.enums import RuleSeverity, AlertStatus, TransactionStatus
from app.repositories.rule_repo import rule_repo, alert_repo
from app.repositories.transaction_repo import tx_repo
from app.repositories.customer_repo import device_repo


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculates the great circle distance between two points in kilometers.
    """
    R = 6371.0  # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


class RuleEngine:
    """
    Deterministic SQL & in-memory rule evaluation engine.
    Evaluates active fraud rules against incoming transactions.
    """

    def evaluate_transaction(
        self, db: Session, transaction: Transaction
    ) -> List[FraudAlert]:
        active_rules = rule_repo.get_active_rules(db)
        alerts: List[FraudAlert] = []
        highest_severity_critical = False

        for rule in active_rules:
            matched, context_data = self._evaluate_rule(db, rule, transaction)
            if matched:
                risk_score = self._calculate_risk_score(rule.severity, context_data)
                alert = alert_repo.create_alert(
                    db=db,
                    transaction_id=transaction.id,
                    rule_id=rule.id,
                    alert_title=f"{rule.rule_code}: {rule.name}",
                    severity=rule.severity,
                    risk_score=risk_score,
                    context_data=context_data,
                )
                alerts.append(alert)
                if rule.severity == RuleSeverity.CRITICAL:
                    highest_severity_critical = True

        # If a CRITICAL rule matched, automatically mark transaction as FLAGGED_BLOCKED
        if highest_severity_critical:
            transaction.status = TransactionStatus.FLAGGED_BLOCKED
            db.flush()

        return alerts

    def _evaluate_rule(
        self, db: Session, rule: FraudRule, tx: Transaction
    ) -> Tuple[bool, Dict[str, Any]]:
        logic = rule.condition_logic or {}
        rule_type = logic.get("type")

        if rule_type == "threshold":
            return self._evaluate_threshold(logic, tx)
        elif rule_type == "velocity":
            return self._evaluate_velocity(db, logic, tx)
        elif rule_type == "geo_velocity":
            return self._evaluate_geo_velocity(db, logic, tx)
        elif rule_type == "composite":
            return self._evaluate_composite(db, logic, tx)
        elif rule_type == "device_trust":
            return self._evaluate_device_trust(db, logic, tx)

        return False, {}

    def _evaluate_threshold(
        self, logic: dict, tx: Transaction
    ) -> Tuple[bool, Dict[str, Any]]:
        operator = logic.get("operator", ">=")
        value = Decimal(str(logic.get("value", "10000.00")))
        tx_amount = Decimal(str(tx.amount))

        matched = False
        if operator == ">=" and tx_amount >= value:
            matched = True
        elif operator == ">" and tx_amount > value:
            matched = True
        elif operator == "<=" and tx_amount <= value:
            matched = True
        elif operator == "==" and tx_amount == value:
            matched = True

        if matched:
            return True, {
                "rule_type": "threshold",
                "transaction_amount": float(tx_amount),
                "threshold": float(value),
                "currency": tx.currency,
            }
        return False, {}

    def _evaluate_velocity(
        self, db: Session, logic: dict, tx: Transaction
    ) -> Tuple[bool, Dict[str, Any]]:
        if not tx.source_account_id:
            return False, {}

        window_seconds = logic.get("window_seconds", 60)
        max_count = logic.get("max_count", 3)

        count = tx_repo.count_by_account_in_window(
            db, str(tx.source_account_id), window_seconds
        )

        if count > max_count:
            return True, {
                "rule_type": "velocity",
                "window_seconds": window_seconds,
                "max_count": max_count,
                "observed_count": count,
                "account_id": str(tx.source_account_id),
            }
        return False, {}

    def _evaluate_geo_velocity(
        self, db: Session, logic: dict, tx: Transaction
    ) -> Tuple[bool, Dict[str, Any]]:
        if not tx.source_account_id or tx.latitude is None or tx.longitude is None:
            return False, {}

        max_speed_kmh = float(logic.get("max_speed_kmh", 900.0))
        prev_tx = tx_repo.get_last_by_account(
            db, str(tx.source_account_id), exclude_tx_id=str(tx.id)
        )

        if not prev_tx or prev_tx.latitude is None or prev_tx.longitude is None:
            return False, {}

        # Calculate time delta in hours
        t1 = prev_tx.tx_timestamp
        t2 = tx.tx_timestamp
        if t1.tzinfo is None:
            t1 = t1.replace(tzinfo=timezone.utc)
        if t2.tzinfo is None:
            t2 = t2.replace(tzinfo=timezone.utc)

        time_diff_hours = abs((t2 - t1).total_seconds()) / 3600.0
        if time_diff_hours <= 0.0001:  # Virtually simultaneous
            time_diff_hours = 0.0001

        dist_km = haversine_distance_km(
            float(prev_tx.latitude),
            float(prev_tx.longitude),
            float(tx.latitude),
            float(tx.longitude),
        )
        calculated_speed = dist_km / time_diff_hours

        if calculated_speed > max_speed_kmh:
            return True, {
                "rule_type": "geo_velocity",
                "max_speed_kmh": max_speed_kmh,
                "calculated_speed_kmh": round(calculated_speed, 2),
                "distance_km": round(dist_km, 2),
                "time_diff_hours": round(time_diff_hours, 4),
                "prior_location": [float(prev_tx.latitude), float(prev_tx.longitude)],
                "current_location": [float(tx.latitude), float(tx.longitude)],
            }
        return False, {}

    def _evaluate_composite(
        self, db: Session, logic: dict, tx: Transaction
    ) -> Tuple[bool, Dict[str, Any]]:
        conditions = logic.get("conditions", [])
        matched_details = {}

        for cond in conditions:
            field = cond.get("field")
            op = cond.get("operator")
            target_val = cond.get("value")

            if field == "amount":
                tx_amt = float(tx.amount)
                if op == ">" and not (tx_amt > target_val):
                    return False, {}
                elif op == ">=" and not (tx_amt >= target_val):
                    return False, {}
                matched_details["amount"] = tx_amt

            elif field == "device.is_trusted":
                if not tx.device_id:
                    # No device associated with transaction
                    if target_val is False:
                        matched_details["device.is_trusted"] = False
                    else:
                        return False, {}
                else:
                    device = device_repo.get_by_id(db, str(tx.device_id))
                    is_trusted = device.is_trusted if device else False
                    if op == "==" and is_trusted != target_val:
                        return False, {}
                    matched_details["device.is_trusted"] = is_trusted

        return True, {"rule_type": "composite", "matched_conditions": matched_details}

    def _evaluate_device_trust(
        self, db: Session, logic: dict, tx: Transaction
    ) -> Tuple[bool, Dict[str, Any]]:
        if not tx.device_id:
            return True, {"rule_type": "device_trust", "device_present": False}
        device = device_repo.get_by_id(db, str(tx.device_id))
        if not device or not device.is_trusted:
            return True, {
                "rule_type": "device_trust",
                "device_id": str(tx.device_id),
                "is_trusted": False,
            }
        return False, {}

    def _calculate_risk_score(self, severity: RuleSeverity, context_data: dict) -> float:
        base_scores = {
            RuleSeverity.LOW: 0.25,
            RuleSeverity.MEDIUM: 0.50,
            RuleSeverity.HIGH: 0.75,
            RuleSeverity.CRITICAL: 0.95,
        }
        return base_scores.get(severity, 0.50)


rule_engine = RuleEngine()
