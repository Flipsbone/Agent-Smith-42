#!/usr/bin/env bash
set -euo pipefail

# Dry-run by default. This is deliberately separate from report generation and
# never overwrites an existing solution_output.json. Pass --execute explicitly
# only when ready to consume free-tier quota and run Docker validations.
ROOT=$(cd "$(dirname "$0")/.." && pwd)
execute=false
if [[ ${1:-} == "--execute" ]]; then
  execute=true
elif [[ $# -gt 0 ]]; then
  echo "Usage: bash scripts/rerun_missing_runs.sh [--execute]" >&2
  exit 2
fi

google_url="https://generativelanguage.googleapis.com/v1beta/openai"
ollama_url="http://127.0.0.1:35893/v1"

run_missing() {
  local model=$1 provider_url=$2 task_number=$3
  local task_file="$ROOT/tasks/${task_number}_swebench_task.json"
  local run_dir="$ROOT/benchmark_result/$model/${task_number}_task"
  local solution="$run_dir/solution_output.json"
  local validation="$run_dir/logs/validation.log"

  if [[ -f "$solution" ]]; then
    return
  fi
  mkdir -p "$run_dir/logs"
  local command="cd $ROOT/student && uv run python -m agent_swebench --task-file $task_file --output $solution --model-name $model --provider-url $provider_url"
  if [[ "$execute" == false ]]; then
    printf 'DRY RUN: %s\n' "$command"
    return
  fi

  # Keep the failed-attempt evidence before replacing the direct log names.
  local backup="$run_dir/logs/pre_rerun_$(date +%Y%m%d_%H%M%S)"
  local has_old_logs=false
  for old_log in agent.log error.log validation.log; do
    if [[ -f "$run_dir/logs/$old_log" ]]; then
      has_old_logs=true
    fi
  done
  if [[ "$has_old_logs" == true ]]; then
    mkdir -p "$backup"
    for old_log in agent.log error.log validation.log; do
      if [[ -f "$run_dir/logs/$old_log" ]]; then
        cp -p "$run_dir/logs/$old_log" "$backup/$old_log"
      fi
    done
    echo "Preserved previous logs in $backup"
  fi

  echo "Running missing pair: $model / task $task_number"
  if (cd "$ROOT/student" && uv run python -m agent_swebench \
      --task-file "$task_file" --output "$solution" \
      --model-name "$model" --provider-url "$provider_url") \
      >"$run_dir/logs/agent.log" 2>"$run_dir/logs/error.log"; then
    :
  else
    echo "Agent exited non-zero for $model / task $task_number; preserving logs." >&2
  fi
  if [[ -f "$solution" ]]; then
    if (cd "$ROOT/moulinette" && uv run moulinette_eval validate swebench \
        "$task_file" "$solution") >"$validation" 2>&1; then
      :
    else
      echo "Validation failed for $model / task $task_number; see validation.log." >&2
    fi
  else
    printf 'FAIL (agent did not produce solution_output.json)\n' >"$validation"
  fi
}

# Only pairs with missing solution JSON are eligible: Gemma 31B all tasks,
# local Qwen all tasks, and Gemma 26B tasks 4–7. Existing outputs are untouched.
for n in {1..7}; do
  run_missing "gemma-4-31b-it" "$google_url" "$n"
  run_missing "qwen2.5-coder:7b" "$ollama_url" "$n"
done
for n in {4..7}; do
  run_missing "gemma-4-26b-a4b-it" "$google_url" "$n"
done

if [[ "$execute" == true ]]; then
  # Validate existing outputs that lack validation logs, without rerunning agents.
  for model_dir in "$ROOT"/benchmark_result/*; do
    [[ -d "$model_dir" ]] || continue
    model=${model_dir##*/}
    for n in {1..7}; do
      solution="$model_dir/${n}_task/solution_output.json"
      validation="$model_dir/${n}_task/logs/validation.log"
      [[ -f "$solution" && ! -f "$validation" ]] || continue
      mkdir -p "$(dirname "$validation")"
      if (cd "$ROOT/moulinette" && uv run moulinette_eval validate swebench \
          "$ROOT/tasks/${n}_swebench_task.json" "$solution") >"$validation" 2>&1; then
        :
      else
        echo "Validation failed for $model / task $n; see validation.log." >&2
      fi
    done
  done
  echo "Reruns and missing validations completed. Rebuild with scripts/aggregate_benchmark.py, scripts/log_forensics.py, and scripts/render_benchmark_report.py."
else
  echo "No model or Docker commands were run. Review the dry-run commands above."
fi