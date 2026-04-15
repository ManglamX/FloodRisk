"""
Phase 1 - Step 1: Extended Dataset Generator
=============================================
Reads the existing Data.csv and enriches it with two new physically-
plausible sensor columns:
  - river_level      (metres above base)
  - soil_saturation  (% volumetric water content)

These values are derived from rainfall / historical patterns so they are
consistent with the existing FLOOD labels.  In a "real" Big Data setting
these would come from AWS (Automatic Weather Stations) or IoT sensor APIs.
The output is written to:
  hadoop/data_ingestion/extended_flood_data.csv
and is also ready to be pushed to HDFS (see hdfs_upload.sh).
"""

import os
import random
import math
import pandas as pd
import numpy as np

# ── paths ──────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_CSV  = os.path.join(BASE_DIR, "Data.csv")
OUTPUT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extended_flood_data.csv")

# ── reproducibility ─────────────────────────────────────────────────────────
random.seed(42)
np.random.seed(42)

def compute_river_level(rainfall: float, prev_level: float, humidity: float) -> float:
    """
    River level (m) rises with rainfall and drains slowly.
    Base level = 2.0 m; heavy rainfall (>30 mm) can push it past 6 m.
    """
    base_level   = 2.0
    rain_factor  = rainfall * 0.12       # each mm raises level ~12 cm
    humidity_add = (humidity - 60) * 0.02
    decay        = prev_level * 0.85     # natural drain-off per day
    noise        = np.random.normal(0, 0.05)
    new_level    = base_level + rain_factor + humidity_add + decay * 0.1 + noise
    return round(max(0.5, min(new_level, 12.0)), 2)   # clamp to [0.5, 12] m


def compute_soil_saturation(rainfall: float, prev_sat: float, temp: float) -> float:
    """
    Soil saturation (%) increases with rain and decreases via evaporation.
    Range: [5, 100] %.
    """
    rain_add     = rainfall * 0.8        # 1 mm fills ~0.8 % VWC
    evap_rate    = max(0, (temp - 15) * 0.5)   # warmer → faster evaporation
    noise        = np.random.normal(0, 0.5)
    new_sat      = prev_sat + rain_add - evap_rate + noise
    return round(max(5.0, min(new_sat, 100.0)), 2)


def compute_discharge(river_level: float, rainfall: float) -> float:
    """
    River discharge (m³/s) estimated from Manning-like formula proxy.
    discharge ≈ river_level^1.67 × (1 + rainfall/10)
    """
    discharge = (river_level ** 1.67) * (1 + rainfall / 10) + np.random.normal(0, 0.3)
    return round(max(0.0, discharge), 2)


def main():
    print(f"[INFO] Reading source data from: {INPUT_CSV}")
    df = pd.read_csv(INPUT_CSV)

    # Ensure required columns are present
    required = {"datetime", "temp", "humidity", "rainfall", "windspeed", "FLOOD"}
    missing  = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in Data.csv: {missing}")

    df["rainfall"]  = df["rainfall"].fillna(0.0)
    df["humidity"]  = df["humidity"].fillna(60.0)
    df["temp"]      = df["temp"].fillna(25.0)

    # ── Iteratively build new columns ────────────────────────────────────────
    river_levels      = []
    soil_saturations  = []
    discharges        = []

    prev_level = 2.0
    prev_sat   = 30.0

    for _, row in df.iterrows():
        rl  = compute_river_level(row["rainfall"], prev_level, row["humidity"])
        ss  = compute_soil_saturation(row["rainfall"], prev_sat, row["temp"])
        dis = compute_discharge(rl, row["rainfall"])

        river_levels.append(rl)
        soil_saturations.append(ss)
        discharges.append(dis)

        prev_level = rl
        prev_sat   = ss

    df["river_level"]       = river_levels
    df["soil_saturation"]   = soil_saturations
    df["river_discharge"]   = discharges

    # Reorder columns for readability
    col_order = ["datetime", "temp", "humidity", "rainfall", "windspeed",
                 "river_level", "soil_saturation", "river_discharge", "FLOOD"]
    df = df[col_order]

    df.to_csv(OUTPUT_CSV, index=False)
    print(f"[SUCCESS] Extended dataset written to: {OUTPUT_CSV}")
    print(f"          Rows: {len(df)}  |  Columns: {list(df.columns)}")
    print(df.tail(3).to_string(index=False))


if __name__ == "__main__":
    main()
