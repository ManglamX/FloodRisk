"""
Phase 3 – MongoDB Importer
===========================
Reads the MapReduce output CSV (processed flood risk indicators) and
imports each row as a document into MongoDB.

Collection: flood_db.risk_indicators

Each document has the shape:
{
  "key":                      "GLOBAL_2022-01",
  "location":                 "GLOBAL",
  "year_month":               "2022-01",
  "total_days":               31,
  "flood_count":              3,
  "flood_rate_pct":           9.68,
  "mean_rainfall":            12.4,
  "max_rainfall":             48.2,
  "mean_river_discharge":     18.7,
  "mean_river_level":         3.1,
  "mean_soil_saturation":     55.3,
  "pearson_r_rain_discharge": 0.82,
  "flood_risk_index":         34.7,
  "imported_at":              ISODate("2025-...")
}

ENVIRONMENT VARIABLES (add to .env):
  MONGO_URI=mongodb://localhost:27017   (or Atlas URI)
  MONGO_DB=flood_db
  MONGO_COLLECTION=risk_indicators

USAGE:
  python mongo_import.py
  python mongo_import.py --input path/to/custom_output.csv
"""

import os
import csv
import sys
import argparse
from datetime import datetime, timezone

import dotenv

dotenv.load_dotenv()

try:
    from pymongo import MongoClient, UpdateOne
    from pymongo.errors import BulkWriteError
except ImportError:
    print("[ERROR] pymongo is not installed.")
    print("        Run: pip install pymongo")
    sys.exit(1)

# ── Config ──────────────────────────────────────────────────────────────────
MONGO_URI        = os.getenv("MONGO_URI",        "mongodb://localhost:27017")
MONGO_DB         = os.getenv("MONGO_DB",          "flood_db")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION",  "risk_indicators")

DEFAULT_INPUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "mapreduce", "local_output.csv"
)


def cast_row(row: dict) -> dict:
    """Convert string fields from CSV into proper Python types."""
    int_fields   = {"total_days", "flood_count"}
    float_fields = {
        "flood_rate_pct", "mean_rainfall", "max_rainfall",
        "mean_river_discharge", "mean_river_level",
        "mean_soil_saturation", "pearson_r_rain_discharge",
        "flood_risk_index"
    }
    doc = {}
    for k, v in row.items():
        key = k.strip()
        val = v.strip()
        if key in int_fields:
            doc[key] = int(val)
        elif key in float_fields:
            doc[key] = float(val)
        else:
            doc[key] = val
    doc["imported_at"] = datetime.now(timezone.utc)
    return doc


def determine_alert_level(risk_index: float) -> str:
    """Convert numeric flood_risk_index to human-readable alert level."""
    if risk_index >= 70:
        return "HIGH"
    elif risk_index >= 40:
        return "MODERATE"
    else:
        return "LOW"


def main(input_path: str):
    print(f"[INFO] Input CSV : {input_path}")
    print(f"[INFO] MongoDB   : {MONGO_URI} / {MONGO_DB}.{MONGO_COLLECTION}")
    print()

    if not os.path.exists(input_path):
        print(f"[ERROR] Input file not found: {input_path}")
        print("        Run the MapReduce step first (Phase 2).")
        sys.exit(1)

    # ── Connect ──────────────────────────────────────────────────────────────
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        print("[INFO] Connected to MongoDB.")
    except Exception as e:
        print(f"[ERROR] Cannot connect to MongoDB: {e}")
        sys.exit(1)

    db         = client[MONGO_DB]
    collection = db[MONGO_COLLECTION]

    # Create index for fast lookup by key
    collection.create_index("key", unique=True)
    collection.create_index("year_month")
    collection.create_index("flood_risk_index")

    # ── Read CSV ─────────────────────────────────────────────────────────────
    operations = []
    rows_read  = 0

    with open(input_path, newline="") as f:
        reader = csv.DictReader(f)
        for raw_row in reader:
            doc = cast_row(raw_row)
            doc["alert_level"] = determine_alert_level(doc["flood_risk_index"])

            # Upsert: replace document if key already exists
            operations.append(
                UpdateOne(
                    filter={"key": doc["key"]},
                    update={"$set": doc},
                    upsert=True
                )
            )
            rows_read += 1

    if not operations:
        print("[WARNING] No data rows found in the input CSV.")
        sys.exit(0)

    # ── Bulk write ─────────────────────────────────────────────────────────
    try:
        result = collection.bulk_write(operations, ordered=False)
        print(f"[SUCCESS] Inserted/Updated {result.upserted_count + result.modified_count}"
              f" documents into {MONGO_DB}.{MONGO_COLLECTION}")
        print(f"          Upserted : {result.upserted_count}")
        print(f"          Modified : {result.modified_count}")
        print(f"          Total    : {rows_read} rows read")
    except BulkWriteError as bwe:
        print(f"[WARNING] Bulk write finished with errors: {bwe.details}")

    # ── Preview top risk months ─────────────────────────────────────────────
    print()
    print("Top 5 highest flood risk months:")
    top5 = collection.find({}, {"_id": 0, "year_month": 1, "flood_risk_index": 1,
                                 "alert_level": 1, "mean_rainfall": 1}
                            ).sort("flood_risk_index", -1).limit(5)
    for doc in top5:
        print(f"  {doc['year_month']}  Risk={doc['flood_risk_index']}  "
              f"Alert={doc['alert_level']}  AvgRain={doc['mean_rainfall']} mm")

    client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=DEFAULT_INPUT,
                        help="Path to processed_indicators CSV from MapReduce")
    args = parser.parse_args()
    main(args.input)
