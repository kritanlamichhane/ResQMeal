"""
Shared Feature Engineering for ShelfLife ML
===========================================
Transforms raw batch + POS + weather inputs into deterministic numeric feature
matrices shared identically between training and inference to prevent train/serve skew.
"""

from typing import List
import numpy as np
import pandas as pd
from ai_engine.data.synthetic_generator import CATEGORY_PROFILES

CATEGORY_TO_ID = {
    "MEALS": 0,
    "BAKERY": 1,
    "GROCERY": 2,
    "PRODUCE": 3,
    "SNACKS": 4,
    "DAIRY": 5,
    "BEVERAGES": 6,
}

WEATHER_TO_ID = {
    "Clear": 0,
    "Cloudy": 1,
    "Rain": 2,
    "Storm": 3,
}

FEATURE_COLUMNS: List[str] = [
    "category_id",
    "weather_id",
    "quantity_initial",
    "quantity_remaining",
    "remaining_ratio",
    "retail_price",
    "margin_ratio",
    "hours_to_expiry",
    "storage_temp_c",
    "temp_excess_c",
    "day_of_week",
    "is_weekend",
    "is_holiday",
    "avg_daily_pos_sales",
    "projected_sellthrough_ratio",
]


def build_feature_matrix(df: pd.DataFrame) -> np.ndarray:
    """
    Convert a DataFrame of raw batch records into a 2D float32 numpy array
    aligned with ``FEATURE_COLUMNS``.
    """
    work = df.copy()

    cat_upper = work["category"].astype(str).str.upper()
    work["category_id"] = cat_upper.map(lambda c: CATEGORY_TO_ID.get(c, 0))
    work["weather_id"] = work["weather_condition"].astype(str).str.capitalize().map(
        lambda w: WEATHER_TO_ID.get(w, 0)
    )

    qty_init = np.maximum(1.0, work["quantity_initial"].astype(float))
    qty_rem = np.maximum(0.0, work["quantity_remaining"].astype(float))
    work["remaining_ratio"] = qty_rem / qty_init

    retail = np.maximum(1.0, work["retail_price"].astype(float))
    cost = np.maximum(0.0, work["unit_cost"].astype(float))
    work["margin_ratio"] = np.clip((retail - cost) / retail, 0.0, 1.0)

    ideal_temps = cat_upper.map(lambda c: CATEGORY_PROFILES.get(c, {}).get("ideal_temp", 4.0))
    work["temp_excess_c"] = np.maximum(0.0, work["storage_temp_c"].astype(float) - ideal_temps)

    work["is_weekend"] = work["day_of_week"].astype(int).isin([5, 6]).astype(int)
    work["is_holiday"] = work["is_holiday"].astype(int)

    # Expected sales before expiry based on 14 operating hours/day
    hourly_pos = np.maximum(0.1, work["avg_daily_pos_sales"].astype(float) / 14.0)
    hours_capped = np.minimum(72.0, np.maximum(0.5, work["hours_to_expiry"].astype(float)))
    expected_sales = hourly_pos * hours_capped
    work["projected_sellthrough_ratio"] = np.clip(expected_sales / np.maximum(1.0, qty_rem), 0.0, 3.0)

    return work[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
