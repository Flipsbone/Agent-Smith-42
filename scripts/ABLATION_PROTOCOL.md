# Ablation protocol [G]

No ablation run is represented as measured in this repository. Do not execute
the paired harness until the operator explicitly chooses to spend provider
quota and confirms the two isolated worktrees. It does not expose or log API
credentials.

## Shared design

- One paired baseline/variant run for the same model and same task; make one
  factor change only. Repeat the same task set across all arms if quota permits.
- Pin each worktree to the benchmark commit recorded in the report. Keep task
  JSON, Docker image, provider, temperature, limits, and key policy constant.
- Capture both `solution_output.json`, agent/error/validation logs; aggregate
  with `scripts/aggregate_benchmark.py`; append rows to the empty CSV template.
- A missing arm, provider error, changed Docker image, or task mismatch invalidates
  that pair. Do not impute missing outcomes.
- Harness invocation after preparing clean worktrees:
  `bash scripts/run_ablation.sh BASELINE_TREE VARIANT_TREE MODEL PROVIDER_URL TASK_FILE OUTPUT_DIR`

## Planned experiments (unrun; no before/after numbers)

| ID | Single factor / exact change | Hypothesis [G] | Suggested fixed panel | Confounds to record |
|---|---|---|---|---|
| A1 | Final-patch guard: add one prompt instruction requiring `patch_text.startswith("diff --git ")` before `final_answer(patch_text)`; if false, call `get_patch()` once and verify again. No other prompt changes. | May reduce false-positive success and “not a git patch” rejections. | Same three tasks spanning different repositories; strongest observed eligible hosted model. | A model can still produce malformed diffs; this tests prompt compliance, not patch correctness. |
| A2 | Observation truncation: variant limits each tool observation to 10,000 characters, preserving the prefix and an explicit `[truncated]` marker; baseline uses current MCP output behavior. | Lower history growth may cut input-token pressure and time, at possible loss of relevant context. | Same tasks/model as A1. | Different useful context may be truncated; keep truncation implementation identical across tools. |
| A3 | HTTP 429 rotation: variant changes only the retry policy so an HTTP 429 rotates to the next key immediately rather than retrying the same key first; same provider, model, key pool, and backoff budget. | May avoid wasting retries against an exhausted free-tier key; does not remove provider-wide quotas. | Same model and task panel, with at least two valid keys already configured for that provider. | Key pool order, shared provider quotas, and time-of-day can dominate; record status lines and retry counts. |
| A4 | Tool-menu ablation: remove exactly `find_references` and `search_function_or_class_definition_in_code` from the generated tools document and do not register those two wrappers; leave every other tool and prompt instruction untouched. | A narrower menu may reduce tool-selection overhead and repeated broad searches. | Same tasks/model as A1. | Tool usefulness differs by task; any wrapper/document mismatch invalidates the run. |
| A5 | Artifact-retention control: variant writes solution and validation outputs to a temporary staging path, verifies both exist, then atomically renames them into the result tree; agent prompt/model config unchanged. | May eliminate missing solution/validation artifacts without changing solving behavior. | Same fixed task/model panel; compare complete artifact sets, not just model pass rate. | Requires separating runner/persistence changes from agent code; a run can still fail before producing output. |
| A6 | Test-feedback discipline: add one prompt instruction to read the first failing test summary, make one targeted production-code edit, then rerun the same official run_tests tool before submission; do not alter tests. | May reduce wrong-fix submissions that reach moulinette with FAIL_TO_PASS failures. | Same tasks/model as A1 with comparable baseline traces. | Test-suite duration and baseline/pre-existing failures; preserve full summaries. |

These are designs, not claims that a factor is currently active or that it
improves results. The present code may need a small, isolated feature flag for
each variant before this harness can make a controlled comparison.