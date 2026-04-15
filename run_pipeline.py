# -*- coding: utf-8 -*-
"""
run_pipeline.py - Full Big Data Pipeline Runner (Local / Windows)
=================================================================
Executes all 3 phases in order without needing Hadoop or MongoDB installed.
For academic demonstration and local testing.

Usage:
  python run_pipeline.py

Phases:
  Phase 1 – Generate extended_flood_data.csv with river_level & soil_saturation
  Phase 2 – Run local MapReduce (mapper → sort → reducer)
  Phase 3 – Import processed indicators into MongoDB (skip if unavailable)
"""

import subprocess
import sys
import os

BASE = os.path.dirname(os.path.abspath(__file__))
PY   = sys.executable


def banner(title):
    import sys
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print()
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)


def run(cmd, cwd=None):
    result = subprocess.run(cmd, cwd=cwd or BASE)
    if result.returncode != 0:
        print(f"\n[ERROR] Command failed: {' '.join(cmd)}")
        sys.exit(result.returncode)


def main():
    banner("Phase 1 - Data Ingestion: Generating Extended Dataset")
    run([PY, os.path.join(BASE, "hadoop", "data_ingestion", "generate_extended_dataset.py")])

    banner("Phase 2 - MapReduce: Local Simulation")
    run([PY, os.path.join(BASE, "hadoop", "mapreduce", "local_test_mapreduce.py")])

    banner("Phase 3 - MongoDB Import")
    mongo_input = os.path.join(BASE, "hadoop", "mapreduce", "local_output.csv")
    result = subprocess.run(
        [PY, os.path.join(BASE, "hadoop", "mongodb", "mongo_import.py"), "--input", mongo_input],
        cwd=BASE
    )
    if result.returncode != 0:
        print("[WARN] MongoDB import failed (MongoDB may not be running).")
        print("       Start MongoDB and re-run: python hadoop/mongodb/mongo_import.py")
    else:
        print("[OK] MongoDB import successful.")

    banner("Pipeline Complete")
    print("  Phases 1 and 2 complete. Start the Flask app with: python app.py")
    print()


if __name__ == "__main__":
    main()
