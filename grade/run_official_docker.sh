#!/bin/bash
# Grade with the OFFICIAL SWE-bench harness (needs Docker). Preferred whenever Docker is available.
#   usage: run_official_docker.sh <predictions.jsonl> <run_id> [max_workers=16]
# Feed it clean patches (capture/clean_capture.sh, or tools/clean_patch.py for old runs), then run
# tools/apply_check.py logs/run_evaluation/<run_id> to confirm every patch applied with plain `git apply`.
PRED=${1:?predictions.jsonl}; RUN=${2:?run_id}; W=${3:-16}
python -m swebench.harness.run_evaluation \
  --dataset_name princeton-nlp/SWE-bench_Verified --split test \
  --predictions_path "$PRED" --run_id "$RUN" --max_workers "$W" --timeout 1800 --cache_level instance
python "$(dirname "$0")/../tools/apply_check.py" "logs/run_evaluation/$RUN"
