#!/usr/bin/env python3
"""
Phase 2 – MapReduce Reducer
=============================
Receives sorted key-value pairs from Hadoop Streaming (sorted by key).

Input (from mapper, tab-separated):
  GLOBAL_YYYY-MM   rainfall|river_discharge|soil_saturation|river_level|flood_label

For each (location, month) key, this reducer computes:
  ┌──────────────────────────────────────────────────────────────────┐
  │ Metric                  │ Purpose                               │
  │─────────────────────────│───────────────────────────────────────│
  │ mean_rainfall           │ Average rainfall intensity            │
  │ max_rainfall            │ Peak rainfall (extreme event marker)  │
  │ mean_river_discharge    │ Average river flow                    │
  │ mean_soil_saturation    │ Soil water content index              │
  │ mean_river_level        │ Average river height above base       │
  │ flood_count             │ Number of flood days                  │
  │ total_days              │ Total days in this month              │
  │ flood_rate_pct          │ Flood occurrence rate (%)             │
  │ pearson_r_rain_discharge │ Correlation: rainfall ↔ discharge    │
  │ flood_risk_index        │ Composite risk score [0,100]          │
  └──────────────────────────────────────────────────────────────────┘

Output (CSV, written to HDFS /flood_project/processed_indicators/):
  One row per (location, month) suitable for MongoDB import.
"""

import sys
import math
from collections import defaultdict


def pearson_r(xs: list, ys: list) -> float:
    """Compute Pearson correlation between two lists of equal length."""
    n = len(xs)
    if n < 2:
        return 0.0
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    num    = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    den_x  = math.sqrt(sum((x - mean_x) ** 2 for x in xs))
    den_y  = math.sqrt(sum((y - mean_y) ** 2 for y in ys))
    if den_x == 0 or den_y == 0:
        return 0.0
    return round(num / (den_x * den_y), 4)


def compute_flood_risk_index(mean_rainfall, mean_discharge, mean_soil_sat,
                              flood_rate_pct, pearson_r_val) -> float:
    """
    Composite flood risk index [0, 100] using a weighted formula.
    Weights are calibrated for the feature ranges in this dataset.
    """
    # Normalise each component to [0, 1] with expected max values
    r_norm   = min(mean_rainfall    / 80.0,  1.0)   # >80 mm → max
    d_norm   = min(mean_discharge   / 150.0, 1.0)   # >150 m³/s → max
    s_norm   = min(mean_soil_sat    / 100.0, 1.0)   # already 0–100 %
    f_norm   = min(flood_rate_pct   / 100.0, 1.0)
    p_norm   = max(0.0, pearson_r_val)               # positive correlation only

    # Weights (sum = 1.0)
    score = (0.25 * r_norm + 0.20 * d_norm + 0.20 * s_norm +
             0.25 * f_norm + 0.10 * p_norm)
    return round(score * 100, 2)


def emit_header():
    """Print CSV header to stdout."""
    cols = [
        "key", "location", "year_month",
        "total_days", "flood_count", "flood_rate_pct",
        "mean_rainfall", "max_rainfall",
        "mean_river_discharge", "mean_river_level",
        "mean_soil_saturation",
        "pearson_r_rain_discharge",
        "flood_risk_index"
    ]
    print(",".join(cols))


def process_group(current_key: str, records: list):
    """Aggregate records for one key and print a CSV output row."""
    if not records:
        return

    rainfalls    = [r[0] for r in records]
    discharges   = [r[1] for r in records]
    soils        = [r[2] for r in records]
    levels       = [r[3] for r in records]
    floods       = [r[4] for r in records]

    n               = len(records)
    flood_count     = sum(floods)
    flood_rate_pct  = round(flood_count / n * 100, 2)
    mean_rain       = round(sum(rainfalls) / n, 2)
    max_rain        = round(max(rainfalls), 2)
    mean_discharge  = round(sum(discharges) / n, 2)
    mean_level      = round(sum(levels) / n, 2)
    mean_soil       = round(sum(soils) / n, 2)
    p_r             = pearson_r(rainfalls, discharges)
    risk_index      = compute_flood_risk_index(mean_rain, mean_discharge,
                                               mean_soil, flood_rate_pct, p_r)

    # Parse location and year_month from key: "GLOBAL_2022-01"
    parts      = current_key.split("_", 1)
    location   = parts[0] if len(parts) >= 1 else "UNKNOWN"
    year_month = parts[1] if len(parts) == 2 else ""

    row = [
        current_key, location, year_month,
        n, flood_count, flood_rate_pct,
        mean_rain, max_rain,
        mean_discharge, mean_level,
        mean_soil,
        p_r,
        risk_index
    ]
    print(",".join(str(v) for v in row))


def main():
    emit_header()

    current_key = None
    records     = []

    for line in sys.stdin:
        line = line.rstrip("\n")
        if "\t" not in line:
            continue

        key, value = line.split("\t", 1)
        fields = value.split("|")
        if len(fields) < 5:
            continue

        try:
            record = (
                float(fields[0]),   # rainfall
                float(fields[1]),   # river_discharge
                float(fields[2]),   # soil_saturation
                float(fields[3]),   # river_level
                int(fields[4])      # flood_label
            )
        except ValueError:
            continue

        if key != current_key:
            if current_key is not None:
                process_group(current_key, records)
            current_key = key
            records     = [record]
        else:
            records.append(record)

    # Flush last group
    if current_key is not None:
        process_group(current_key, records)


if __name__ == "__main__":
    main()
