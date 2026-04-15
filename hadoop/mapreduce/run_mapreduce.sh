#!/usr/bin/env bash
# =============================================================================
# run_mapreduce.sh  –  Phase 2: Launch Hadoop Streaming MapReduce Job
# =============================================================================
# PREREQUISITES:
#   - Hadoop installed and HDFS running (start-dfs.sh)
#   - extended_flood_data.csv already uploaded to HDFS (Phase 1)
#   - $HADOOP_HOME environment variable is set
#
# USAGE:
#   chmod +x run_mapreduce.sh
#   ./run_mapreduce.sh
# =============================================================================

set -e

# ── Config ──────────────────────────────────────────────────────────────────
HADOOP_STREAMING_JAR="${HADOOP_HOME}/share/hadoop/tools/lib/hadoop-streaming-*.jar"
MAPPER="mapper.py"
REDUCER="reducer.py"
HDFS_INPUT="/flood_project/raw_data/extended_flood_data.csv"
HDFS_OUTPUT="/flood_project/processed_indicators"

echo "=================================================="
echo "  Flood Risk Prediction – Hadoop MapReduce Job"
echo "=================================================="

# 1. Make scripts executable
chmod +x "$MAPPER" "$REDUCER"

# 2. Clean previous output (Hadoop fails if output dir exists)
echo "[1/3] Removing old HDFS output dir (if exists)..."
hdfs dfs -rm -r -f "$HDFS_OUTPUT"

# 3. Run Hadoop Streaming job
echo "[2/3] Submitting Hadoop Streaming job..."
hadoop jar $HADOOP_STREAMING_JAR \
    -D mapreduce.job.name="FloodRiskCorrelation" \
    -D mapreduce.reduce.tasks=1 \
    -mapper  "$MAPPER" \
    -reducer "$REDUCER" \
    -input   "$HDFS_INPUT" \
    -output  "$HDFS_OUTPUT" \
    -file    "$MAPPER" \
    -file    "$REDUCER"

# 4. Show output
echo "[3/3] MapReduce job complete. Output:"
hdfs dfs -ls "$HDFS_OUTPUT"
echo ""
hdfs dfs -cat "$HDFS_OUTPUT/part-00000"

echo ""
echo "[SUCCESS] Processed indicators are now in HDFS at $HDFS_OUTPUT"
echo "          Run Phase 3 next: python mongo_import.py"
