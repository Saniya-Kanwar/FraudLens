import math
from typing import Tuple, Dict, Any
import numpy as np
import pandas as pd
from ml.features.feature_extractor import FEATURE_NAMES


def generate_synthetic_transactions(
    n_samples: int = 6000,
    anomaly_ratio: float = 0.08,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, np.ndarray]:
    """
    Generates synthetic transaction feature records containing normal financial activity
    interspersed with realistic fraudulent and anomalous transaction patterns.

    Returns:
        (df_features, y_labels)
        df_features: DataFrame containing all FEATURE_NAMES
        y_labels: NumPy array of binary labels (0 = normal, 1 = anomaly/fraud)
    """
    rng = np.random.default_rng(random_state)
    n_anomalies = int(n_samples * anomaly_ratio)
    n_normal = n_samples - n_anomalies

    # -------------------------------------------------------------
    # 1. Normal Transactions
    # -------------------------------------------------------------
    # Normal spending: amounts around $15 - $350 (lognormal)
    normal_hist_avg = rng.uniform(40.0, 300.0, size=n_normal)
    ratio_jitter = rng.normal(1.0, 0.25, size=n_normal)
    ratio_jitter = np.clip(ratio_jitter, 0.2, 2.5)
    normal_amounts = np.clip(normal_hist_avg * ratio_jitter, 5.0, 1200.0)
    normal_ratios = normal_amounts / (normal_hist_avg + 1e-5)
    normal_stds = np.clip(normal_hist_avg * rng.uniform(0.15, 0.45, size=n_normal), 5.0, 150.0)

    # Normal velocity & frequency (1-6 transactions per 24h)
    normal_tx_counts = rng.integers(1, 6, size=n_normal).astype(float)
    normal_tx_sums = normal_amounts + (normal_tx_counts - 1) * normal_hist_avg * rng.uniform(0.7, 1.2, size=n_normal)
    normal_time_since = rng.exponential(scale=18.0, size=n_normal)  # hours
    normal_time_since = np.clip(normal_time_since, 0.5, 96.0)

    # Beneficiary & device
    normal_new_dest = (rng.uniform(0, 1, size=n_normal) < 0.15).astype(float)
    normal_device_sharing = np.ones(n_normal, dtype=float)
    # Rare benign sharing (e.g. household device)
    benign_shared_idx = rng.choice(n_normal, size=int(n_normal * 0.03), replace=False)
    normal_device_sharing[benign_shared_idx] = 2.0

    # Normal transaction timing (predominantly 08:00 - 23:00)
    normal_hours = rng.normal(14.0, 4.0, size=n_normal) % 24
    normal_hour_sin = np.sin(2 * np.pi * normal_hours / 24.0)
    normal_hour_cos = np.cos(2 * np.pi * normal_hours / 24.0)
    normal_off_hours = ((normal_hours >= 1.0) & (normal_hours < 5.0)).astype(float)

    normal_data = {
        "amount": normal_amounts,
        "hist_avg_amount": normal_hist_avg,
        "amount_to_avg_ratio": normal_ratios,
        "hist_std_amount": normal_stds,
        "tx_count_24h": normal_tx_counts,
        "tx_amount_sum_24h": normal_tx_sums,
        "time_since_prev_tx_hours": normal_time_since,
        "is_new_destination": normal_new_dest,
        "device_sharing_count": normal_device_sharing,
        "hour_sin": normal_hour_sin,
        "hour_cos": normal_hour_cos,
        "is_off_hours": normal_off_hours,
    }

    # -------------------------------------------------------------
    # 2. Anomalous / Fraud Patterns
    # -------------------------------------------------------------
    # We partition anomalies across distinct typologies
    sub_n = n_anomalies // 4
    rem_n = n_anomalies - (sub_n * 3)

    # Typology A: High-Amount Outlier / Sudden Account Drain
    # Huge spike relative to historical average
    a_hist_avg = rng.uniform(30.0, 150.0, size=sub_n)
    a_ratios = rng.uniform(8.0, 30.0, size=sub_n)
    a_amounts = a_hist_avg * a_ratios
    a_stds = a_hist_avg * 0.25
    a_tx_counts = rng.integers(1, 4, size=sub_n).astype(float)
    a_tx_sums = a_amounts + 100.0
    a_time_since = rng.uniform(2.0, 30.0, size=sub_n)
    a_new_dest = np.ones(sub_n, dtype=float)
    a_device_sharing = np.ones(sub_n, dtype=float)
    a_hours = rng.uniform(0.0, 24.0, size=sub_n)

    # Typology B: Velocity Attack / Rapid Card Testing
    # Extremely low inter-transaction interval, high 24h count
    b_hist_avg = rng.uniform(40.0, 200.0, size=sub_n)
    b_amounts = rng.uniform(10.0, 250.0, size=sub_n)
    b_ratios = b_amounts / (b_hist_avg + 1e-5)
    b_stds = rng.uniform(10.0, 50.0, size=sub_n)
    b_tx_counts = rng.integers(14, 45, size=sub_n).astype(float)
    b_tx_sums = b_amounts * b_tx_counts * rng.uniform(0.7, 1.1, size=sub_n)
    b_time_since = rng.uniform(0.005, 0.08, size=sub_n)  # 18 to 280 seconds
    b_new_dest = (rng.uniform(0, 1, size=sub_n) < 0.70).astype(float)
    b_device_sharing = rng.choice([1.0, 2.0], size=sub_n)
    b_hours = rng.uniform(0.0, 24.0, size=sub_n)

    # Typology C: Account Takeover & Mule Network (Off-hours + New Beneficiary + Shared Device)
    c_hist_avg = rng.uniform(50.0, 250.0, size=sub_n)
    c_amounts = rng.uniform(1500.0, 6000.0, size=sub_n)
    c_ratios = c_amounts / (c_hist_avg + 1e-5)
    c_stds = rng.uniform(20.0, 60.0, size=sub_n)
    c_tx_counts = rng.integers(3, 10, size=sub_n).astype(float)
    c_tx_sums = c_amounts * 1.5
    c_time_since = rng.uniform(0.2, 2.0, size=sub_n)
    c_new_dest = np.ones(sub_n, dtype=float)
    c_device_sharing = rng.integers(3, 8, size=sub_n).astype(float)  # 3-7 distinct accounts on 1 device
    c_hours = rng.uniform(1.2, 4.8, size=sub_n)  # 01:12 AM - 04:48 AM

    # Typology D: Massive Multi-Vector Surge
    d_hist_avg = rng.uniform(50.0, 300.0, size=rem_n)
    d_amounts = rng.uniform(4000.0, 12000.0, size=rem_n)
    d_ratios = d_amounts / (d_hist_avg + 1e-5)
    d_stds = rng.uniform(20.0, 80.0, size=rem_n)
    d_tx_counts = rng.integers(8, 20, size=rem_n).astype(float)
    d_tx_sums = d_amounts * 2.5
    d_time_since = rng.uniform(0.02, 0.4, size=rem_n)
    d_new_dest = np.ones(rem_n, dtype=float)
    d_device_sharing = rng.integers(2, 5, size=rem_n).astype(float)
    d_hours = rng.uniform(0.5, 4.5, size=rem_n)

    # Concatenate anomalies
    anom_amounts = np.concatenate([a_amounts, b_amounts, c_amounts, d_amounts])
    anom_hist_avg = np.concatenate([a_hist_avg, b_hist_avg, c_hist_avg, d_hist_avg])
    anom_ratios = np.concatenate([a_ratios, b_ratios, c_ratios, d_ratios])
    anom_stds = np.concatenate([a_stds, b_stds, c_stds, d_stds])
    anom_tx_counts = np.concatenate([a_tx_counts, b_tx_counts, c_tx_counts, d_tx_counts])
    anom_tx_sums = np.concatenate([a_tx_sums, b_tx_sums, c_tx_sums, d_tx_sums])
    anom_time_since = np.concatenate([a_time_since, b_time_since, c_time_since, d_time_since])
    anom_new_dest = np.concatenate([a_new_dest, b_new_dest, c_new_dest, d_new_dest])
    anom_device_sharing = np.concatenate([a_device_sharing, b_device_sharing, c_device_sharing, d_device_sharing])
    anom_hours = np.concatenate([a_hours, b_hours, c_hours, d_hours])
    anom_hour_sin = np.sin(2 * np.pi * anom_hours / 24.0)
    anom_hour_cos = np.cos(2 * np.pi * anom_hours / 24.0)
    anom_off_hours = ((anom_hours >= 1.0) & (anom_hours < 5.0)).astype(float)

    anom_data = {
        "amount": anom_amounts,
        "hist_avg_amount": anom_hist_avg,
        "amount_to_avg_ratio": anom_ratios,
        "hist_std_amount": anom_stds,
        "tx_count_24h": anom_tx_counts,
        "tx_amount_sum_24h": anom_tx_sums,
        "time_since_prev_tx_hours": anom_time_since,
        "is_new_destination": anom_new_dest,
        "device_sharing_count": anom_device_sharing,
        "hour_sin": anom_hour_sin,
        "hour_cos": anom_hour_cos,
        "is_off_hours": anom_off_hours,
    }

    # Combine into unified dataset
    combined_dict = {}
    for col in FEATURE_NAMES:
        combined_dict[col] = np.concatenate([normal_data[col], anom_data[col]])

    y_labels = np.concatenate([np.zeros(n_normal, dtype=int), np.ones(n_anomalies, dtype=int)])

    # Permute dataset uniformly
    indices = rng.permutation(n_samples)
    df = pd.DataFrame({col: combined_dict[col][indices] for col in FEATURE_NAMES})
    y_labels = y_labels[indices]

    return df, y_labels
