"""
ShelfLife ML Model Trainer
==========================
Trains an XGBoost (or HistGradientBoosting fallback) classifier for
``spoilage_risk_score`` (0.0-1.0) and regressor for ``predicted_unsold_units``,
evaluates them on a held-out test split, and persists artifacts + metrics.
"""

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple, Dict, Any

import joblib
import numpy as np
from sklearn.metrics import (
    brier_score_loss,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from ai_engine.config import ai_settings
from ai_engine.data.synthetic_generator import generate_spoilage_dataset
from ai_engine.ml.features import build_feature_matrix
from ai_engine.schemas import MLModelMetrics

try:
    from xgboost import XGBClassifier, XGBRegressor
    HAS_XGBOOST = True
except ImportError:  # pragma: no cover - fallback for minimal environments
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    HAS_XGBOOST = False


def _create_models() -> Tuple[Any, Any, str]:
    if HAS_XGBOOST:
        risk_model = XGBClassifier(
            n_estimators=180,
            max_depth=5,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="logloss",
            random_state=42,
        )
        unsold_model = XGBRegressor(
            n_estimators=180,
            max_depth=5,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42,
        )
        return risk_model, unsold_model, "xgboost"

    risk_model = HistGradientBoostingClassifier(max_iter=150, max_depth=5, random_state=42)
    unsold_model = HistGradientBoostingRegressor(max_iter=150, max_depth=5, random_state=42)
    return risk_model, unsold_model, "sklearn-hist-gb"


def train_spoilage_models(
    artifacts_dir: Path | None = None,
    n_samples: int = 2500,
) -> MLModelMetrics:
    """
    Train spoilage risk and unsold-unit models and save artifacts to disk.
    """
    target_dir = Path(artifacts_dir or ai_settings.ML_ARTIFACTS_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)

    df = generate_spoilage_dataset(n_samples=n_samples, seed=42)
    X = build_feature_matrix(df)
    y_flag = df["spoilage_flag"].to_numpy(dtype=np.int32)
    y_unsold = df["unsold_units"].to_numpy(dtype=np.float32)

    X_train, X_test, yf_train, yf_test, yu_train, yu_test = train_test_split(
        X, y_flag, y_unsold, test_size=0.2, random_state=42, stratify=y_flag
    )

    risk_model, unsold_model, backend_name = _create_models()
    risk_model.fit(X_train, yf_train)
    unsold_model.fit(X_train, yu_train)

    # Evaluate on held-out split
    prob_pred = risk_model.predict_proba(X_test)[:, 1]
    unsold_pred = np.maximum(0.0, unsold_model.predict(X_test))

    metrics = MLModelMetrics(
        model_backend=backend_name,
        risk_roc_auc=round(float(roc_auc_score(yf_test, prob_pred)), 4),
        risk_brier_score=round(float(brier_score_loss(yf_test, prob_pred)), 4),
        unsold_mae=round(float(mean_absolute_error(yu_test, unsold_pred)), 2),
        unsold_rmse=round(float(math.sqrt(mean_squared_error(yu_test, unsold_pred))), 2),
        unsold_r2=round(float(r2_score(yu_test, unsold_pred)), 4),
        sample_count=len(df),
        trained_at=datetime.now(timezone.utc),
    )

    joblib.dump(risk_model, target_dir / "risk_model.joblib")
    joblib.dump(unsold_model, target_dir / "unsold_model.joblib")
    with open(target_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics.model_dump(mode="json"), f, indent=2)

    return metrics


if __name__ == "__main__":
    trained_metrics = train_spoilage_models()
    print("Trained ShelfLife ML models:", trained_metrics.model_dump_json(indent=2))
