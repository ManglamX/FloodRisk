#!/usr/bin/env bash
# =============================================================================
# hdfs_upload.sh  –  Phase 1: Upload extended flood data to HDFS
# =============================================================================
# PREREQUISITES (run once before this script):
#   sudo apt install hadoop   OR use your Hadoop cluster / sandbox
#   start-dfs.sh              to start NameNode + DataNode
#
# USAGE:
#   chmod +x hdfs_upload.sh
#   ./hdfs_upload.sh
# =============================================================================

set -e   # exit on error

# ── Config ─────────────────────────────────────────────────────────────────
LOCAL_FILE="extended_flood_data.csv"
HDFS_DIR="/flood_project/raw_data"
HDFS_FILE="${HDFS_DIR}/extended_flood_data.csv"

echo "=================================================="
echo "  Flood Risk Prediction – HDFS Data Upload"
echo "=================================================="

# 1. Verify local file exists
if [ ! -f "$LOCAL_FILE" ]; then
    echo "[ERROR] $LOCAL_FILE not found."
    echo "        Run 'python generate_extended_dataset.py' first."
    exit 1
fi

# 2. Create HDFS directory (safe if already exists)
echo "[1/3] Creating HDFS directory: $HDFS_DIR"
hdfs dfs -mkdir -p "$HDFS_DIR"

# 3. Upload file (overwrite if already present)
echo "[2/3] Uploading $LOCAL_FILE -> $HDFS_FILE"
hdfs dfs -put -f "$LOCAL_FILE" "$HDFS_FILE"

# 4. Verify
echo "[3/3] Verifying upload..."
hdfs dfs -ls "$HDFS_DIR"
hdfs dfs -tail "$HDFS_FILE"

echo ""
echo "[SUCCESS] Data is now in HDFS at $HDFS_FILE"
echo "          Run the MapReduce job next (Phase 2)."
