"""
Phase 2 – Local MapReduce Test (Without Hadoop)
=================================================
Run the mapper → sort → reducer pipeline entirely on your local machine
using Python subprocess pipes, identical to what Hadoop Streaming does.

Usage:
  python local_test_mapreduce.py

Output:
  Prints the CSV result to console AND saves it to:
  hadoop/mapreduce/local_output.csv

This is useful for development and academic demonstration on Windows
without needing to install Hadoop locally.
"""

import subprocess
import sys
import os

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_CSV  = os.path.join(BASE_DIR, "hadoop", "data_ingestion", "extended_flood_data.csv")
OUTPUT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "local_output.csv")
MAPPER     = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapper.py")
REDUCER    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reducer.py")


def run_pipeline():
    print(f"[INFO] Input  : {INPUT_CSV}")
    print(f"[INFO] Mapper : {MAPPER}")
    print(f"[INFO] Reducer: {REDUCER}")
    print()

    if not os.path.exists(INPUT_CSV):
        print("[ERROR] extended_flood_data.csv not found!")
        print("        Run 'python generate_extended_dataset.py' first.")
        sys.exit(1)

    py = sys.executable    # use same python interpreter

    # Step 1: cat input | mapper.py
    with open(INPUT_CSV, "rb") as f:
        map_proc = subprocess.Popen(
            [py, MAPPER],
            stdin=f,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        mapped_output, map_err = map_proc.communicate()

    if map_proc.returncode != 0:
        print(f"[ERROR] Mapper failed:\n{map_err.decode()}")
        sys.exit(1)

    print(f"[Phase 2a] Mapper emitted {mapped_output.count(b'GLOBAL')} records")

    # Step 2: sort (Hadoop sorts between map and reduce)
    sorted_lines = sorted(mapped_output.decode("utf-8").splitlines())
    sorted_bytes = ("\n".join(sorted_lines) + "\n").encode("utf-8")

    # Step 3: sorted output | reducer.py
    red_proc = subprocess.Popen(
        [py, REDUCER],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    reduced_output, red_err = red_proc.communicate(input=sorted_bytes)

    if red_proc.returncode != 0:
        print(f"[ERROR] Reducer failed:\n{red_err.decode()}")
        sys.exit(1)

    result = reduced_output.decode("utf-8")

    # Save output
    with open(OUTPUT_CSV, "w") as out:
        out.write(result)

    print(f"[Phase 2b] Reducer complete. Rows: {result.count(chr(10)) - 1}")
    print(f"[INFO] Saved to: {OUTPUT_CSV}")
    print()
    print("=" * 70)
    print(result[:3000])   # preview first ~3000 chars
    if len(result) > 3000:
        print("... (truncated, see local_output.csv for full output)")
    print("=" * 70)


if __name__ == "__main__":
    run_pipeline()
