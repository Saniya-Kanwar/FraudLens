import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_analyst_or_above, require_admin
from app.models.user import User
from app.schemas.ml import (
    PredictionResponse,
    BatchPredictionRequest,
    BatchPredictionResponse,
    ModelInfoResponse,
    ModelTrainRequest,
    ModelTrainResponse,
    SuspiciousStatsResponse,
)
from ml.service import ml_service

router = APIRouter(prefix="/ml", tags=["Machine Learning Anomaly Detection"])


@router.post(
    "/predict/{transaction_id}",
    response_model=PredictionResponse,
    summary="Generate ML anomaly score for a transaction",
    status_code=status.HTTP_200_OK,
)
def predict_transaction(
    transaction_id: uuid.UUID,
    persist: bool = Query(True, description="Persist prediction into model_predictions table"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> PredictionResponse:
    """
    Extracts transaction features from the database, computes an Isolation Forest
    normalized anomaly score [0.00, 1.00], maps to a risk category, and saves the
    prediction to `model_predictions`.
    """
    result = ml_service.predict_transaction(db, transaction_id, persist=persist)
    db.commit()
    return PredictionResponse(**result)


@router.post(
    "/predict-batch",
    response_model=BatchPredictionResponse,
    summary="Batch generate anomaly predictions",
)
def predict_batch(
    payload: BatchPredictionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> BatchPredictionResponse:
    """
    Performs batch anomaly scoring on multiple transactions.
    """
    results = ml_service.batch_predict(db, payload.transaction_ids, persist=payload.persist)
    db.commit()
    successful = [r for r in results if r.get("anomaly_score") is not None]
    return BatchPredictionResponse(
        predictions=results,
        total_requested=len(payload.transaction_ids),
        total_successful=len(successful),
    )


@router.get(
    "/predictions/{transaction_id}",
    response_model=PredictionResponse,
    summary="Retrieve stored ML prediction for a transaction",
)
def get_prediction(
    transaction_id: uuid.UUID,
    auto_generate: bool = Query(
        False, description="Compute prediction if none exists in database"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> PredictionResponse:
    """
    Retrieves the latest persisted prediction for a transaction from the database.
    """
    pred = ml_service.get_transaction_prediction(db, transaction_id)
    if not pred:
        if auto_generate:
            result = ml_service.predict_transaction(db, transaction_id, persist=True)
            db.commit()
            return PredictionResponse(**result)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No ML prediction found for transaction '{transaction_id}'. Use POST /predict/{transaction_id} or pass auto_generate=true.",
        )
    return PredictionResponse(
        transaction_id=pred.transaction_id,
        model_version=pred.model_version,
        anomaly_score=float(pred.anomaly_score),
        is_anomaly=pred.is_anomaly,
        risk_category=pred.risk_category,
        feature_snapshot=pred.feature_snapshot,
        prediction_timestamp=pred.prediction_timestamp,
        explanation=f"Stored prediction: score {float(pred.anomaly_score):.4f} ({pred.risk_category})",
    )


@router.get(
    "/statistics",
    response_model=SuspiciousStatsResponse,
    summary="View suspicious transaction and anomaly statistics",
)
def get_ml_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_above),
) -> SuspiciousStatsResponse:
    """
    Aggregates statistical overview of scored transactions, anomaly rates,
    and distribution across risk categories.
    """
    stats = ml_service.get_statistics(db)
    return SuspiciousStatsResponse(**stats)


@router.get(
    "/model-info",
    response_model=ModelInfoResponse,
    summary="View ML model metadata and evaluation benchmarks",
)
def get_model_info(
    current_user: User = Depends(require_analyst_or_above),
) -> ModelInfoResponse:
    """
    Returns active Isolation Forest model parameters, version, calibration bounds,
    and evaluation metrics on synthetic holdout data.
    """
    info = ml_service.get_model_info()
    return ModelInfoResponse(**info)


@router.post(
    "/train",
    response_model=ModelTrainResponse,
    summary="Trigger model training on synthetic data (Admin only)",
)
def trigger_model_training(
    payload: ModelTrainRequest,
    current_user: User = Depends(require_admin),
) -> ModelTrainResponse:
    """
    Retrains the Isolation Forest model on synthetic data, evaluates against holdout data,
    persists the artifacts, and reloads the active model. Restricted to ADMIN role.
    """
    summary = ml_service.train_model(
        n_samples=payload.n_samples,
        anomaly_ratio=payload.anomaly_ratio,
        anomaly_threshold=payload.anomaly_threshold,
        new_version=payload.new_version,
    )
    return ModelTrainResponse(
        model_version=summary["model_version"],
        artifact_path=summary["artifact_path"],
        training_samples=summary["training_samples"],
        test_samples=summary["test_samples"],
        evaluation=summary["evaluation"],
    )
