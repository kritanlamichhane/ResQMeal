"""
Synthetic POS & Spoilage Dataset Generator
==========================================
Generates realistic multi-feature training records combining POS sales velocity,
batch inventory levels, hours to expiry, storage temperature, day of week,
holidays, and weather conditions.
"""

from typing import Tuple
import numpy as np
import pandas as pd

CATEGORIES = ["MEALS", "BAKERY", "GROCERY", "PRODUCE", "SNACKS", "DAIRY", "BEVERAGES"]
WEATHER_CONDITIONS = ["Clear", "Cloudy", "Rain", "Storm"]

# Baseline shelf-life sensitivity & optimal storage temp (Celsius) per category
CATEGORY_PROFILES = {
    "BAKERY": {"perishability": 0.22, "ideal_temp": 20.0, "base_velocity": 18.0},
    "MEALS": {"perishability": 0.26, "ideal_temp": 4.0, "base_velocity": 22.0},
    "PRODUCE": {"perishability": 0.24, "ideal_temp": 4.0, "base_velocity": 20.0},
    "DAIRY": {"perishability": 0.20, "ideal_temp": 3.0, "base_velocity": 16.0},
    "SNACKS": {"perishability": 0.10, "ideal_temp": 20.0, "base_velocity": 24.0},
    "GROCERY": {"perishability": 0.08, "ideal_temp": 18.0, "base_velocity": 15.0},
    "BEVERAGES": {"perishability": 0.06, "ideal_temp": 6.0, "base_velocity": 26.0},
}


def generate_spoilage_dataset(n_samples: int = 2500, seed: int = 42) -> pd.DataFrame:
    """
    Generate a synthetic dataset for training spoilage risk & unsold-unit models.

    Returns a DataFrame with raw input features plus two targets:
    - ``unsold_units`` (int): Actual units remaining unsold at expiry.
    - ``spoilage_flag`` (int 0/1): Binary indicator whether significant waste (>15% or >3 units) occurred.
    - ``spoilage_risk_target`` (float 0..1): Continuous latent spoilage probability.
    """
    rng = np.random.default_rng(seed)
    rows = []

    for _ in range(n_samples):
        cat = str(rng.choice(CATEGORIES))
        profile = CATEGORY_PROFILES[cat]

        dow = int(rng.integers(0, 7))
        is_holiday = bool(rng.choice([False, True], p=[0.86, 0.14]))
        weather = str(rng.choice(WEATHER_CONDITIONS, p=[0.55, 0.20, 0.18, 0.07]))

        qty_initial = int(rng.integers(15, 100))
        # Remaining fraction between 15% and 100%
        rem_frac = float(rng.uniform(0.15, 1.0))
        qty_remaining = max(1, int(round(qty_initial * rem_frac)))

        retail_price = round(float(rng.uniform(60.0, 380.0)), 2)
        unit_cost = round(retail_price * float(rng.uniform(0.28, 0.45)), 2)
        hours_to_expiry = round(float(rng.uniform(1.0, 96.0)), 2)

        # Storage temperature around category ideal, occasionally warmer (cold-chain drift)
        temp_drift = float(rng.normal(0.0, 2.2))
        if rng.random() < 0.12:
            temp_drift += float(rng.uniform(3.0, 7.0))
        storage_temp_c = round(profile["ideal_temp"] + temp_drift, 1)

        # Historical POS sales velocity (units/day)
        avg_daily_pos = max(
            3.0,
            round(profile["base_velocity"] * float(rng.uniform(0.6, 1.5)), 1),
        )

        # Weather & calendar demand multiplier
        demand_mult = 1.0
        if weather == "Rain":
            demand_mult *= 0.78
        elif weather == "Storm":
            demand_mult *= 0.62
        elif weather == "Cloudy":
            demand_mult *= 0.94

        if dow in (5, 6):  # Weekend boost
            demand_mult *= 1.15
        if is_holiday:
            demand_mult *= 1.10

        # Expected units that will sell in remaining hours
        effective_hourly_rate = (avg_daily_pos * demand_mult) / 14.0  # ~14 operating hours/day
        expected_sales = effective_hourly_rate * min(hours_to_expiry, 72.0) * float(rng.uniform(0.85, 1.15))

        unsold_units = int(max(0, min(qty_remaining, round(qty_remaining - expected_sales))))

        # Latent spoilage risk combines unsold ratio, urgency, perishability, and temp abuse
        unsold_ratio = unsold_units / max(1, qty_remaining)
        urgency = max(0.0, 1.0 - (hours_to_expiry / 60.0))
        temp_penalty = max(0.0, (storage_temp_c - profile["ideal_temp"] - 2.0) * 0.04)

        latent_risk = (
            0.52 * unsold_ratio
            + 0.28 * urgency
            + profile["perishability"] * 0.5
            + temp_penalty
            + float(rng.normal(0.0, 0.03))
        )
        spoilage_risk_target = float(np.clip(latent_risk, 0.01, 0.99))
        spoilage_flag = int(spoilage_risk_target >= 0.45 or unsold_units >= max(3, int(0.2 * qty_remaining)))

        rows.append(
            {
                "category": cat,
                "quantity_initial": qty_initial,
                "quantity_remaining": qty_remaining,
                "retail_price": retail_price,
                "unit_cost": unit_cost,
                "hours_to_expiry": hours_to_expiry,
                "storage_temp_c": storage_temp_c,
                "day_of_week": dow,
                "is_holiday": int(is_holiday),
                "weather_condition": weather,
                "avg_daily_pos_sales": avg_daily_pos,
                "unsold_units": unsold_units,
                "spoilage_flag": spoilage_flag,
                "spoilage_risk_target": round(spoilage_risk_target, 4),
            }
        )

    return pd.DataFrame(rows)
