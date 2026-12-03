#!/usr/bin/env bash
set -euo pipefail

# Paired, one-factor ablation runner. BASELINE_TREE and VARIANT_TREE must be
# separate worktrees containing the same agent revision except for one change.
# This harness is intentionally never invoked by report generation.
if [[ $# -ne 6 ]]; then
  echo "Usage: $0 BASELINE_TREE VARIANT_TREE MODEL PROVIDER_URL TASK_FILE OUTPUT_DIR" >&2
  echo "Set provider credentials in the environment (do not put them in args)." >&2
  exit 2
fi

baseline_tree=$(realpath "$1")
variant_tree=$(realpath "$2")
model=$3
provider_url=$4
task_file=$(realpath "$5")
output_dir=$(realpath -m "$6")

if [[ "$baseline_tree" == "$variant_tree" ]]; then
  echo "Baseline and variant must be separate trees." >&2
  exit 2
fi
mkdir -p "$output_dir/baseline/logs" "$output_dir/variant/logs"

run_arm() {
  local label=$1 tree=$2
  local arm="$output_dir/$label"
  local solution="$arm/solution_output.json"
  set +e
  (cd "$tree/student" && uv run python -m agent_swebench \
    --task-file "$task_file" --output "$solution" \
    --model-name "$model" --provider-url "$provider_url") \
    >"$arm/logs/agent.log" 2>"$arm/logs/error.log"
  local agent_rc=$?
  set -e
  if [[ -f "$solution" ]]; then
    set +e
    (cd "$tree/moulinette" && uv run moulinette_eval validate swebench \
      "$task_file" "$solution") >"$arm/logs/validation.log" 2>&1
    local validation_rc=$?
    set -e
    printf 'agent_exit=%s validation_exit=%s\n' "$agent_rc" "$validation_rc" >"$arm/exit_codes.txt"
  else
    printf 'agent_exit=%s validation=not_run_no_solution\n' "$agent_rc" >"$arm/exit_codes.txt"
    printf 'FAIL (agent did not produce solution_output.json)\n' >"$arm/logs/validation.log"
  fi
}

run_arm baseline "$baseline_tree"
run_arm variant "$variant_tree"
printf 'Paired run files: %s\n' "$output_dir"
printf 'Compare exact metrics with scripts/aggregate_benchmark.py; do not infer a result from exit codes alone.\n'