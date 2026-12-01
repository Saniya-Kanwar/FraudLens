import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from sklearn.model_selection import train_test_split

from ml.pipelines.synthetic_data import generate_synthetic_transactions
from ml.models.isolation_forest_model import FraudIsolationForest
from ml.pipelines.evaluator import ModelEvaluator


def get_default_model_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "models"


def train_and_evaluate_model(
    n_samples: int = 6000,
    anomaly_ratio: float = 0.08,
    model_version: str = "v1.0.0",
    anomaly_threshold: float = 0.70,
    n_estimators: int = 150,
    contamination: float = 0.08,
    save_artifact: bool = True,
    output_dir: Optional[str] = None,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Executes the complete machine learning training and evaluation pipeline:
    1. Synthesizes labeled transaction data.
    2. Performs stratified train/test split.
    3. Trains an Isolation Forest anomaly detection model.
    4. Evaluates performance metrics against labeled holdout data.
    5. Persists the model and metadata artifacts to disk.
    """
    target_dir = Path(output_dir) if output_dir else get_default_model_dir()
    target_dir.mkdir(parents=True, exist_ok=True)

    # 1. Generate synthetic dataset
    df, y = generate_synthetic_transactions(
        n_samples=n_samples,
        anomaly_ratio=anomaly_ratio,
        random_state=random_state,
    )

    # 2. Stratified train/test split (80% train, 20% test)
    X_train, X_test, y_train, y_test = train_test_split(
        df, y, test_size=0.20, random_state=random_state, stratify=y
    )

    # 3. Train Isolation Forest
    model = FraudIsolationForest(
        n_estimators=n_estimators,
        contamination=contamination,
        anomaly_threshold=anomaly_threshold,
        random_state=random_state,
        model_version=model_version,
    )
    model.fit(X_train)

    # 4. Evaluate against holdout test data
    evaluation = ModelEvaluator.evaluate(model, X_test, y_test)

    # 5. Persist artifacts
    model_path = str(target_dir / f"anomaly_detector_{model_version.replace('.', '_')}.joblib")
    meta_path = str(target_dir / f"anomaly_detector_{model_version.replace('.', '_')}_meta.json")

    # Also keep a pointer to latest
    latest_model_path = str(target_dir / "anomaly_detector_latest.joblib")
    latest_meta_path = str(target_dir / "anomaly_detector_latest_meta.json")

    summary = {
        "model_version": model_version,
        "artifact_path": model_path,
        "metadata_path": meta_path,
        "training_samples": len(X_train),
        "test_samples": len(X_test),
        "model_metadata": model.get_metadata(),
        "evaluation": evaluation,
    }

    if save_artifact:
        model.save(model_path)
        model.save(latest_model_path)
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        with open(latest_meta_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    print("Executing FraudLens Isolation Forest training pipeline...")
    res = train_and_evaluate_model(
        n_samples=6000,
        anomaly_ratio=0.08,
        model_version="v1.0.0",
        save_artifact=True,
    )
    print("Training complete!")
    print(f"Model saved to: {res['artifact_path']}")
    print(f"Metrics: {json.dumps(res['evaluation']['metrics'], indent=2)}")
    print(f"Confusion Matrix: {json.dumps(res['evaluation']['confusion_matrix'], indent=2)}")
    print(f"Separation: {json.dumps(res['evaluation']['score_separation'], indent=2)}")
