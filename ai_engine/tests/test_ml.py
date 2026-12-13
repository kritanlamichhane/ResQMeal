"""Unit tests for ShelfLife synthetic data generation, feature engineering, and ML forecasting."""

from pathlib import Path
from ai_engine.data.synthetic_generator import generate_spoilage_dataset
from ai_engine.ml.features import FEATURE_COLUMNS, build_feature_matrix
from ai_engine.ml.trainer import train_spoilage_models
from ai_engine.ml.predictor import SpoilagePredictor
from ai_engine.schemas import BatchForecastInput


def test_synthetic_dataset_and_features():
    df = generate_spoilage_dataset(n_samples=300, seed=7)
    assert len(df) == 300
    assert (df["unsold_units"] >= 0).all()
    assert (df["unsold_units"] <= df["quantity_remaining"]).all()
    assert df["spoilage_flag"].isin([0, 1]).all()

    X = build_feature_matrix(df)
    assert X.shape == (300, len(FEATURE_COLUMNS))


def test_train_and_predict_tiers(tmp_path: Path):
    metrics = train_spoilage_models(artifacts_dir=tmp_path, n_samples=1200)
    assert metrics.model_backend == "xgboost"
    assert metrics.risk_roc_auc >= 0.85
    assert metrics.unsold_r2 >= 0.70

    predictor = SpoilagePredictor(artifacts_dir=tmp_path)

    # Tier 2: Critical expiry (8h out)
    tier2 = predictor.predict(
        BatchForecastInput(
            batch_id=1,
            item_name="Sourdough Loaves",
            category="BAKERY",
            quantity_initial=24,
            quantity_remaining=18,
            retail_price=220.0,
            unit_cost=60.0,
            hours_to_expiry=8.0,
            storage_temp_c=20.0,
            weather_condition="Rain",
            avg_daily_pos_sales=10.0,
        )
    )
    assert tier2.recommended_tier == "TIER_2_RESCUE_ESCALATION"
    assert tier2.risk_level == "CRITICAL"
    assert 0.0 <= tier2.spoilage_risk_score <= 1.0

    # Tier 1: Preventive 48h window with high remaining stock & rainy weather
    tier1 = predictor.predict(
        BatchForecastInput(
            batch_id=2,
            item_name="Artisan Croissants",
            category="BAKERY",
            quantity_initial=40,
            quantity_remaining=34,
            retail_price=140.0,
            unit_cost=45.0,
            hours_to_expiry=36.0,
            storage_temp_c=22.0,
            weather_condition="Storm",
            avg_daily_pos_sales=8.0,
        )
    )
    assert tier1.recommended_tier == "TIER_1_FLASH_SPECIAL"
    assert tier1.predicted_unsold_units >= 3

    # Healthy: Long shelf life and low remaining stock
    healthy = predictor.predict(
        BatchForecastInput(
            batch_id=3,
            item_name="Greek Yogurt Cups",
            category="DAIRY",
            quantity_initial=40,
            quantity_remaining=5,
            retail_price=110.0,
            unit_cost=35.0,
            hours_to_expiry=84.0,
            storage_temp_c=2.5,
            weather_condition="Clear",
            avg_daily_pos_sales=22.0,
        )
    )
    assert healthy.recommended_tier == "HEALTHY"
