"""
ShelfLife ML Inference Predictor
================================
Loads persisted XGBoost/LightGBM/Sklearn artifacts (or auto-trains on first run)
and produces calibrated ``spoilage_risk_score`` (0.0-1.0), ``predicted_unsold_units``,
and two-stage lifecycle tier recommendations.
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional

import joblib
import numpy as np
import pandas as pd

from ai_engine.config import ai_settings
from ai_engine.data.synthetic_generator import CATEGORY_PROFILES
from ai_engine.ml.features import build_feature_matrix
from ai_engine.ml.trainer import train_spoilage_models
from ai_engine.schemas import BatchForecastInput, BatchForecastOutput


class SpoilagePredictor:
    """Thread-safe inference wrapper for ShelfLife spoilage & demand forecasting."""

    def __init__(self, artifacts_dir: Optional[Path] = None):
        self.artifacts_dir = Path(artifacts_dir or ai_settings.ML_ARTIFACTS_DIR)
        self.risk_model = None
        self.unsold_model = None
        self.metrics: Dict[str, Any] = {}
        self._ensure_loaded()

    def _ensure_loaded(self) -> None:
        risk_path = self.artifacts_dir / "risk_model.joblib"
        unsold_path = self.artifacts_dir / "unsold_model.joblib"
        metrics_path = self.artifacts_dir / "metrics.json"

        if not (risk_path.exists() and unsold_path.exists()):
            metrics_obj = train_spoilage_models(self.artifacts_dir)
            self.metrics = metrics_obj.model_dump(mode="json")
        elif metrics_path.exists():
            with open(metrics_path, "r", encoding="utf-8") as f:
                self.metrics = json.load(f)

        self.risk_model = joblib.load(risk_path)
        self.unsold_model = joblib.load(unsold_path)

    @staticmethod
    def _explain_factors(req: BatchForecastInput, predicted_unsold: int) -> List[str]:
        factors: List[str] = []
        if req.hours_to_expiry <= ai_settings.TIER2_MAX_HOURS_TO_EXPIRY:
            factors.append(f"Critical expiry window ({req.hours_to_expiry:.1f}h remaining)")
        elif req.hours_to_expiry <= ai_settings.TIER1_MAX_HOURS_TO_EXPIRY:
            factors.append(f"48h preventive window ({req.hours_to_expiry:.1f}h remaining)")

        if req.weather_condition in ("Rain", "Storm"):
            factors.append(f"{req.weather_condition} weather expected to reduce walk-in footfall")

        ideal_temp = CATEGORY_PROFILES.get(req.category.upper(), {}).get("ideal_temp", 4.0)
        if req.storage_temp_c > ideal_temp + 2.5:
            factors.append(
                f"Storage temp {req.storage_temp_c:.1f}C exceeds {req.category} target ({ideal_temp:.1f}C)"
            )

        if predicted_unsold > 0 and req.quantity_remaining > 0:
            pct = round((predicted_unsold / req.quantity_remaining) * 100)
            factors.append(f"Projected {predicted_unsold} unsold units ({pct}% of remaining stock)")

        return factors or ["Normal sell-through velocity expected"]

    def predict(self, req: BatchForecastInput) -> BatchForecastOutput:
        """Predict spoilage probability and unsold units for a single batch."""
        df = pd.DataFrame([req.model_dump()])
        X = build_feature_matrix(df)

        risk_prob = float(np.clip(self.risk_model.predict_proba(X)[0][1], 0.0, 1.0))
        raw_unsold = float(self.unsold_model.predict(X)[0])
        predicted_unsold = int(np.clip(round(raw_unsold), 0, req.quantity_remaining))

        # Categorize risk & map to Two-Stage Lifecycle tier
        if req.hours_to_expiry <= ai_settings.TIER2_MAX_HOURS_TO_EXPIRY and req.quantity_remaining > 0:
            recommended_tier = "TIER_2_RESCUE_ESCALATION"
            risk_level = "CRITICAL"
        elif (
            req.hours_to_expiry <= ai_settings.TIER1_MAX_HOURS_TO_EXPIRY
            and (risk_prob >= ai_settings.SPOILAGE_RISK_THRESHOLD or predicted_unsold >= 3)
        ):
            recommended_tier = "TIER_1_FLASH_SPECIAL"
            risk_level = "HIGH" if risk_prob >= 0.70 else "MEDIUM"
        else:
            recommended_tier = "HEALTHY"
            if risk_prob >= 0.65:
                risk_level = "HIGH"
            elif risk_prob >= 0.35:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"

        return BatchForecastOutput(
            batch_id=req.batch_id,
            spoilage_risk_score=round(risk_prob, 4),
            predicted_unsold_units=predicted_unsold,
            risk_level=risk_level,
            recommended_tier=recommended_tier,
            top_risk_factors=self._explain_factors(req, predicted_unsold),
            metrics=self.metrics,
        )


spoilage_predictor = SpoilagePredictor()
