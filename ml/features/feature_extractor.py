import sys
from pathlib import Path
_root = Path(__file__).resolve().parent.parent.parent
_backend = _root / "backend"
for _d in [str(_backend), str(_root)]:
    if _d not in sys.path:
        sys.path.insert(0, _d)

import math
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session

try:
    from app.models.transaction import Transaction
    from app.models.customer import Device
except ImportError:
    from backend.app.models.transaction import Transaction
    from backend.app.models.customer import Device


FEATURE_NAMES = [
    "amount",
    "hist_avg_amount",
    "amount_to_avg_ratio",
    "hist_std_amount",
    "tx_count_24h",
    "tx_amount_sum_24h",
    "time_since_prev_tx_hours",
    "is_new_destination",
    "device_sharing_count",
    "hour_sin",
    "hour_cos",
    "is_off_hours",
]


class FeatureExtractor:
    """
    Extracts behavioral, temporal, and relational features from transactions
    for machine learning anomaly detection.
    """

    @staticmethod
    def extract_from_db(db: Session, tx: Transaction) -> Dict[str, float]:
        """
        Extracts features for a specific transaction by querying historical data
        associated with the source account and device.
        """
        amount_val = float(tx.amount)
        tx_time = tx.tx_timestamp
        if tx_time.tzinfo is None:
            tx_time = tx_time.replace(tzinfo=timezone.utc)

        # 1. Historical spending metrics (prior to this transaction)
        hist_avg = amount_val
        hist_std = 0.0
        time_since_prev_hours = 24.0  # default when no prior tx
        tx_count_24h = 1
        tx_amount_sum_24h = amount_val
        is_new_dest = 1.0

        if tx.source_account_id:
            # Query prior transactions from this account
            prior_stmt = (
                select(Transaction.amount, Transaction.tx_timestamp, Transaction.destination_account_id)
                .where(
                    and_(
                        Transaction.source_account_id == tx.source_account_id,
                        Transaction.id != tx.id,
                        Transaction.tx_timestamp < tx_time,
                    )
                )
                .order_by(Transaction.tx_timestamp.desc())
            )
            priors = db.execute(prior_stmt).all()

            if priors:
                amounts = [float(p[0]) for p in priors]
                hist_avg = float(np.mean(amounts))
                hist_std = float(np.std(amounts)) if len(amounts) > 1 else 0.0

                # Time since immediately preceding transaction
                prev_time = priors[0][1]
                if prev_time.tzinfo is None:
                    prev_time = prev_time.replace(tzinfo=timezone.utc)
                diff_sec = max(0.0, (tx_time - prev_time).total_seconds())
                time_since_prev_hours = round(diff_sec / 3600.0, 4)

                # Check if destination account has been transacted with previously
                if tx.destination_account_id:
                    prior_dests = {p[2] for p in priors if p[2] is not None}
                    is_new_dest = 0.0 if tx.destination_account_id in prior_dests else 1.0

                # 24-hour rolling velocity & count
                cutoff_24h = tx_time - timedelta(hours=24)
                recent_24h = [p for p in priors if (p[1].replace(tzinfo=timezone.utc) if p[1].tzinfo is None else p[1]) >= cutoff_24h]
                tx_count_24h = len(recent_24h) + 1
                tx_amount_sum_24h = sum(float(p[0]) for p in recent_24h) + amount_val

        # Ratio of current amount to historical average
        amount_ratio = amount_val / (hist_avg + 1e-5)

        # 2. Device-sharing frequency
        device_sharing_count = 1.0
        if tx.device_id:
            dev_stmt = (
                select(func.count(func.distinct(Transaction.source_account_id)))
                .where(
                    and_(
                        Transaction.device_id == tx.device_id,
                        Transaction.tx_timestamp <= tx_time,
                    )
                )
            )
            sharing_res = db.scalar(dev_stmt)
            if sharing_res and sharing_res > 1:
                device_sharing_count = float(sharing_res)

        # 3. Temporal features (cyclical hour encoding + off-hours flag)
        hour = tx_time.hour + (tx_time.minute / 60.0)
        hour_sin = math.sin(2 * math.pi * hour / 24.0)
        hour_cos = math.cos(2 * math.pi * hour / 24.0)
        # Off-hours: 01:00 AM to 05:00 AM local/UTC
        is_off_hours = 1.0 if (1 <= tx_time.hour < 5) else 0.0

        features = {
            "amount": round(amount_val, 2),
            "hist_avg_amount": round(hist_avg, 2),
            "amount_to_avg_ratio": round(amount_ratio, 4),
            "hist_std_amount": round(hist_std, 2),
            "tx_count_24h": float(tx_count_24h),
            "tx_amount_sum_24h": round(tx_amount_sum_24h, 2),
            "time_since_prev_tx_hours": round(time_since_prev_hours, 4),
            "is_new_destination": float(is_new_dest),
            "device_sharing_count": float(device_sharing_count),
            "hour_sin": round(hour_sin, 4),
            "hour_cos": round(hour_cos, 4),
            "is_off_hours": float(is_off_hours),
        }
        return features

    @staticmethod
    def features_to_vector(features: Dict[str, float]) -> np.ndarray:
        """Converts a feature dictionary to an ordered NumPy array matching FEATURE_NAMES."""
        return np.array([features.get(f, 0.0) for f in FEATURE_NAMES], dtype=np.float64)

    @staticmethod
    def dataframe_to_matrix(df: pd.DataFrame) -> np.ndarray:
        """Extracts the ordered feature matrix from a pandas DataFrame."""
        return df[FEATURE_NAMES].to_numpy(dtype=np.float64)
