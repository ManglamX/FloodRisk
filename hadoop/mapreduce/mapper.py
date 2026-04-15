#!/usr/bin/env python3
"""
Phase 2 – MapReduce Mapper
===========================
Reads extended_flood_data.csv rows from stdin (fed by Hadoop Streaming).

Input line format (CSV):
  datetime, temp, humidity, rainfall, windspeed,
  river_level, soil_saturation, river_discharge, FLOOD

Output (tab-separated key → value sent to reducer):
  Key  : location_year_month   (we use "GLOBAL_<YYYY>-<MM>" because this
          dataset has no location column; swap to real location when available)
  Value: rainfall|river_discharge|soil_saturation|river_level|flood_label

The reducer will aggregate these values to compute:
  - Mean & variance of each feature per (location, month)
  - Pearson correlation: rainfall ↔ river_discharge
  - Flood occurrence rate per month
"""

import sys
import csv

def emit(key: str, value: str):
    """Write a tab-separated key-value pair to stdout."""
    print(f"{key}\t{value}")


def main():
    reader = csv.reader(sys.stdin)
    header_skipped = False

    for row in reader:
        # Skip header row
        if not header_skipped:
            if row and row[0].strip().lower() == "datetime":
                header_skipped = True
                continue

        if len(row) < 9:
            continue   # skip malformed lines

        try:
            date_str         = row[0].strip()          # e.g. "2022-01-15"
            # temp           = row[1]  (not used in key, passed in value)
            # humidity       = row[2]
            rainfall         = float(row[3])
            # windspeed      = row[4]
            river_level      = float(row[5])
            soil_saturation  = float(row[6])
            river_discharge  = float(row[7])
            flood_label      = int(row[8])

            # Build composite key: GLOBAL_YYYY-MM
            year_month = date_str[:7]          # "2022-01"
            key        = f"GLOBAL_{year_month}"

            # Value: pipe-separated numeric fields
            value = f"{rainfall}|{river_discharge}|{soil_saturation}|{river_level}|{flood_label}"

            emit(key, value)

        except (ValueError, IndexError):
            # Skip rows with bad/missing data silently
            continue


if __name__ == "__main__":
    main()
