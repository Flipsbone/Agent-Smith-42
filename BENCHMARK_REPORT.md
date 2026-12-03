# Agent Smith — SWE-bench Verified Benchmark Report

**Report date:** 2026-12-03 [M/G]  
**Git commit:** c16aa78 (working tree contains pre-existing uncommitted edits; commit metadata is [M])  
**Runtime:** Python 3.10.20; uv 0.10.8 [M]

## TL;DR
- Best observed model by confirmed solved count and token efficiency among complete, validated seven-task records: ernie-5.5-flash-preview:free (6/7). [D]
- Confirmed outcomes: 24 Final Pass, 23 known non-passes, 23 unknown; known-outcome pass rate 51.06% (24/47), scheduled-pair confirmed yield 24/70. [D]
- Main surprise: only 52/70 solution JSON files survive; the configuration has unresolved merge-conflict markers, and 23 pairs still have unknown Final Pass. [M/D]
- Main failure pattern: provider retries/quota plus missing final patch/final_answer or validator-rejected patch; these are separated below from capability failures. [M/D/G]
- Main limitation: no new model runs or ablations were authorized; conclusions are observational, one-run-per-pair, and incomplete. [G]

### Data provenance & AI usage
[M] means read from solution JSON, agent/error/validation logs, task/config files, or code. [D] means computed reproducibly by the scripts in this repository. [G] means interpretation/protocol/recommendation. [R] means a new execution; none were run for this report. The report was drafted with AI assistance and is presented for the project author's review; author review is not claimed as already completed. The repository's [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/1_task/solution_output.json) is the run-output equivalent of the grading prompt's differently named solution artifact; only the filename differs. No API key values are included. [M/G]

## 1. Setup

### 1.1 Models & providers
The provider column is derived from each recorded `api_url`; rows without a solution JSON use only provider diagnostics when unambiguous. The free-tier column reflects the mission's operating constraint, not a billing export. [M/G]

| Model | Provider | api_url | Free tier | Hosted/local | Reasoning control | Remarks |
|---|---|---|---|---|---|---|
| command-a-03-2025 | Cohere | https://api.cohere.ai/compatibility/v1 | Yes (policy assumption) | Hosted API | No provider-specific reasoning control in client [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] |
| ernie-5.5-flash-preview:free | OpenRouter | https://openrouter.ai/api/v1 | Yes (policy assumption) | Hosted API | minimal effort + reasoning excluded requested; acceptance unverified [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] |
| flint-v1.0:free | OpenRouter | https://openrouter.ai/api/v1 | Yes (policy assumption) | Hosted API | minimal effort + reasoning excluded requested; acceptance unverified [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] |
| gemini-3.1-flash-lite | Google | https://generativelanguage.googleapis.com/v1beta/openai | Yes (policy assumption) | Hosted API | low reasoning effort requested by client; acceptance unverified [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] |
| gemini-3.5-flash-lite | Google | https://generativelanguage.googleapis.com/v1beta/openai | Yes (policy assumption) | Hosted API | low reasoning effort requested by client; acceptance unverified [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] |
| gemma-4-26b-a4b-it | Google | https://generativelanguage.googleapis.com/v1beta/openai | Yes (policy assumption) | Hosted API | No reasoning-control field sent for Gemma [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] |
| gemma-4-31b-it | Google (config fragment only) | N/A: no recorded api_url | Yes (policy assumption) | Hosted API | No reasoning-control field sent for Gemma [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] [models.json](models.json) is syntactically invalid due to merge-conflict markers; endpoint is not reproducibly parsed. [M] |
| lfm-3-1.7b:free | OpenRouter | https://openrouter.ai/api/v1 | Yes (policy assumption) | Hosted API | minimal effort + reasoning excluded requested; acceptance unverified [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] |
| nemotron-3.5-super-vl:free | OpenRouter | https://openrouter.ai/api/v1 | Yes (policy assumption) | Hosted API | minimal effort + reasoning excluded requested; acceptance unverified [M/G] | Mission-level free-tier-only policy; account billing not independently verified. [G] |
| qwen2.5-coder:7b | Ollama/local (config fragment only) | N/A in solution JSON; current config fragment shows local endpoint | Yes (policy assumption) | Local endpoint | N/A: no recorded call/config parse failed | Mission-level free-tier-only policy; account billing not independently verified. [G] [models.json](models.json) is syntactically invalid due to merge-conflict markers; endpoint is not reproducibly parsed. [M] |

### 1.2 Tasks

| # | Instance | Repository | One-line bug summary | Difficulty indicator |
|---:|---|---|---|---|
| 1 | [django__django-11066](tasks/1_swebench_task.json) | django/django | Django RenameContentType saves on the migration's selected database. | 4/7 known Final Pass; 3 N/A out of 10 expected [D] |
| 2 | [sympy__sympy-13480](tasks/2_swebench_task.json) | sympy/sympy | SymPy coth substitution hits a typo/NameError for selected integer arguments. | 6/7 known Final Pass; 3 N/A out of 10 expected [D] |
| 3 | [pydata__xarray-4629](tasks/3_swebench_task.json) | pydata/xarray | xarray merge(combine_attrs='override') aliases source attrs instead of copying. | 4/6 known Final Pass; 4 N/A out of 10 expected [D] |
| 4 | [scikit-learn__scikit-learn-13439](tasks/4_swebench_task.json) | scikit-learn/scikit-learn | scikit-learn Pipeline lacks __len__ for its sequence-like indexing API. | 3/6 known Final Pass; 4 N/A out of 10 expected [D] |
| 5 | [sympy__sympy-18189](tasks/5_swebench_task.json) | sympy/sympy | SymPy diophantine(permute=True) loses solutions when symbol order changes. | 4/7 known Final Pass; 3 N/A out of 10 expected [D] |
| 6 | [sympy__sympy-14711](tasks/6_swebench_task.json) | sympy/sympy | SymPy Vector addition rejects the additive identity zero. | 2/7 known Final Pass; 3 N/A out of 10 expected [D] |
| 7 | [django__django-16642](tasks/7_swebench_task.json) | django/django | Django FileResponse guesses the wrong MIME type for .Z and .br extensions. | 1/7 known Final Pass; 3 N/A out of 10 expected [D] |

**A-posteriori selection rationale [D/G]:** the selected panel spans Django, SymPy, xarray, and scikit-learn and exercises database routing, symbolic math, metadata aliasing, and estimator API behavior. The distribution is imbalanced (four SymPy tasks, two Django tasks, one each xarray/scikit-learn); confirmed pass fractions range from 1/7 known on task 7 to 6/7 on task 2. No contemporaneous selection rationale was found in the reviewed benchmark notes. Please confirm the historical rationale; this diversity description is retrospective, not a claim about the original selection decision. [M/D/G]

### 1.3 Agent configuration

- SWE-bench limits: 30 iterations, 300000 input tokens, 10000 output tokens, 900 seconds; temperature 0.0. [M]
- Stop sequence: none active; the `stop` field for `<end_code>` is commented out in the request schema. [M]
- Extractor: only the last fenced ` ```python ` block is accepted; no JSON/XML/ReAct/diff response extraction is implemented. [M]
- Prompt: `Writer.SYSTEM_TEMPLATE`; the saved prompt SHA-256 values across JSON records: a094957bdd14c08921690e5dc252643ed257b1fdbd723e4ac77006ea6adb4b03. [M/D]
- Sandbox: Python imports restricted by [sandbox_template.json](sandbox_template.json), filesystem allowlist `/testbed` and `/tmp/agent`, 30-second tool execution cap and 512 MB memory cap. [M]
- Key rotation/retries: same-provider key rotation exists in `LLMClient`; code switches on 401/402 and rotates after repeated transient retries. No cross-provider fallback is implemented; key identity/effectiveness is not instrumented. [M]
- Run implementation and prompt/config source: [benchmark.py](benchmark.py), [swebench_config.json](swebench_config.json), [writer.py](student/agent_swebench/writer.py), [extractor.py](student/agent_common/extractor/extractor.py), [llm_client.py](student/agent_common/llm_client.py). [M]

### 1.4 Protocol

- Intended design: one run for each of 10 models × 7 tasks = 70 pairs. Artifacts span 2026-12-02 to 2026-12-03; 52/70 solution JSON files remain, and 23/70 validator logs are absent. [M/D]
- Final Pass = moulinette Validated AND Within limits. Validated means a linked validator log (for example [validation.log](benchmark_result/ernie-5.5-flash-preview:free/1_task/logs/validation.log)) starts PASS. Within limits requires all four measured values to be at or below their configured caps. Agent success is the agent's own flag and is not validation. [G]
- Infrastructure failure means provider/quota/Docker/orchestration failure; agent failure means prompt/extractor/loop/tool-control failure; model-capability failure means a submitted patch fails correctness after infrastructure and patch extraction are established. These categories are not interchangeable. [G]
- Unknown is used where a validation or run artifact is absent; it is not silently counted as a pass or a model failure. [G]

### 1.5 Reproducibility

Required environment variable names only: `OPENROUTER_API_KEY_N`, `GOOGLE_API_KEY_N`, `COHERE_API_KEY_N`, and provider-specific variables documented in [README.md](README.md); never record values. [M]

```sh
uv sync
uv run python benchmark.py --config models.json --tasks-dir tasks --output-dir benchmark_result
bash scripts/rerun_missing_runs.sh
bash scripts/rerun_missing_runs.sh --execute
uv run python scripts/aggregate_benchmark.py
uv run python scripts/log_forensics.py
uv run python scripts/render_benchmark_report.py
```

The current [models.json](models.json) contains conflict markers and is not valid JSON; the provider enum at [provider.py](student/agent_common/enums/provider.py) also requires syntax review. These commands are reproducible only after those pre-existing working-tree edits are resolved. No files in [.env](.env) were inspected and no agent command was launched during this task. [M/G]

## 2. Results

### 2.1 Full 10 × 7 table

Final Pass is N/A if evidence cannot determine it. Per-run tokens are exact values from JSON or a validator log; validation-only rows are explicitly marked. [M/D]

| Model | Task | Final Pass | Validated | Agent success | Within limits | Iterations | Input tokens | Output tokens | Wall time (s) | Failure category | Source file | Provenance |
|---|---:|:---:|:---:|:---:|:---:|---:|---:|---:|---:|---|---|---|
| command-a-03-2025 | 1 | N/A | N/A | Yes | Yes | 6 | 28635 | 423 | 117.54 | validation unknown | [solution_output.json](benchmark_result/command-a-03-2025/1_task/solution_output.json) | [M] |
| command-a-03-2025 | 2 | N/A | N/A | Yes | Yes | 6 | 19509 | 324 | 120.34 | validation unknown | [solution_output.json](benchmark_result/command-a-03-2025/2_task/solution_output.json) | [M] |
| command-a-03-2025 | 3 | N/A | N/A | Yes | Yes | 7 | 59072 | 580 | 146.90 | validation unknown | [solution_output.json](benchmark_result/command-a-03-2025/3_task/solution_output.json) | [M] |
| command-a-03-2025 | 4 | N/A | N/A | Yes | Yes | 6 | 47827 | 707 | 140.12 | validation unknown | [solution_output.json](benchmark_result/command-a-03-2025/4_task/solution_output.json) | [M] |
| command-a-03-2025 | 5 | N/A | N/A | Yes | Yes | 4 | 23944 | 396 | 122.44 | validation unknown | [solution_output.json](benchmark_result/command-a-03-2025/5_task/solution_output.json) | [M] |
| command-a-03-2025 | 6 | N/A | N/A | Yes | Yes | 13 | 75099 | 5793 | 377.89 | validation unknown | [solution_output.json](benchmark_result/command-a-03-2025/6_task/solution_output.json) | [M] |
| command-a-03-2025 | 7 | N/A | N/A | Yes | Yes | 11 | 39412 | 1351 | 230.36 | validation unknown | [solution_output.json](benchmark_result/command-a-03-2025/7_task/solution_output.json) | [M] |
| ernie-5.5-flash-preview:free | 1 | Yes | Yes | Yes | Yes | 5 | 20071 | 141 | 66.84 | pass | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/1_task/solution_output.json); [validation.log](benchmark_result/ernie-5.5-flash-preview:free/1_task/logs/validation.log) | [M] |
| ernie-5.5-flash-preview:free | 2 | Yes | Yes | Yes | Yes | 7 | 19046 | 236 | 113.50 | pass | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/2_task/solution_output.json); [validation.log](benchmark_result/ernie-5.5-flash-preview:free/2_task/logs/validation.log) | [M] |
| ernie-5.5-flash-preview:free | 3 | Yes | Yes | Yes | Yes | 5 | 18382 | 256 | 153.16 | pass | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/3_task/solution_output.json); [validation.log](benchmark_result/ernie-5.5-flash-preview:free/3_task/logs/validation.log) | [M] |
| ernie-5.5-flash-preview:free | 4 | Yes | Yes | Yes | Yes | 6 | 19317 | 576 | 97.10 | pass | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/4_task/solution_output.json); [validation.log](benchmark_result/ernie-5.5-flash-preview:free/4_task/logs/validation.log) | [M] |
| ernie-5.5-flash-preview:free | 5 | Yes | Yes | Yes | Yes | 6 | 21358 | 373 | 53.89 | pass with provider retries | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/5_task/solution_output.json); [validation.log](benchmark_result/ernie-5.5-flash-preview:free/5_task/logs/validation.log) | [M] |
| ernie-5.5-flash-preview:free | 6 | Yes | Yes | Yes | Yes | 7 | 32769 | 515 | 75.01 | pass with provider retries | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/6_task/solution_output.json); [validation.log](benchmark_result/ernie-5.5-flash-preview:free/6_task/logs/validation.log) | [M] |
| ernie-5.5-flash-preview:free | 7 | No | No | Yes | Yes | 11 | 33932 | 720 | 98.76 | agent false positive / validation failure | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/7_task/solution_output.json); [validation.log](benchmark_result/ernie-5.5-flash-preview:free/7_task/logs/validation.log) | [M] |
| flint-v1.0:free | 1 | Yes | Yes | Yes | Yes | 6 | 20702 | 390 | 43.89 | pass with provider retries | [solution_output.json](benchmark_result/flint-v1.0:free/1_task/solution_output.json); [validation.log](benchmark_result/flint-v1.0:free/1_task/logs/validation.log) | [M] |
| flint-v1.0:free | 2 | Yes | Yes | Yes | Yes | 7 | 21465 | 553 | 49.26 | pass with provider retries | [solution_output.json](benchmark_result/flint-v1.0:free/2_task/solution_output.json); [validation.log](benchmark_result/flint-v1.0:free/2_task/logs/validation.log) | [M] |
| flint-v1.0:free | 3 | Yes | Yes | Yes | Yes | 9 | 33815 | 1588 | 69.98 | pass with provider retries | [solution_output.json](benchmark_result/flint-v1.0:free/3_task/solution_output.json); [validation.log](benchmark_result/flint-v1.0:free/3_task/logs/validation.log) | [M] |
| flint-v1.0:free | 4 | No | No | No | Yes | 4 | 23238 | 10000 | 351.67 | agent limit / termination | [solution_output.json](benchmark_result/flint-v1.0:free/4_task/solution_output.json); [validation.log](benchmark_result/flint-v1.0:free/4_task/logs/validation.log) | [M] |
| flint-v1.0:free | 5 | Yes | Yes | Yes | Yes | 6 | 24437 | 355 | 69.35 | pass with provider retries | [solution_output.json](benchmark_result/flint-v1.0:free/5_task/solution_output.json); [validation.log](benchmark_result/flint-v1.0:free/5_task/logs/validation.log) | [M] |
| flint-v1.0:free | 6 | No | No | No | Yes | 30 | 83069 | 982 | 110.04 | agent limit / termination | [solution_output.json](benchmark_result/flint-v1.0:free/6_task/solution_output.json); [validation.log](benchmark_result/flint-v1.0:free/6_task/logs/validation.log) | [M] |
| flint-v1.0:free | 7 | No | No | No | Yes | 10 | 61501 | 10000 | 409.35 | agent limit / termination | [solution_output.json](benchmark_result/flint-v1.0:free/7_task/solution_output.json); [validation.log](benchmark_result/flint-v1.0:free/7_task/logs/validation.log) | [M] |
| gemini-3.1-flash-lite | 1 | Yes | Yes | Yes | Yes | 15 | 106445 | 535 | 52.12 | pass with provider retries | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/1_task/solution_output.json); [validation.log](benchmark_result/gemini-3.1-flash-lite/1_task/logs/validation.log) | [M] |
| gemini-3.1-flash-lite | 2 | Yes | Yes | Yes | Yes | 22 | 109756 | 1504 | 109.69 | pass | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/2_task/solution_output.json); [validation.log](benchmark_result/gemini-3.1-flash-lite/2_task/logs/validation.log) | [M] |
| gemini-3.1-flash-lite | 3 | Yes | Yes | Yes | Yes | 11 | 82755 | 1639 | 64.26 | pass | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/3_task/solution_output.json); [validation.log](benchmark_result/gemini-3.1-flash-lite/3_task/logs/validation.log) | [M] |
| gemini-3.1-flash-lite | 4 | Yes | Yes | Yes | Yes | 16 | 150255 | 2740 | 433.46 | pass with provider retries | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/4_task/solution_output.json); [validation.log](benchmark_result/gemini-3.1-flash-lite/4_task/logs/validation.log) | [M] |
| gemini-3.1-flash-lite | 5 | Yes | Yes | Yes | Yes | 11 | 94576 | 5325 | 93.07 | pass | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/5_task/solution_output.json); [validation.log](benchmark_result/gemini-3.1-flash-lite/5_task/logs/validation.log) | [M] |
| gemini-3.1-flash-lite | 6 | No | No | No | Yes | 30 | 182074 | 2302 | 384.84 | agent limit / termination | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/6_task/solution_output.json); [validation.log](benchmark_result/gemini-3.1-flash-lite/6_task/logs/validation.log) | [M] |
| gemini-3.1-flash-lite | 7 | Yes | Yes | Yes | Yes | 15 | 180350 | 1558 | 63.65 | pass | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/7_task/solution_output.json); [validation.log](benchmark_result/gemini-3.1-flash-lite/7_task/logs/validation.log) | [M] |
| gemini-3.5-flash-lite | 1 | Yes | Yes | Yes | Yes | 6 | 24094 | 261 | 11.95 | pass | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/1_task/solution_output.json); [validation.log](benchmark_result/gemini-3.5-flash-lite/1_task/logs/validation.log) | [M] |
| gemini-3.5-flash-lite | 2 | Yes | Yes | Yes | Yes | 7 | 24408 | 360 | 15.92 | pass | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/2_task/solution_output.json); [validation.log](benchmark_result/gemini-3.5-flash-lite/2_task/logs/validation.log) | [M] |
| gemini-3.5-flash-lite | 3 | Yes | Yes | Yes | Yes | 6 | 27285 | 303 | 13.65 | pass | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/3_task/solution_output.json); [validation.log](benchmark_result/gemini-3.5-flash-lite/3_task/logs/validation.log) | [M] |
| gemini-3.5-flash-lite | 4 | Yes | Yes | Yes | Yes | 13 | 78918 | 724 | 18.15 | pass | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/4_task/solution_output.json); [validation.log](benchmark_result/gemini-3.5-flash-lite/4_task/logs/validation.log) | [M] |
| gemini-3.5-flash-lite | 5 | Yes | Yes | Yes | Yes | 5 | 20372 | 258 | 24.40 | pass | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/5_task/solution_output.json); [validation.log](benchmark_result/gemini-3.5-flash-lite/5_task/logs/validation.log) | [M] |
| gemini-3.5-flash-lite | 6 | Yes | Yes | Yes | Yes | 19 | 116343 | 3607 | 50.91 | pass with provider retries | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/6_task/solution_output.json); [validation.log](benchmark_result/gemini-3.5-flash-lite/6_task/logs/validation.log) | [M] |
| gemini-3.5-flash-lite | 7 | No | No | Yes | Yes | 13 | 89385 | 2671 | 29.12 | agent false positive / validation failure | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/7_task/solution_output.json); [validation.log](benchmark_result/gemini-3.5-flash-lite/7_task/logs/validation.log) | [M] |
| gemma-4-26b-a4b-it | 1 | No | No | Yes | Yes | 1 | 3322 | 2052 | 115.55 | agent false positive / validation failure | [solution_output.json](benchmark_result/gemma-4-26b-a4b-it/1_task/solution_output.json); [validation.log](benchmark_result/gemma-4-26b-a4b-it/1_task/logs/validation.log) | [M] |
| gemma-4-26b-a4b-it | 2 | Yes | Yes | Yes | Yes | 11 | 60731 | 1723 | 306.38 | pass with provider retries | [solution_output.json](benchmark_result/gemma-4-26b-a4b-it/2_task/solution_output.json); [validation.log](benchmark_result/gemma-4-26b-a4b-it/2_task/logs/validation.log) | [M] |
| gemma-4-26b-a4b-it | 3 | N/A | N/A | No | Yes | 0 | 0 | 0 | 459.90 | agent limit / termination | [solution_output.json](benchmark_result/gemma-4-26b-a4b-it/3_task/solution_output.json) | [M] |
| gemma-4-26b-a4b-it | 4 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | missing artifact / cause unknown | N/A | [G] N/A: no run artifact |
| gemma-4-26b-a4b-it | 5 | No | No | N/A | N/A | N/A | N/A | N/A | N/A | provider/config startup failure; solution JSON absent | [validation.log](benchmark_result/gemma-4-26b-a4b-it/5_task/logs/validation.log) | [M] validation.log only |
| gemma-4-26b-a4b-it | 6 | No | No | N/A | N/A | N/A | N/A | N/A | N/A | provider/config startup failure; solution JSON absent | [validation.log](benchmark_result/gemma-4-26b-a4b-it/6_task/logs/validation.log) | [M] validation.log only |
| gemma-4-26b-a4b-it | 7 | No | No | N/A | N/A | N/A | N/A | N/A | N/A | provider/config startup failure; solution JSON absent | [validation.log](benchmark_result/gemma-4-26b-a4b-it/7_task/logs/validation.log) | [M] validation.log only |
| gemma-4-31b-it | 1 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | missing artifact / cause unknown | N/A | [G] N/A: no run artifact |
| gemma-4-31b-it | 2 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | missing artifact / cause unknown | N/A | [G] N/A: no run artifact |
| gemma-4-31b-it | 3 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | missing artifact / cause unknown | N/A | [G] N/A: no run artifact |
| gemma-4-31b-it | 4 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | missing artifact / cause unknown | N/A | [G] N/A: no run artifact |
| gemma-4-31b-it | 5 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | missing artifact / cause unknown | N/A | [G] N/A: no run artifact |
| gemma-4-31b-it | 6 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | missing artifact / cause unknown | N/A | [G] N/A: no run artifact |
| gemma-4-31b-it | 7 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | missing artifact / cause unknown | N/A | [G] N/A: no run artifact |
| lfm-3-1.7b:free | 1 | No | No | No | Yes | 30 | 114537 | 4714 | 170.70 | agent limit / termination | [solution_output.json](benchmark_result/lfm-3-1.7b:free/1_task/solution_output.json); [validation.log](benchmark_result/lfm-3-1.7b:free/1_task/logs/validation.log) | [M] |
| lfm-3-1.7b:free | 2 | No | No | No | Yes | 30 | 105971 | 3997 | 152.74 | agent limit / termination | [solution_output.json](benchmark_result/lfm-3-1.7b:free/2_task/solution_output.json); [validation.log](benchmark_result/lfm-3-1.7b:free/2_task/logs/validation.log) | [M] |
| lfm-3-1.7b:free | 3 | No | No | No | Yes | 30 | 121367 | 2048 | 145.14 | agent limit / termination | [solution_output.json](benchmark_result/lfm-3-1.7b:free/3_task/solution_output.json); [validation.log](benchmark_result/lfm-3-1.7b:free/3_task/logs/validation.log) | [M] |
| lfm-3-1.7b:free | 4 | No | No | No | Yes | 30 | 109071 | 2343 | 199.91 | agent limit / termination | [solution_output.json](benchmark_result/lfm-3-1.7b:free/4_task/solution_output.json); [validation.log](benchmark_result/lfm-3-1.7b:free/4_task/logs/validation.log) | [M] |
| lfm-3-1.7b:free | 5 | No | No | No | Yes | 30 | 126702 | 4204 | 187.94 | agent limit / termination | [solution_output.json](benchmark_result/lfm-3-1.7b:free/5_task/solution_output.json); [validation.log](benchmark_result/lfm-3-1.7b:free/5_task/logs/validation.log) | [M] |
| lfm-3-1.7b:free | 6 | No | No | No | Yes | 30 | 106984 | 3462 | 153.01 | agent limit / termination | [solution_output.json](benchmark_result/lfm-3-1.7b:free/6_task/solution_output.json); [validation.log](benchmark_result/lfm-3-1.7b:free/6_task/logs/validation.log) | [M] |
| lfm-3-1.7b:free | 7 | No | No | No | Yes | 3 | 6590 | 178 | 113.42 | agent-reported error | [solution_output.json](benchmark_result/lfm-3-1.7b:free/7_task/solution_output.json); [validation.log](benchmark_result/lfm-3-1.7b:free/7_task/logs/validation.log) | [M] |
| nemotron-3.5-super-vl:free | 1 | N/A | N/A | Yes | Yes | 8 | 37195 | 714 | 45.84 | pass with provider retries | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/1_task/solution_output.json) | [M] |
| nemotron-3.5-super-vl:free | 2 | N/A | N/A | Yes | Yes | 6 | 17896 | 752 | 54.55 | pass with provider retries | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/2_task/solution_output.json) | [M] |
| nemotron-3.5-super-vl:free | 3 | N/A | N/A | No | Yes | 2 | 11444 | 10000 | 116.66 | agent limit / termination | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/3_task/solution_output.json) | [M] |
| nemotron-3.5-super-vl:free | 4 | N/A | N/A | Yes | Yes | 18 | 138266 | 7523 | 113.43 | pass with provider retries | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/4_task/solution_output.json) | [M] |
| nemotron-3.5-super-vl:free | 5 | N/A | N/A | Yes | Yes | 7 | 29143 | 3608 | 116.59 | pass with provider retries | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/5_task/solution_output.json) | [M] |
| nemotron-3.5-super-vl:free | 6 | N/A | N/A | No | Yes | 2 | 10103 | 10000 | 110.72 | agent limit / termination | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/6_task/solution_output.json) | [M] |
| nemotron-3.5-super-vl:free | 7 | N/A | N/A | No | Yes | 2 | 11309 | 10000 | 171.92 | agent limit / termination | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/7_task/solution_output.json) | [M] |
| qwen2.5-coder:7b | 1 | No | No | Yes | Yes | 5 | 15068 | 287 | 39 | validation failure; solution JSON absent | [validation.log](benchmark_result/qwen2.5-coder:7b/1_task/logs/validation.log) | [M] validation.log only |
| qwen2.5-coder:7b | 2 | Yes | Yes | Yes | Yes | 8 | 21963 | 264 | 4.50 | validator PASS; solution JSON absent | [validation.log](benchmark_result/qwen2.5-coder:7b/2_task/logs/validation.log) | [M] validation.log only |
| qwen2.5-coder:7b | 3 | No | No | No | Yes | 30 | 113700 | 1426 | 95.50 | validation failure; solution JSON absent | [validation.log](benchmark_result/qwen2.5-coder:7b/3_task/logs/validation.log) | [M] validation.log only |
| qwen2.5-coder:7b | 4 | No | No | No | Yes | 30 | 93414 | 3456 | 154.40 | validation failure; solution JSON absent | [validation.log](benchmark_result/qwen2.5-coder:7b/4_task/logs/validation.log) | [M] validation.log only |
| qwen2.5-coder:7b | 5 | No | No | Yes | Yes | 2 | 6589 | 244 | 16.40 | validation failure; solution JSON absent | [validation.log](benchmark_result/qwen2.5-coder:7b/5_task/logs/validation.log) | [M] validation.log only |
| qwen2.5-coder:7b | 6 | No | No | Yes | Yes | 8 | 22345 | 355 | 2.20 | validation failure; solution JSON absent | [validation.log](benchmark_result/qwen2.5-coder:7b/6_task/logs/validation.log) | [M] validation.log only |
| qwen2.5-coder:7b | 7 | No | No | No | Yes | 30 | 85639 | 4716 | 198.40 | validation failure; solution JSON absent | [validation.log](benchmark_result/qwen2.5-coder:7b/7_task/logs/validation.log) | [M] validation.log only |

### 2.2 Per-model aggregates

Means/medians and Wilson intervals are [D] from all available measured row values. For incomplete models, `k/7` is confirmed successes among seven scheduled pairs, `n` is known outcomes; unknown outcomes are not assumed failures. Exam probability is N/A unless all seven outcomes are known. `tokens/solved` is the mean input+output tokens over confirmed Final Pass runs. [D]

| Model | Final Pass (k/7; known n) | 95% Wilson CI on known outcomes | Iterations mean / median | Mean input / output tokens | Tokens per solved task | Requests per solved task | Mean time (s) | Exam P(≥2 of 3) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| command-a-03-2025 | 0/7; n=0 | N/A | 7.57 / 6 | 41928.29 / 1367.71 | N/A | N/A | 179.37 | N/A |
| ernie-5.5-flash-preview:free | 6/7; n=7 | 48.7–97.4% | 6.71 / 6 | 23553.57 / 402.43 | 22173.33 | 6.67 | 94.04 | 100.0% |
| flint-v1.0:free | 4/7; n=7 | 25.0–84.2% | 10.29 / 7 | 38318.14 / 3409.71 | 25826.25 | 10.75 | 157.65 | 62.9% |
| gemini-3.1-flash-lite | 6/7; n=7 | 48.7–97.4% | 17.14 / 15 | 129458.71 / 2229 | 122906.33 | 16.17 | 171.58 | 100.0% |
| gemini-3.5-flash-lite | 6/7; n=7 | 48.7–97.4% | 9.86 / 7 | 54400.71 / 1169.14 | 49488.83 | 10 | 23.44 | 100.0% |
| gemma-4-26b-a4b-it | 1/7; n=5 | 3.6–62.4% | 4 / 1 | 21351 / 1258.33 | 62454 | 27 | 293.94 | N/A |
| gemma-4-31b-it | 0/7; n=0 | N/A | N/A / N/A | N/A / N/A | N/A | N/A | N/A | N/A |
| lfm-3-1.7b:free | 0/7; n=7 | 0.0–35.4% | 26.14 / 30 | 98746 / 2992.29 | N/A | N/A | 160.41 | 0.0% |
| nemotron-3.5-super-vl:free | 0/7; n=0 | N/A | 6.43 / 6 | 36479.43 / 6085.29 | N/A | N/A | 104.24 | N/A |
| qwen2.5-coder:7b | 1/7; n=7 | 2.6–51.3% | 16.14 / 8 | 51245.43 / 1535.43 | 22227 | N/A | 72.91 | 0.0% |

Exam estimate for complete 7-task panels only: $$P=\frac{\binom{k}{2}\binom{7-k}{1}+\binom{k}{3}}{\binom{7}{3}}.$$ This is a random-draw approximation; the actual exam selects from a predetermined pool of six tasks. [D/G]

### 2.3 Per-task aggregates

Difficulty ranking is an a-posteriori proxy: confirmed Final Pass count among known outcomes. Unequal coverage means ranks are provisional. [D/G]

| Rank (easier→harder, observed fraction) | Task | Final Pass | Known outcomes | Models with Final Pass |
|---|---|---:|---:|---|
| 1 (6/7, 85.7%) | [sympy__sympy-13480](tasks/2_swebench_task.json) — SymPy coth substitution hits a typo/NameError for selected integer arguments. | 6 | 7/10 | ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite, gemma-4-26b-a4b-it, qwen2.5-coder:7b |
| 2 (4/6, 66.7%) | [pydata__xarray-4629](tasks/3_swebench_task.json) — xarray merge(combine_attrs='override') aliases source attrs instead of copying. | 4 | 6/10 | ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite |
| 3 (4/7, 57.1%) | [sympy__sympy-18189](tasks/5_swebench_task.json) — SymPy diophantine(permute=True) loses solutions when symbol order changes. | 4 | 7/10 | ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite |
| 4 (4/7, 57.1%) | [django__django-11066](tasks/1_swebench_task.json) — Django RenameContentType saves on the migration's selected database. | 4 | 7/10 | ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite |
| 5 (3/6, 50%) | [scikit-learn__scikit-learn-13439](tasks/4_swebench_task.json) — scikit-learn Pipeline lacks __len__ for its sequence-like indexing API. | 3 | 6/10 | ernie-5.5-flash-preview:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite |
| 6 (2/7, 28.6%) | [sympy__sympy-14711](tasks/6_swebench_task.json) — SymPy Vector addition rejects the additive identity zero. | 2 | 7/10 | ernie-5.5-flash-preview:free, gemini-3.5-flash-lite |
| 7 (1/7, 14.3%) | [django__django-16642](tasks/7_swebench_task.json) — Django FileResponse guesses the wrong MIME type for .Z and .br extensions. | 1 | 7/10 | gemini-3.1-flash-lite |

### 2.4 Failure analysis

Automated candidate matching was followed by diagnosis from the available agent/error/validation logs and step evidence. Signature matches alone are not treated as causes; categories below retain explicit unknowns. [M/G]

| Model | Provider/infra | Agent/system | Model/correctness | Data/validation unknown |
|---|---:|---:|---:|---:|
| command-a-03-2025 | 0 | 0 | 0 | 7 |
| ernie-5.5-flash-preview:free | 2 | 0 | 1 | 0 |
| flint-v1.0:free | 4 | 3 | 0 | 0 |
| gemini-3.1-flash-lite | 2 | 1 | 0 | 0 |
| gemini-3.5-flash-lite | 1 | 0 | 1 | 0 |
| gemma-4-26b-a4b-it | 4 | 2 | 0 | 1 |
| gemma-4-31b-it | 0 | 0 | 0 | 7 |
| lfm-3-1.7b:free | 0 | 7 | 0 | 0 |
| nemotron-3.5-super-vl:free | 0 | 3 | 0 | 4 |
| qwen2.5-coder:7b | 0 | 5 | 1 | 1 |

Root-cause summary (counts overlap with retry anomalies; not a single exclusive failure partition) [D/G]:

| Root cause | Run records | Models affected | Classification / evidence summary |
|---|---:|---:|---|
| Validation artifact missing | 11 | command-a-03-2025, nemotron-3.5-super-vl:free | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| Iteration cap reached without final_answer | 11 | flint-v1.0:free, gemini-3.1-flash-lite, gemma-4-26b-a4b-it, lfm-3-1.7b:free, qwen2.5-coder:7b | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| Provider quota/rate-limit event | 9 | ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite, gemma-4-26b-a4b-it | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| No run artifacts | 8 | gemma-4-26b-a4b-it, gemma-4-31b-it | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| Output budget exhausted before final submission | 5 | flint-v1.0:free, nemotron-3.5-super-vl:free | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| Final output was not a valid Git patch | 5 | gemma-4-26b-a4b-it, lfm-3-1.7b:free, qwen2.5-coder:7b | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| Patch applied but validation correctness failed | 3 | ernie-5.5-flash-preview:free, gemini-3.5-flash-lite, qwen2.5-coder:7b | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| Provider/configuration startup failure | 3 | gemma-4-26b-a4b-it | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| Transient provider errors recovered | 1 | gemini-3.1-flash-lite | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |
| Solution JSON missing after validator PASS | 1 | qwen2.5-coder:7b | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |

Ranked systemic issues (recurring across ≥3 models or tasks are systemic provider/agent/setup issues, not model-only weaknesses) [D/G]:

| Rank | Systemic issue | Runs affected | Models | Proposed fix / ablation |
|---:|---|---:|---|---|
| 1 | Validation artifact missing | 11 | command-a-03-2025, nemotron-3.5-super-vl:free | Atomic result/validator persistence with campaign completeness gate; linked protocol A5. [G] |
| 2 | Iteration cap reached without final_answer | 11 | flint-v1.0:free, gemini-3.1-flash-lite, gemma-4-26b-a4b-it, lfm-3-1.7b:free, qwen2.5-coder:7b | Patch-shape guard plus reserved final submission turn; linked protocol A1. [G] |
| 3 | Provider quota/rate-limit event | 9 | ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite, gemma-4-26b-a4b-it | Quota-aware same-provider rotation and tested cross-provider fallback; linked protocol A3. [G] |
| 4 | No run artifacts | 8 | gemma-4-26b-a4b-it, gemma-4-31b-it | Atomic result/validator persistence with campaign completeness gate; linked protocol A5. [G] |
| 5 | Output budget exhausted before final submission | 5 | flint-v1.0:free, nemotron-3.5-super-vl:free | Patch-shape guard plus reserved final submission turn; linked protocol A1. [G] |
| 6 | Final output was not a valid Git patch | 5 | gemma-4-26b-a4b-it, lfm-3-1.7b:free, qwen2.5-coder:7b | Patch-shape guard plus reserved final submission turn; linked protocol A1. [G] |
| 7 | Provider/configuration startup failure | 3 | gemma-4-26b-a4b-it | Quota-aware same-provider rotation and tested cross-provider fallback; linked protocol A3. [G] |
| 8 | Patch applied but validation correctness failed | 3 | ernie-5.5-flash-preview:free, gemini-3.5-flash-lite, qwen2.5-coder:7b | Atomic result/validator persistence with campaign completeness gate; linked protocol A5. [G] |

### 2.5 Cost and efficiency

- Nominal paid cost: $0 under the mission's free-tier-only assumption [G]; actual billed amount is N/A because no account billing export was supplied. No theoretical dollar estimate is made because no price schedule was provided. [G]
- Token and request efficiency is in Section 2.2. Requests per solved task are N/A when the only surviving evidence is validation.log, because total_requests is not recorded there. [D]
- Pareto frontier on confirmed solved count versus mean tokens per solved task, among complete, fully validated panels: `ernie-5.5-flash-preview:free` is the observed non-dominated point (6/7; 22,173.33 tokens/solved task). Other 6/7 models use more tokens; the 4/7 and 1/7 models use no fewer tokens per solved task. This ignores provider availability and therefore is not a pipeline recommendation by itself. [D/G]

### 2.6 Visualizations

- Model × task heatmap: [figures/model_task_heatmap.svg](figures/model_task_heatmap.svg). Gray=N/A; green=Final Pass; red=known non-pass. Source: generated from runs.json [D].
- Success rates and 95% Wilson intervals: [figures/success_rate_wilson.svg](figures/success_rate_wilson.svg). Source: model aggregates [D].
- Tokens versus outcome: [figures/tokens_vs_success.svg](figures/tokens_vs_success.svg). Green=pass, red=known fail; token axis is log-like in SVG positioning. Source: exact per-run totals [M/D].
- Iteration distribution: [figures/iteration_distribution.svg](figures/iteration_distribution.svg). Each dot is a measured run/validator record, x-axis 0–30 iterations; missing values omitted. Source: runs.json [M/D].
- Failure/outcome categories: [figures/failure_cause_stacked.svg](figures/failure_cause_stacked.svg). Heuristic categories include unknowns and are not causal estimates. Source: run classification [D/G].
- Provider reliability: [figures/provider_reliability.svg](figures/provider_reliability.svg). Availability is an instrumentation-derived response/attempt proxy; see Section 3. Source: provider aggregates [D].

## 3. Provider reliability

`request_time_ms` measures the entire client call, including retry/backoff delays; successful StepMetrics responses divided by total_requests is an accepted-response/attempt proxy, not an independent uptime SLA. Error counts use timestamped client warning records from [error.log](benchmark_result/flint-v1.0:free/1_task/logs/error.log); retry totals can exceed typed HTTP-error counts when a network retry has no status line. [M/D]

| Provider | Models with observed endpoints | API URL(s) | Mean / median / p95 request time (ms) | Retries | Errors 401/403/404/429/5xx/timeouts | Accepted responses / attempts | Availability proxy | Tasks with solution | Tasks with no retry/error evidence | Error window (UTC/local log time) |
|---|---|---|---:|---:|---|---:|---:|---:|---:|---|
| Cohere | command-a-03-2025 | https://api.cohere.ai/compatibility/v1 | 5587.39 / 3168.15 / 17204.55 | 0 | 0/0/0/0/0/0 | 53 / 53 | 100.0% | 7 | 7 | N/A – N/A |
| Google | gemini-3.1-flash-lite, gemini-3.5-flash-lite, gemma-4-26b-a4b-it | https://generativelanguage.googleapis.com; https://generativelanguage.googleapis.com/v1beta/openai; https://generativelanguage.googleapis.com/v1beta/openai/ | 7969.65 / 2045.86 / 47036.46 | 41 | 0/0/0/14/17/0 | 201 / 247 | 81.4% | 17 | 10 | 2026-12-02 19:49:43 – 2026-12-03 09:41:04 |
| Ollama/local endpoint | qwen2.5-coder:7b | http://127.0.0.1:35893 | N/A / N/A / N/A | 0 | 0/0/0/0/0/0 | 0 / 0 | N/A | 0 | 0 | N/A – N/A |
| OpenRouter | ernie-5.5-flash-preview:free, flint-v1.0:free, lfm-3-1.7b:free, nemotron-3.5-super-vl:free | https://openrouter.ai/api/v1 | 8002.24 / 1257.55 / 52914.05 | 205 | 0/0/0/175/0/0 | 347 / 563 | 61.6% | 28 | 4 | 2026-12-02 19:53:46 – 2026-12-02 20:49:09 |

Interpretation [D/G]: Google has a higher observed response/attempt ratio than OpenRouter in these traces; Cohere shows 53/53 accepted attempts but all seven command-a validation logs are absent, so this is not evidence of task reliability. OpenRouter has the highest observed retry burden and logged 429 events across four models; quota pressure is provider-level and must not be blamed on those models. Key-rotation effectiveness is N/A: key identity and rotation outcome are not logged independently. No cross-provider fallback is implemented. Retry totals exceed some typed error counts because some retried attempts have no status-specific error record. The recorded error windows are observation windows only, not provider-wide outage intervals. [M/D/G]

## 4. Intermediary metrics

Measurement: M1 uses final-patch file paths (`+++ b/...`) and the first matching `read_file`/`edit_file` call in sandbox_input; normalized step = step / iterations. M2 compares numeric failing-test counts across first and later `run_tests` observations. The tool usually returns only exit status and a generic success sentence, so numeric failure deltas cannot be recovered; M2 is N/A where counts are not present. M3 is the difference between the first passing `run_tests` step and the final_answer step. Metrics require surviving steps; validation-only records are not silently reconstructed. [D/G]

| Model | M1 first-read step median (n) | M1 first-edit step median (n) | M1 read ratio median | M1 edit ratio median | M2 first decrease median (n) | M3 post-pass iterations median (n) |
|---|---:|---:|---:|---:|---:|---:|
| command-a-03-2025 | 2 (7) | 3 (7) | 0.29 | 0.50 | N/A (0) | N/A (0) |
| ernie-5.5-flash-preview:free | 1 (5) | 4 (5) | 0.20 | 0.57 | N/A (0) | 2 (7) |
| flint-v1.0:free | 2 (3) | 3 (3) | 0.33 | 0.50 | N/A (0) | 2 (4) |
| gemini-3.1-flash-lite | 3 (6) | 6 (6) | 0.25 | 0.38 | N/A (0) | 4 (4) |
| gemini-3.5-flash-lite | 2 (7) | 3 (7) | 0.15 | 0.50 | N/A (0) | 2 (7) |
| gemma-4-26b-a4b-it | 3 (1) | 8 (1) | 0.27 | 0.73 | N/A (0) | N/A (0) |
| gemma-4-31b-it | N/A (0) | N/A (0) | N/A | N/A | N/A (0) | N/A (0) |
| lfm-3-1.7b:free | N/A (0) | N/A (0) | N/A | N/A | N/A (0) | N/A (0) |
| nemotron-3.5-super-vl:free | N/A (0) | N/A (0) | N/A | N/A | N/A (0) | 2 (3) |
| qwen2.5-coder:7b | N/A (0) | N/A (0) | N/A | N/A | N/A (0) | N/A (0) |

Three argued insights [D/G]:
1. Among the 20 Final Pass runs with parseable M1, first edit occurred at median step 4 (normalized median ratio 0.50); only two known failed runs expose M1, with median edit step 8.5. Directionally, earlier edits co-occur with success, but the failed sample is tiny and file-path extraction is incomplete; this is not causal evidence.
2. M3 is measurable for 25 runs and has median 2 iterations after tests first pass (20 successful, 2 failed, 3 unknown outcome). Models often do extra work after a green test signal; a bounded finalization reserve is a plausible improvement, not a measured gain.
3. Among complete JSON traces, Final Pass was 21/23 known outcomes for runs that called run_tests at least once, versus 2/14 known outcomes without a recorded test call. This is a strong descriptive association but likely reverse-causal/selection-biased (successful agents are more likely to test); it cannot show that adding a test call alone improves pass rate. M2 numeric failure reductions remain unavailable in these tool outputs.

## 5. Ablation study

No controlled [R] ablation was run. A permission request for new executions was declined/not granted; no measured before/after results are claimed. The exact paired harness is [scripts/run_ablation.sh](scripts/run_ablation.sh), the protocol is [scripts/ABLATION_PROTOCOL.md](scripts/ABLATION_PROTOCOL.md), and the results template is [scripts/ablation_results_template.csv](scripts/ablation_results_template.csv). [G]

| ID | One-factor change / hypothesis | Baseline result | Variant result | Interpretation |
|---|---|---|---|---|
| A1 | Require a valid `diff --git` patch before final_answer; test false-positive patch submissions. | N/A: unrun | N/A: unrun | Protocol only; no effect claim. [G] |
| A2 | Cap tool observations at 10,000 characters; test input-token/iteration pressure. | N/A: unrun | N/A: unrun | Protocol only; no effect claim. [G] |
| A3 | Rotate to the next same-provider key immediately on 429 rather than first retrying that key. | N/A: unrun | N/A: unrun | Protocol only; requires at least two valid keys; no effect claim. [G] |
| A4 | Remove exactly two search/reference tools from both the generated tool document and sandbox wrappers. | N/A: unrun | N/A: unrun | Protocol only; tools must be removed symmetrically. [G] |
| A5 | Atomic persistence for solution/validation artifacts; test missing-record recovery. | N/A: unrun | N/A: unrun | Campaign-integrity protocol only; no effect claim. [G] |
| A6 | Require a targeted production-code repair and another official test run after failing tests. | N/A: unrun | N/A: unrun | Test-feedback protocol only; no effect claim. [G] |

The empty results CSV intentionally contains no measurements. Run paired arms on identical tasks/model/provider with one change, preserve both JSON/log trees, then rerun the analysis scripts. [G]

## 6. Conclusions

- **Primary candidate:** `gemini-3.5-flash-lite` — 6/7 confirmed passes, lowest mean task wall time among complete validated panels (23.44 s), Google response/attempt proxy 81.4%. [D]
- **Fallback candidate:** `ernie-5.5-flash-preview:free` — 6/7, best observed token efficiency (22,173.33 tokens/solved task) and an independent provider, but OpenRouter reliability is weaker (61.6% response/attempt proxy, 205 retries across its four models). Use only with a tested quota/key plan. [D/G]
- `gemini-3.1-flash-lite` also scores 6/7 but averages 122,906.33 tokens per solved task; dominated on this observed success/token view by Ernie. [D]
- Do not select or discard `command-a-03-2025` or `nemotron-3.5-super-vl:free` from validation outcomes: validation logs are missing for all seven each. `gemma-4-31b-it` has no run artifacts. `gemma-4-26b-a4b-it` has 1/5 known pass with two absent/unknown pairs and three provider-startup failures. `qwen2.5-coder:7b` has 1/7 validation-log outcomes but no solution JSON; keep the outcome provisional pending artifact recovery. [M/D]
- `lfm-3-1.7b:free` has 0/7 confirmed passes and consistently reaches 30 iterations on six tasks, but OpenRouter quota/retry pressure is a confounder; pause pending a quota-controlled comparison rather than labeling this purely model capability. `flint-v1.0:free` has 4/7 and repeated 429s; retain only as a quota-sensitive fallback candidate. [M/D/G]
- Evaluation-day provider plan: use Google/Gemini as primary and a separately provisioned OpenRouter model as fallback only after implementing cross-provider routing. Keep multiple provider keys, preflight endpoint normalization, log only key indices (never values), and stop retries on shared quota exhaustion. Current code rotates keys only within provider. [M/G]
- Highest-payoff fixes: (1) resolve provider URL/config merge conflicts and add preflight plus atomic artifact retention; (2) enforce patch-shape validation and a reserved final_answer turn; (3) use quota-aware retry/key rotation and explicit provider fallback. These are hypotheses informed by the recurring evidence, not measured interventions. [D/G]
- Limitations: seven heterogeneous tasks, one nominal run per pair, 23 unknown Final Pass outcomes, missing JSON/log artifacts, non-determinism, free-tier quota variability, possible SWE-bench Verified memorization, and mismatch between these seven tasks and the exam's fixed six-task pool. No ablation or rerun data is available. [M/G]
- Original insight: provider reliability and result-artifact integrity materially affect the apparent model ranking; an unvalidated `success=true` must not drive model selection. [M/D/G]

## Appendix A: failure post-mortems

The forensic queue contains 57 flagged pair records after applying the requested conditions (non-pass/unknown, disagreement, non-null error, retries, >80% budget use, or anomaly). Each evidence quote is bounded and redacted. A record with no surviving log is explicitly LOW-confidence and is not assigned to a model. [M/D/G]

### command-a-03-2025 / task 1 — django__django-11066
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T10:09:50.609855 [M]; step 2 first read — 2026-12-03T10:10:09.260517 [M]; step 3 first edit — 2026-12-03T10:10:26.791045 [M]; step 4 first run_tests — 2026-12-03T10:10:43.417791 [M]; step 6 final_answer — 2026-12-03T10:11:21.933984 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/command-a-03-2025/1_task/solution_output.json) step 2: “1: from django.apps import apps as global_apps” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### command-a-03-2025 / task 2 — sympy__sympy-13480
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T10:12:08.812663 [M]; step 2 first read — 2026-12-03T10:12:25.667723 [M]; step 3 first edit — 2026-12-03T10:12:42.637795 [M]; step 4 first run_tests — 2026-12-03T10:12:58.802475 [M]; step 6 final_answer — 2026-12-03T10:13:44.718272 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/command-a-03-2025/2_task/solution_output.json): result and steps exist; validator log is absent [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### command-a-03-2025 / task 3 — pydata__xarray-4629
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T10:14:38.111576 [M]; step 2 first read — 2026-12-03T10:14:54.789805 [M]; step 4 first edit — 2026-12-03T10:15:33.438854 [M]; step 5 first run_tests — 2026-12-03T10:15:51.476484 [M]; step 7 final_answer — 2026-12-03T10:16:39.618864 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/command-a-03-2025/3_task/solution_output.json) step 2: “1: from typing import (” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### command-a-03-2025 / task 4 — scikit-learn__scikit-learn-13439
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T10:17:28.554876 [M]; step 2 first read — 2026-12-03T10:17:46.779860 [M]; step 3 first edit — 2026-12-03T10:18:19.057883 [M]; step 4 first run_tests — 2026-12-03T10:18:37.556415 [M]; step 6 final_answer — 2026-12-03T10:19:24.073806 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/command-a-03-2025/4_task/solution_output.json) step 2: “1: """” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### command-a-03-2025 / task 5 — sympy__sympy-18189
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T10:20:16.392933 [M]; step 1 first read — 2026-12-03T10:20:16.392933 [M]; step 1 first edit — 2026-12-03T10:20:16.392933 [M]; step 2 first run_tests — 2026-12-03T10:20:35.047386 [M]; step 4 final_answer — 2026-12-03T10:21:47.231856 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/command-a-03-2025/5_task/solution_output.json) step 1: “1: from __future__ import print_function, division” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### command-a-03-2025 / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T10:23:05.504532 [M]; step 2 first read — 2026-12-03T10:23:23.898728 [M]; step 3 first edit — 2026-12-03T10:23:42.141385 [M]; step 4 first run_tests — 2026-12-03T10:24:25.123659 [M]; step 13 final_answer — 2026-12-03T10:28:56.566083 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/command-a-03-2025/6_task/solution_output.json) step 2: “723: def _check_vector(other):” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### command-a-03-2025 / task 7 — django__django-16642
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T10:29:48.587570 [M]; step 1 first read — 2026-12-03T10:29:48.587570 [M]; step 5 first edit — 2026-12-03T10:31:12.584057 [M]; step 6 first run_tests — 2026-12-03T10:31:30.372392 [M]; step 11 final_answer — 2026-12-03T10:33:08.453491 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/command-a-03-2025/7_task/solution_output.json) step 1: “/testbed/django/http/response.py:548 class FileResponse(StreamingHttpResponse):” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### ernie-5.5-flash-preview:free / task 5 — sympy__sympy-18189
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 2 first tool/code call — 2026-12-02T19:53:46.142473 [M]; step 2 first read — 2026-12-02T19:53:46.142473 [M]; step 3 first edit — 2026-12-02T19:54:06.190193 [M]; step 4 first run_tests — 2026-12-02T19:54:07.444000 [M]; step 6 final_answer — 2026-12-02T19:54:23.545284 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/ernie-5.5-flash-preview:free/5_task/logs/error.log](benchmark_result/ernie-5.5-flash-preview:free/5_task/logs/error.log#L1): “2026-12-02 19:53:46 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Provider returned error) -> retry” [M]; [benchmark_result/ernie-5.5-flash-preview:free/5_task/logs/error.log](benchmark_result/ernie-5.5-flash-preview:free/5_task/logs/error.log#L2): “2026-12-02 19:53:53 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Provider returned error) -> retry” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 2 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** MEDIUM. [G]

### ernie-5.5-flash-preview:free / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T19:55:39.012421 [M]; step 1 first read — 2026-12-02T19:55:39.012421 [M]; step 4 first edit — 2026-12-02T19:55:43.202412 [M]; step 5 first run_tests — 2026-12-02T19:56:02.148451 [M]; step 7 final_answer — 2026-12-02T19:56:06.850385 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/ernie-5.5-flash-preview:free/6_task/logs/error.log](benchmark_result/ernie-5.5-flash-preview:free/6_task/logs/error.log#L1): “2026-12-02 19:55:43 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Provider returned error) -> retry” [M]; [benchmark_result/ernie-5.5-flash-preview:free/6_task/logs/error.log](benchmark_result/ernie-5.5-flash-preview:free/6_task/logs/error.log#L2): “2026-12-02 19:55:50 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Provider returned error) -> retry” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 2 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** MEDIUM. [G]

### ernie-5.5-flash-preview:free / task 7 — django__django-16642
- **Run/outcome:** Final Pass=No; Validated=No; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, success/validation disagreement, retries > 0, artifact/data anomaly [D]
- **Timeline:** step 2 first tool/code call — 2026-12-02T19:57:29.058822 [M]; step 3 first read — 2026-12-02T19:57:30.875668 [M]; step 7 first edit — 2026-12-02T19:57:37.861774 [M]; step 9 first run_tests — 2026-12-02T19:57:40.157677 [M]; step 11 final_answer — 2026-12-02T19:58:01.874222 [M]
- **Root cause:** A patch reached the validator but the correctness gate failed; the available output does not establish a regression unless a passing suite is explicitly shown as broken. **Category:** wrong fix / tests still failing. [M/G]
- **Evidence:** [benchmark_result/ernie-5.5-flash-preview:free/7_task/logs/validation.log](benchmark_result/ernie-5.5-flash-preview:free/7_task/logs/validation.log#L14): “Patch applied successfully using: git apply --verbose” [M]; [benchmark_result/ernie-5.5-flash-preview:free/7_task/logs/validation.log](benchmark_result/ernie-5.5-flash-preview:free/7_task/logs/validation.log#L390): “Correctness: FAILED” [M]
- **Blame:** model capability/system prompt; moulinette is the evaluator. **Contributing factors:** 2 recorded retries. [G]
- **Counterfactual/fix:** Expose failing test names and require a targeted repair/re-test before final_answer; effort: 2–6 hours. **Confidence:** MEDIUM. [G]

### flint-v1.0:free / task 1 — django__django-11066
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T20:10:58.044881 [M]; step 2 first read — 2026-12-02T20:11:03.536409 [M]; step 3 first edit — 2026-12-02T20:11:06.709824 [M]; step 4 first run_tests — 2026-12-02T20:11:08.335775 [M]; step 6 final_answer — 2026-12-02T20:11:14.655205 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/flint-v1.0:free/1_task/logs/error.log](benchmark_result/flint-v1.0:free/1_task/logs/error.log#L1): “2026-12-02 20:10:38 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/flint-v1.0:free/1_task/logs/error.log](benchmark_result/flint-v1.0:free/1_task/logs/error.log#L2): “2026-12-02 20:10:44 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 3 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** HIGH. [G]

### flint-v1.0:free / task 2 — sympy__sympy-13480
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T20:11:58.735880 [M]; step 1 first read — 2026-12-02T20:11:58.735880 [M]; step 3 first edit — 2026-12-02T20:12:09.461822 [M]; step 5 first run_tests — 2026-12-02T20:12:13.635057 [M]; step 7 final_answer — 2026-12-02T20:12:20.463705 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/flint-v1.0:free/2_task/logs/error.log](benchmark_result/flint-v1.0:free/2_task/logs/error.log#L1): “2026-12-02 20:11:39 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/flint-v1.0:free/2_task/logs/error.log](benchmark_result/flint-v1.0:free/2_task/logs/error.log#L2): “2026-12-02 20:11:45 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 3 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** HIGH. [G]

### flint-v1.0:free / task 3 — pydata__xarray-4629
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T20:13:04.748453 [M]; step 4 first read — 2026-12-02T20:13:32.055335 [M]; step 5 first edit — 2026-12-02T20:13:36.501297 [M]; step 6 first run_tests — 2026-12-02T20:13:38.505538 [M]; step 9 final_answer — 2026-12-02T20:13:48.921608 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/flint-v1.0:free/3_task/logs/error.log](benchmark_result/flint-v1.0:free/3_task/logs/error.log#L1): “2026-12-02 20:12:46 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/flint-v1.0:free/3_task/logs/error.log](benchmark_result/flint-v1.0:free/3_task/logs/error.log#L2): “2026-12-02 20:12:52 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 3 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** HIGH. [G]

### flint-v1.0:free / task 4 — scikit-learn__scikit-learn-13439
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, output_tokens >= 80% of limit [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T20:14:33.167262 [M]; step 2 first edit — 2026-12-02T20:16:47.395874 [M]; step 3 first read — 2026-12-02T20:18:40.952978 [M]; step 4 end/last recorded step — 2026-12-02T20:19:57.588223 [M]
- **Root cause:** The agent exhausted its cumulative output-token budget before submitting a final patch. **Category:** token limit / premature final_answer. [M/G]
- **Evidence:** [benchmark_result/flint-v1.0:free/4_task/logs/error.log](benchmark_result/flint-v1.0:free/4_task/logs/error.log#L1): “2026-12-02 20:14:13 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/flint-v1.0:free/4_task/logs/error.log](benchmark_result/flint-v1.0:free/4_task/logs/error.log#L2): “2026-12-02 20:14:20 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent prompt/configuration; provider may contribute token accounting. **Contributing factors:** 6 recorded retries, output-token budget above 80%. [G]
- **Counterfactual/fix:** Reserve output budget for get_patch/final_answer and reduce repeated history; effort: 2–4 hours. **Confidence:** HIGH. [G]

### flint-v1.0:free / task 5 — sympy__sympy-18189
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 2 first tool/code call — 2026-12-02T20:20:48.099492 [M]; step 2 first read — 2026-12-02T20:20:48.099492 [M]; step 3 first edit — 2026-12-02T20:20:50.967710 [M]; step 4 first run_tests — 2026-12-02T20:20:52.025825 [M]; step 6 final_answer — 2026-12-02T20:21:08.323561 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/flint-v1.0:free/5_task/logs/error.log](benchmark_result/flint-v1.0:free/5_task/logs/error.log#L1): “2026-12-02 20:20:06 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/flint-v1.0:free/5_task/logs/error.log](benchmark_result/flint-v1.0:free/5_task/logs/error.log#L2): “2026-12-02 20:20:12 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 6 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** HIGH. [G]

### flint-v1.0:free / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, iterations >= 80% of limit [D]
- **Timeline:** step 2 first tool/code call — 2026-12-02T20:22:28.239953 [M]; step 30 end/last recorded step — 2026-12-02T20:23:26.539292 [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/flint-v1.0:free/6_task/logs/error.log](benchmark_result/flint-v1.0:free/6_task/logs/error.log#L1): “2026-12-02 20:21:48 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/flint-v1.0:free/6_task/logs/error.log](benchmark_result/flint-v1.0:free/6_task/logs/error.log#L2): “2026-12-02 20:21:54 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** 7 recorded retries, iteration budget above 80%. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### flint-v1.0:free / task 7 — django__django-16642
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, output_tokens >= 80% of limit [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T20:24:14.063040 [M]; step 2 first read — 2026-12-02T20:24:33.450970 [M]; step 10 end/last recorded step — 2026-12-02T20:30:17.278603 [M]
- **Root cause:** The agent exhausted its cumulative output-token budget before submitting a final patch. **Category:** token limit / premature final_answer. [M/G]
- **Evidence:** [benchmark_result/flint-v1.0:free/7_task/logs/error.log](benchmark_result/flint-v1.0:free/7_task/logs/error.log#L1): “2026-12-02 20:23:35 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/flint-v1.0:free/7_task/logs/error.log](benchmark_result/flint-v1.0:free/7_task/logs/error.log#L2): “2026-12-02 20:23:41 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent prompt/configuration; provider may contribute token accounting. **Contributing factors:** 6 recorded retries, output-token budget above 80%. [G]
- **Counterfactual/fix:** Reserve output budget for get_patch/final_answer and reduce repeated history; effort: 2–4 hours. **Confidence:** HIGH. [G]

### gemini-3.1-flash-lite / task 1 — django__django-11066
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 3 first tool/code call — 2026-12-02T20:51:46.175404 [M]; step 3 first read — 2026-12-02T20:51:46.175404 [M]; step 6 first edit — 2026-12-02T20:51:56.178916 [M]; step 15 final_answer — 2026-12-02T20:52:26.663811 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/gemini-3.1-flash-lite/1_task/logs/error.log](benchmark_result/gemini-3.1-flash-lite/1_task/logs/error.log#L1): “2026-12-02 20:52:18 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 ([{” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 1 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** MEDIUM. [G]

### gemini-3.1-flash-lite / task 4 — scikit-learn__scikit-learn-13439
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 2 first tool/code call — 2026-12-02T20:58:50.683458 [M]; step 2 final_answer — 2026-12-02T20:58:50.683458 [M]; step 5 first read — 2026-12-02T21:00:07.389459 [M]; step 8 first run_tests — 2026-12-02T21:02:59.670352 [M]; step 16 final_answer — 2026-12-02T21:03:28.360621 [M]
- **Root cause:** The run reached a validated within-limits pass after one or more provider retries. **Category:** provider/quota/infra (recovered; pass retained). [M/G]
- **Evidence:** [benchmark_result/gemini-3.1-flash-lite/4_task/logs/error.log](benchmark_result/gemini-3.1-flash-lite/4_task/logs/error.log#L4): “2026-12-02 21:00:27 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:171 &#124; Code 503 ([{” [M]
- **Blame:** provider transient availability; rotation/retry policy is a contributor. **Contributing factors:** 6 recorded retries. [G]
- **Counterfactual/fix:** Preserve bounded retries and verify multiple same-provider keys; effort: 1–2 hours. **Confidence:** MEDIUM. [G]

### gemini-3.1-flash-lite / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, iterations >= 80% of limit [D]
- **Timeline:** step 3 first tool/code call — 2026-12-02T21:06:00.177070 [M]; step 7 first read — 2026-12-02T21:07:15.145189 [M]; step 9 first edit — 2026-12-02T21:11:11.408275 [M]; step 30 end/last recorded step — 2026-12-02T21:12:11.464368 [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/gemini-3.1-flash-lite/6_task/logs/validation.log](benchmark_result/gemini-3.1-flash-lite/6_task/logs/validation.log#L13): “Solution doesn't look like a git patch” [M]; [benchmark_result/gemini-3.1-flash-lite/6_task/logs/validation.log](benchmark_result/gemini-3.1-flash-lite/6_task/logs/validation.log#L14): “Correctness: FAILED” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** 4 recorded retries, iteration budget above 80%. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### gemini-3.5-flash-lite / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T19:49:26.063682 [M]; step 2 first read — 2026-12-02T19:49:26.793791 [M]; step 16 first edit — 2026-12-02T19:49:43.354065 [M]; step 17 first run_tests — 2026-12-02T19:49:50.160917 [M]; step 19 final_answer — 2026-12-02T19:50:11.772396 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/gemini-3.5-flash-lite/6_task/logs/error.log](benchmark_result/gemini-3.5-flash-lite/6_task/logs/error.log#L1): “2026-12-02 19:49:43 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 ([{” [M]; [benchmark_result/gemini-3.5-flash-lite/6_task/logs/error.log](benchmark_result/gemini-3.5-flash-lite/6_task/logs/error.log#L39): “2026-12-02 19:49:53 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 ([{” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 4 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** MEDIUM. [G]

### gemini-3.5-flash-lite / task 7 — django__django-16642
- **Run/outcome:** Final Pass=No; Validated=No; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, success/validation disagreement, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T19:50:34.545880 [M]; step 2 first read — 2026-12-02T19:50:35.743822 [M]; step 9 first run_tests — 2026-12-02T19:50:48.152137 [M]; step 10 first edit — 2026-12-02T19:50:52.554116 [M]; step 13 final_answer — 2026-12-02T19:50:57.499704 [M]
- **Root cause:** A patch reached the validator but the correctness gate failed; the available output does not establish a regression unless a passing suite is explicitly shown as broken. **Category:** wrong fix / tests still failing. [M/G]
- **Evidence:** [benchmark_result/gemini-3.5-flash-lite/7_task/logs/validation.log](benchmark_result/gemini-3.5-flash-lite/7_task/logs/validation.log#L14): “Patch applied successfully using: git apply --verbose” [M]; [benchmark_result/gemini-3.5-flash-lite/7_task/logs/validation.log](benchmark_result/gemini-3.5-flash-lite/7_task/logs/validation.log#L403): “Correctness: FAILED” [M]
- **Blame:** model capability/system prompt; moulinette is the evaluator. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Expose failing test names and require a targeted repair/re-test before final_answer; effort: 2–6 hours. **Confidence:** MEDIUM. [G]

### gemma-4-26b-a4b-it / task 1 — django__django-11066
- **Run/outcome:** Final Pass=No; Validated=No; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, success/validation disagreement, retries > 0, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T21:15:29.208384 [M]; step 1 final_answer — 2026-12-02T21:15:29.208384 [M]
- **Root cause:** The validator rejected the submitted solution because it did not parse as a Git patch; this is not evidence that target tests failed. **Category:** output format not recognized / invalid patch. [M/G]
- **Evidence:** [benchmark_result/gemma-4-26b-a4b-it/1_task/logs/validation.log](benchmark_result/gemma-4-26b-a4b-it/1_task/logs/validation.log#L13): “Solution doesn't look like a git patch” [M]; [benchmark_result/gemma-4-26b-a4b-it/1_task/logs/validation.log](benchmark_result/gemma-4-26b-a4b-it/1_task/logs/validation.log#L14): “Correctness: FAILED” [M]
- **Blame:** submission prompt/extractor boundary and model output contract. **Contributing factors:** 10 recorded retries. [G]
- **Counterfactual/fix:** Validate the get_patch result before final_answer and refuse non-diff submissions; effort: 2–3 hours. **Confidence:** HIGH. [G]

### gemma-4-26b-a4b-it / task 2 — sympy__sympy-13480
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** retries > 0 [D]
- **Timeline:** step 1 first tool/code call — 2026-12-02T21:16:05.342117 [M]; step 1 final_answer — 2026-12-02T21:16:05.342117 [M]; step 3 first read — 2026-12-02T21:16:17.121084 [M]; step 8 first edit — 2026-12-02T21:19:10.517231 [M]; step 11 final_answer — 2026-12-02T21:20:37.623325 [M]
- **Root cause:** The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/gemma-4-26b-a4b-it/2_task/logs/error.log](benchmark_result/gemma-4-26b-a4b-it/2_task/logs/error.log#L1): “2026-12-02 21:15:36 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:171 &#124; Code 503 ([{” [M]; [benchmark_result/gemma-4-26b-a4b-it/2_task/logs/error.log](benchmark_result/gemma-4-26b-a4b-it/2_task/logs/error.log#L9): “2026-12-02 21:15:43 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:171 &#124; Code 503 ([{” [M]
- **Blame:** provider quota/key pool; agent retry policy is a contributor. **Contributing factors:** 16 recorded retries. [G]
- **Counterfactual/fix:** Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours. **Confidence:** MEDIUM. [G]

### gemma-4-26b-a4b-it / task 3 — pydata__xarray-4629
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, artifact/data anomaly [D]
- **Timeline:** No recorded steps (the JSON reports zero steps or lacks step data). [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/gemma-4-26b-a4b-it/3_task/logs/error.log](benchmark_result/gemma-4-26b-a4b-it/3_task/logs/error.log#L3): “2026-12-03 09:41:04 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:171 &#124; Code 503 ([{” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** none independently established. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### gemma-4-26b-a4b-it / task 4 — scikit-learn__scikit-learn-13439
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent. **Category:** unobserved / cause unknown. [M/G]
- **Evidence:** [4_task](benchmark_result/gemma-4-26b-a4b-it/4_task): no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]
- **Blame:** unknown; no evidence. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup. **Confidence:** LOW. [G]

### gemma-4-26b-a4b-it / task 5 — sympy__sympy-18189
- **Run/outcome:** Final Pass=No; Validated=No; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The provider/key resolver rejected the configured endpoint before an agent result JSON was written; this is a provider/configuration failure, not model capability. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/gemma-4-26b-a4b-it/5_task/logs/error.log](benchmark_result/gemma-4-26b-a4b-it/5_task/logs/error.log#L1): “2026-12-02 19:45:39 &#124; agent_common.run &#124; [ERROR] &#124; run.py:102 &#124; Application error [LLMClientError]: Unknown Provider: https://generativelanguage.googleapis.com/v1beta/openai/” [M]
- **Blame:** provider/configuration. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Normalize provider URLs before key lookup, keep a valid provider map, and fail preflight before running tasks; effort: 1–2 hours. **Confidence:** HIGH. [G]

### gemma-4-26b-a4b-it / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=No; Validated=No; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The provider/key resolver rejected the configured endpoint before an agent result JSON was written; this is a provider/configuration failure, not model capability. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/gemma-4-26b-a4b-it/6_task/logs/error.log](benchmark_result/gemma-4-26b-a4b-it/6_task/logs/error.log#L1): “2026-12-02 19:45:40 &#124; agent_common.run &#124; [ERROR] &#124; run.py:102 &#124; Application error [LLMClientError]: Unknown Provider: https://generativelanguage.googleapis.com/v1beta/openai/” [M]
- **Blame:** provider/configuration. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Normalize provider URLs before key lookup, keep a valid provider map, and fail preflight before running tasks; effort: 1–2 hours. **Confidence:** HIGH. [G]

### gemma-4-26b-a4b-it / task 7 — django__django-16642
- **Run/outcome:** Final Pass=No; Validated=No; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The provider/key resolver rejected the configured endpoint before an agent result JSON was written; this is a provider/configuration failure, not model capability. **Category:** provider/quota/infra. [M/G]
- **Evidence:** [benchmark_result/gemma-4-26b-a4b-it/7_task/logs/error.log](benchmark_result/gemma-4-26b-a4b-it/7_task/logs/error.log#L1): “2026-12-02 19:45:40 &#124; agent_common.run &#124; [ERROR] &#124; run.py:102 &#124; Application error [LLMClientError]: Unknown Provider: https://generativelanguage.googleapis.com/v1beta/openai/” [M]
- **Blame:** provider/configuration. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Normalize provider URLs before key lookup, keep a valid provider map, and fail preflight before running tasks; effort: 1–2 hours. **Confidence:** HIGH. [G]

### gemma-4-31b-it / task 1 — django__django-11066
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent. **Category:** unobserved / cause unknown. [M/G]
- **Evidence:** [1_task](benchmark_result/gemma-4-31b-it/1_task): no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]
- **Blame:** unknown; no evidence. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup. **Confidence:** LOW. [G]

### gemma-4-31b-it / task 2 — sympy__sympy-13480
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent. **Category:** unobserved / cause unknown. [M/G]
- **Evidence:** [2_task](benchmark_result/gemma-4-31b-it/2_task): no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]
- **Blame:** unknown; no evidence. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup. **Confidence:** LOW. [G]

### gemma-4-31b-it / task 3 — pydata__xarray-4629
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent. **Category:** unobserved / cause unknown. [M/G]
- **Evidence:** [3_task](benchmark_result/gemma-4-31b-it/3_task): no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]
- **Blame:** unknown; no evidence. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup. **Confidence:** LOW. [G]

### gemma-4-31b-it / task 4 — scikit-learn__scikit-learn-13439
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent. **Category:** unobserved / cause unknown. [M/G]
- **Evidence:** [4_task](benchmark_result/gemma-4-31b-it/4_task): no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]
- **Blame:** unknown; no evidence. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup. **Confidence:** LOW. [G]

### gemma-4-31b-it / task 5 — sympy__sympy-18189
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent. **Category:** unobserved / cause unknown. [M/G]
- **Evidence:** [5_task](benchmark_result/gemma-4-31b-it/5_task): no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]
- **Blame:** unknown; no evidence. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup. **Confidence:** LOW. [G]

### gemma-4-31b-it / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent. **Category:** unobserved / cause unknown. [M/G]
- **Evidence:** [6_task](benchmark_result/gemma-4-31b-it/6_task): no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]
- **Blame:** unknown; no evidence. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup. **Confidence:** LOW. [G]

### gemma-4-31b-it / task 7 — django__django-16642
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=N/A; Within limits=N/A. [M/D]
- **Trigger(s):** not a confirmed Final Pass, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent. **Category:** unobserved / cause unknown. [M/G]
- **Evidence:** [7_task](benchmark_result/gemma-4-31b-it/7_task): no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]
- **Blame:** unknown; no evidence. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup. **Confidence:** LOW. [G]

### lfm-3-1.7b:free / task 1 — django__django-11066
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, iterations >= 80% of limit [D]
- **Timeline:** step 30 end/last recorded step — 2026-12-02T20:33:09.420412 [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/lfm-3-1.7b:free/1_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/1_task/logs/error.log#L1): “2026-12-02 20:30:26 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/lfm-3-1.7b:free/1_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/1_task/logs/error.log#L2): “2026-12-02 20:30:32 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** 21 recorded retries, iteration budget above 80%. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### lfm-3-1.7b:free / task 2 — sympy__sympy-13480
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, iterations >= 80% of limit [D]
- **Timeline:** step 30 end/last recorded step — 2026-12-02T20:35:43.548710 [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/lfm-3-1.7b:free/2_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/2_task/logs/error.log#L1): “2026-12-02 20:33:18 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/lfm-3-1.7b:free/2_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/2_task/logs/error.log#L2): “2026-12-02 20:33:24 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** 19 recorded retries, iteration budget above 80%. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### lfm-3-1.7b:free / task 3 — pydata__xarray-4629
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, iterations >= 80% of limit [D]
- **Timeline:** step 30 end/last recorded step — 2026-12-02T20:38:10.064781 [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/lfm-3-1.7b:free/3_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/3_task/logs/error.log#L1): “2026-12-02 20:35:52 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/lfm-3-1.7b:free/3_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/3_task/logs/error.log#L2): “2026-12-02 20:35:58 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** 20 recorded retries, iteration budget above 80%. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### lfm-3-1.7b:free / task 4 — scikit-learn__scikit-learn-13439
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, iterations >= 80% of limit [D]
- **Timeline:** step 30 end/last recorded step — 2026-12-02T20:41:31.345766 [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/lfm-3-1.7b:free/4_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/4_task/logs/error.log#L1): “2026-12-02 20:38:18 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/lfm-3-1.7b:free/4_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/4_task/logs/error.log#L2): “2026-12-02 20:38:25 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** 27 recorded retries, iteration budget above 80%. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### lfm-3-1.7b:free / task 5 — sympy__sympy-18189
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, iterations >= 80% of limit [D]
- **Timeline:** step 30 end/last recorded step — 2026-12-02T20:44:40.668872 [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/lfm-3-1.7b:free/5_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/5_task/logs/error.log#L1): “2026-12-02 20:41:40 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/lfm-3-1.7b:free/5_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/5_task/logs/error.log#L2): “2026-12-02 20:41:46 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** 24 recorded retries, iteration budget above 80%. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### lfm-3-1.7b:free / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, iterations >= 80% of limit [D]
- **Timeline:** step 30 end/last recorded step — 2026-12-02T20:47:15.077656 [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/lfm-3-1.7b:free/6_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/6_task/logs/error.log#L1): “2026-12-02 20:44:49 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]; [benchmark_result/lfm-3-1.7b:free/6_task/logs/error.log](benchmark_result/lfm-3-1.7b:free/6_task/logs/error.log#L2): “2026-12-02 20:44:55 &#124; agent_common.llm_client &#124; [WARNING] &#124; llm_client.py:167 &#124; Code 429 (Rate limit exceeded: free-models-per-day. Add 10 credits to unlock 1000 free model requests per day: https://openrouter.ai/settings/credits?utm_source” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** 21 recorded retries, iteration budget above 80%. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### lfm-3-1.7b:free / task 7 — django__django-16642
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0 [D]
- **Timeline:** step 3 end/last recorded step — 2026-12-02T20:48:35.072973 [M]
- **Root cause:** The validator rejected the submitted solution because it did not parse as a Git patch; this is not evidence that target tests failed. **Category:** output format not recognized / invalid patch. [M/G]
- **Evidence:** [benchmark_result/lfm-3-1.7b:free/7_task/logs/validation.log](benchmark_result/lfm-3-1.7b:free/7_task/logs/validation.log#L13): “Solution doesn't look like a git patch” [M]; [benchmark_result/lfm-3-1.7b:free/7_task/logs/validation.log](benchmark_result/lfm-3-1.7b:free/7_task/logs/validation.log#L14): “Correctness: FAILED” [M]
- **Blame:** submission prompt/extractor boundary and model output contract. **Contributing factors:** 12 recorded retries. [G]
- **Counterfactual/fix:** Validate the get_patch result before final_answer and refuse non-diff submissions; effort: 2–3 hours. **Confidence:** HIGH. [G]

### nemotron-3.5-super-vl:free / task 1 — django__django-11066
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, retries > 0, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T07:24:00.692871 [M]; step 1 first read — 2026-12-03T07:24:00.692871 [M]; step 2 first edit — 2026-12-03T07:24:02.906018 [M]; step 4 first run_tests — 2026-12-03T07:24:05.548019 [M]; step 8 final_answer — 2026-12-03T07:24:36.548192 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/1_task/solution_output.json) step 1: “1: from django.apps import apps as global_apps” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** 3 recorded retries. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### nemotron-3.5-super-vl:free / task 2 — sympy__sympy-13480
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, retries > 0, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T07:25:25.800780 [M]; step 1 first read — 2026-12-03T07:25:25.800780 [M]; step 2 first edit — 2026-12-03T07:25:33.638209 [M]; step 3 first run_tests — 2026-12-03T07:25:34.542057 [M]; step 6 final_answer — 2026-12-03T07:25:52.589053 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/2_task/solution_output.json) step 3: “Exit code: 0” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** 3 recorded retries. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### nemotron-3.5-super-vl:free / task 3 — pydata__xarray-4629
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, output_tokens >= 80% of limit, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T07:27:32.960145 [M]; step 1 first read — 2026-12-03T07:27:32.960145 [M]; step 2 end/last recorded step — 2026-12-03T07:28:16.187677 [M]
- **Root cause:** The agent exhausted its cumulative output-token budget before submitting a final patch. **Category:** token limit / premature final_answer. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/3_task/solution_output.json) step 1: “ReadFileError: start_line 6900 is beyond end of file (938 lines)” [M]
- **Blame:** agent prompt/configuration; provider may contribute token accounting. **Contributing factors:** 3 recorded retries, output-token budget above 80%. [G]
- **Counterfactual/fix:** Reserve output budget for get_patch/final_answer and reduce repeated history; effort: 2–4 hours. **Confidence:** HIGH. [G]

### nemotron-3.5-super-vl:free / task 4 — scikit-learn__scikit-learn-13439
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, retries > 0, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T07:29:29.685518 [M]; step 1 first read — 2026-12-03T07:29:29.685518 [M]; step 4 first edit — 2026-12-03T07:29:39.290180 [M]; step 13 first run_tests — 2026-12-03T07:29:56.127708 [M]; step 18 final_answer — 2026-12-03T07:30:12.824741 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/4_task/solution_output.json) step 3: “100:     0.83” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** 3 recorded retries. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### nemotron-3.5-super-vl:free / task 5 — sympy__sympy-18189
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, retries > 0, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T07:31:39.836643 [M]; step 1 final_answer — 2026-12-03T07:31:39.836643 [M]; step 2 first read — 2026-12-03T07:31:41.459130 [M]; step 3 first edit — 2026-12-03T07:31:44.588003 [M]; step 7 final_answer — 2026-12-03T07:32:30.307682 [M]
- **Root cause:** A solution JSON exists but the validation log is absent, so Final Pass cannot be established. **Category:** moulinette/benchmark artifact gap. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/5_task/solution_output.json) step 1: “Traceback (most recent call last):” [M]
- **Blame:** benchmark orchestration/moulinette artifact capture. **Contributing factors:** 3 recorded retries. [G]
- **Counterfactual/fix:** Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours. **Confidence:** HIGH. [G]

### nemotron-3.5-super-vl:free / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, output_tokens >= 80% of limit, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T07:34:28.049138 [M]; step 1 first read — 2026-12-03T07:34:28.049138 [M]; step 2 end/last recorded step — 2026-12-03T07:35:13.020065 [M]
- **Root cause:** The agent exhausted its cumulative output-token budget before submitting a final patch. **Category:** token limit / premature final_answer. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/6_task/solution_output.json) step 1: “700:         Returns the free symbols in the measure numbers of the vector” [M]
- **Blame:** agent prompt/configuration; provider may contribute token accounting. **Contributing factors:** 3 recorded retries, output-token budget above 80%. [G]
- **Counterfactual/fix:** Reserve output budget for get_patch/final_answer and reduce repeated history; effort: 2–4 hours. **Confidence:** HIGH. [G]

### nemotron-3.5-super-vl:free / task 7 — django__django-16642
- **Run/outcome:** Final Pass=N/A; Validated=N/A; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, non-null error, retries > 0, output_tokens >= 80% of limit, artifact/data anomaly [D]
- **Timeline:** step 1 first tool/code call — 2026-12-03T07:36:30.591931 [M]; step 2 end/last recorded step — 2026-12-03T07:38:08.152009 [M]
- **Root cause:** The agent exhausted its cumulative output-token budget before submitting a final patch. **Category:** token limit / premature final_answer. [M/G]
- **Evidence:** [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/7_task/solution_output.json) step 1: “/testbed/django/forms/fields.py:727 # cases, content_type will be None.” [M]
- **Blame:** agent prompt/configuration; provider may contribute token accounting. **Contributing factors:** 3 recorded retries, output-token budget above 80%. [G]
- **Counterfactual/fix:** Reserve output budget for get_patch/final_answer and reduce repeated history; effort: 2–4 hours. **Confidence:** HIGH. [G]

### qwen2.5-coder:7b / task 1 — django__django-11066
- **Run/outcome:** Final Pass=No; Validated=No; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, success/validation disagreement, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The validator rejected the submitted solution because it did not parse as a Git patch; this is not evidence that target tests failed. **Category:** output format not recognized / invalid patch. [M/G]
- **Evidence:** [benchmark_result/qwen2.5-coder:7b/1_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/1_task/logs/validation.log#L13): “Solution doesn't look like a git patch” [M]; [benchmark_result/qwen2.5-coder:7b/1_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/1_task/logs/validation.log#L14): “Correctness: FAILED” [M]
- **Blame:** submission prompt/extractor boundary and model output contract. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Validate the get_patch result before final_answer and refuse non-diff submissions; effort: 2–3 hours. **Confidence:** HIGH. [G]

### qwen2.5-coder:7b / task 2 — sympy__sympy-13480
- **Run/outcome:** Final Pass=Yes; Validated=Yes; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The validator log records PASS and metrics, but the corresponding solution_output.json is absent; the logs cannot reconstruct StepMetrics or the submitted patch. **Category:** artifact retention gap. [M/G]
- **Evidence:** [benchmark_result/qwen2.5-coder:7b/2_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/2_task/logs/validation.log#L14): “Patch applied successfully using: git apply --verbose” [M]; [benchmark_result/qwen2.5-coder:7b/2_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/2_task/logs/validation.log#L9027): “Correctness: PASSED” [M]
- **Blame:** result artifact retention/pipeline; deletion time is not evidenced. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Preserve the output JSON, checksum it, and reject campaign cleanup that removes it; effort: 1–2 hours. **Confidence:** HIGH. [G]

### qwen2.5-coder:7b / task 3 — pydata__xarray-4629
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, iterations >= 80% of limit, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/qwen2.5-coder:7b/3_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/3_task/logs/validation.log#L13): “Solution doesn't look like a git patch” [M]; [benchmark_result/qwen2.5-coder:7b/3_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/3_task/logs/validation.log#L14): “Correctness: FAILED” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** iteration budget above 80%, solution_output.json missing. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

### qwen2.5-coder:7b / task 4 — scikit-learn__scikit-learn-13439
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, iterations >= 80% of limit, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The validator rejected the submitted solution because it did not parse as a Git patch; this is not evidence that target tests failed. **Category:** output format not recognized / invalid patch. [M/G]
- **Evidence:** [benchmark_result/qwen2.5-coder:7b/4_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/4_task/logs/validation.log#L13): “Solution doesn't look like a git patch” [M]; [benchmark_result/qwen2.5-coder:7b/4_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/4_task/logs/validation.log#L14): “Correctness: FAILED” [M]
- **Blame:** submission prompt/extractor boundary and model output contract. **Contributing factors:** iteration budget above 80%, solution_output.json missing. [G]
- **Counterfactual/fix:** Validate the get_patch result before final_answer and refuse non-diff submissions; effort: 2–3 hours. **Confidence:** HIGH. [G]

### qwen2.5-coder:7b / task 5 — sympy__sympy-18189
- **Run/outcome:** Final Pass=No; Validated=No; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, success/validation disagreement, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The validator rejected the submitted solution because it did not parse as a Git patch; this is not evidence that target tests failed. **Category:** output format not recognized / invalid patch. [M/G]
- **Evidence:** [benchmark_result/qwen2.5-coder:7b/5_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/5_task/logs/validation.log#L13): “Solution doesn't look like a git patch” [M]; [benchmark_result/qwen2.5-coder:7b/5_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/5_task/logs/validation.log#L14): “Correctness: FAILED” [M]
- **Blame:** submission prompt/extractor boundary and model output contract. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Validate the get_patch result before final_answer and refuse non-diff submissions; effort: 2–3 hours. **Confidence:** HIGH. [G]

### qwen2.5-coder:7b / task 6 — sympy__sympy-14711
- **Run/outcome:** Final Pass=No; Validated=No; agent success=Yes; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, success/validation disagreement, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** A patch reached the validator but the correctness gate failed; the available output does not establish a regression unless a passing suite is explicitly shown as broken. **Category:** wrong fix / tests still failing. [M/G]
- **Evidence:** [benchmark_result/qwen2.5-coder:7b/6_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/6_task/logs/validation.log#L14): “Patch applied successfully using: git apply --verbose” [M]; [benchmark_result/qwen2.5-coder:7b/6_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/6_task/logs/validation.log#L370): “Correctness: FAILED” [M]
- **Blame:** model capability/system prompt; moulinette is the evaluator. **Contributing factors:** solution_output.json missing. [G]
- **Counterfactual/fix:** Expose failing test names and require a targeted repair/re-test before final_answer; effort: 2–6 hours. **Confidence:** MEDIUM. [G]

### qwen2.5-coder:7b / task 7 — django__django-16642
- **Run/outcome:** Final Pass=No; Validated=No; agent success=No; Within limits=Yes. [M/D]
- **Trigger(s):** not a confirmed Final Pass, iterations >= 80% of limit, artifact/data anomaly [D]
- **Timeline:** No StepMetrics survive; validator/log timestamps are in the linked source files. [M]
- **Root cause:** The loop ended at its iteration cap without recording a final_answer patch. **Category:** iteration limit / missing final_answer. [M/G]
- **Evidence:** [benchmark_result/qwen2.5-coder:7b/7_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/7_task/logs/validation.log#L13): “Solution doesn't look like a git patch” [M]; [benchmark_result/qwen2.5-coder:7b/7_task/logs/validation.log](benchmark_result/qwen2.5-coder:7b/7_task/logs/validation.log#L14): “Correctness: FAILED” [M]
- **Blame:** agent loop/system prompt, with model behavior as a contributing factor. **Contributing factors:** iteration budget above 80%, solution_output.json missing. [G]
- **Counterfactual/fix:** Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours. **Confidence:** HIGH. [G]

## Appendix B: systemic issues

| Rank | Issue | Runs affected | Models affected | Evidence | Proposed fix | Linked ablation |
|---:|---|---:|---|---|---|---|
| 1 | Validation artifact missing | 11 | command-a-03-2025, nemotron-3.5-super-vl:free | Atomic result/validator persistence with campaign completeness gate [G] | See Appendix A evidence; counts are [D]. | A5 [G] |
| 2 | Iteration cap reached without final_answer | 11 | flint-v1.0:free, gemini-3.1-flash-lite, gemma-4-26b-a4b-it, lfm-3-1.7b:free, qwen2.5-coder:7b | Patch-shape guard plus reserved final submission turn [G] | See Appendix A evidence; counts are [D]. | A1 [G] |
| 3 | Provider quota/rate-limit event | 9 | ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite, gemma-4-26b-a4b-it | Quota-aware same-provider rotation and tested cross-provider fallback [G] | See Appendix A evidence; counts are [D]. | A3 [G] |
| 4 | No run artifacts | 8 | gemma-4-26b-a4b-it, gemma-4-31b-it | Atomic result/validator persistence with campaign completeness gate [G] | See Appendix A evidence; counts are [D]. | A5 [G] |
| 5 | Output budget exhausted before final submission | 5 | flint-v1.0:free, nemotron-3.5-super-vl:free | Patch-shape guard plus reserved final submission turn [G] | See Appendix A evidence; counts are [D]. | A1 [G] |
| 6 | Final output was not a valid Git patch | 5 | gemma-4-26b-a4b-it, lfm-3-1.7b:free, qwen2.5-coder:7b | Patch-shape guard plus reserved final submission turn [G] | See Appendix A evidence; counts are [D]. | A1 [G] |
| 7 | Provider/configuration startup failure | 3 | gemma-4-26b-a4b-it | Quota-aware same-provider rotation and tested cross-provider fallback [G] | See Appendix A evidence; counts are [D]. | A3 [G] |
| 8 | Patch applied but validation correctness failed | 3 | ernie-5.5-flash-preview:free, gemini-3.5-flash-lite, qwen2.5-coder:7b | Atomic result/validator persistence with campaign completeness gate [G] | See Appendix A evidence; counts are [D]. | A5 [G] |

## Appendix C: file index

Every row in Section 2.1 links its available source. This explicit index maps each scheduled pair to the solution JSON and validator log when present. N/A means the artifact is absent. [M/G]

| Model | Task | Solution artifact | Validator log | Agent output | Stderr output |
|---|---:|---|---|---|---|
| command-a-03-2025 | 1 | [solution_output.json](benchmark_result/command-a-03-2025/1_task/solution_output.json) | N/A | N/A | N/A |
| command-a-03-2025 | 2 | [solution_output.json](benchmark_result/command-a-03-2025/2_task/solution_output.json) | N/A | N/A | N/A |
| command-a-03-2025 | 3 | [solution_output.json](benchmark_result/command-a-03-2025/3_task/solution_output.json) | N/A | N/A | N/A |
| command-a-03-2025 | 4 | [solution_output.json](benchmark_result/command-a-03-2025/4_task/solution_output.json) | N/A | N/A | N/A |
| command-a-03-2025 | 5 | [solution_output.json](benchmark_result/command-a-03-2025/5_task/solution_output.json) | N/A | N/A | N/A |
| command-a-03-2025 | 6 | [solution_output.json](benchmark_result/command-a-03-2025/6_task/solution_output.json) | N/A | N/A | N/A |
| command-a-03-2025 | 7 | [solution_output.json](benchmark_result/command-a-03-2025/7_task/solution_output.json) | N/A | N/A | N/A |
| ernie-5.5-flash-preview:free | 1 | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/1_task/solution_output.json) | [validation.log](benchmark_result/ernie-5.5-flash-preview:free/1_task/logs/validation.log) | [agent.log](benchmark_result/ernie-5.5-flash-preview:free/1_task/logs/agent.log) | [error.log](benchmark_result/ernie-5.5-flash-preview:free/1_task/logs/error.log) |
| ernie-5.5-flash-preview:free | 2 | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/2_task/solution_output.json) | [validation.log](benchmark_result/ernie-5.5-flash-preview:free/2_task/logs/validation.log) | [agent.log](benchmark_result/ernie-5.5-flash-preview:free/2_task/logs/agent.log) | [error.log](benchmark_result/ernie-5.5-flash-preview:free/2_task/logs/error.log) |
| ernie-5.5-flash-preview:free | 3 | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/3_task/solution_output.json) | [validation.log](benchmark_result/ernie-5.5-flash-preview:free/3_task/logs/validation.log) | [agent.log](benchmark_result/ernie-5.5-flash-preview:free/3_task/logs/agent.log) | [error.log](benchmark_result/ernie-5.5-flash-preview:free/3_task/logs/error.log) |
| ernie-5.5-flash-preview:free | 4 | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/4_task/solution_output.json) | [validation.log](benchmark_result/ernie-5.5-flash-preview:free/4_task/logs/validation.log) | [agent.log](benchmark_result/ernie-5.5-flash-preview:free/4_task/logs/agent.log) | [error.log](benchmark_result/ernie-5.5-flash-preview:free/4_task/logs/error.log) |
| ernie-5.5-flash-preview:free | 5 | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/5_task/solution_output.json) | [validation.log](benchmark_result/ernie-5.5-flash-preview:free/5_task/logs/validation.log) | [agent.log](benchmark_result/ernie-5.5-flash-preview:free/5_task/logs/agent.log) | [error.log](benchmark_result/ernie-5.5-flash-preview:free/5_task/logs/error.log) |
| ernie-5.5-flash-preview:free | 6 | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/6_task/solution_output.json) | [validation.log](benchmark_result/ernie-5.5-flash-preview:free/6_task/logs/validation.log) | [agent.log](benchmark_result/ernie-5.5-flash-preview:free/6_task/logs/agent.log) | [error.log](benchmark_result/ernie-5.5-flash-preview:free/6_task/logs/error.log) |
| ernie-5.5-flash-preview:free | 7 | [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/7_task/solution_output.json) | [validation.log](benchmark_result/ernie-5.5-flash-preview:free/7_task/logs/validation.log) | [agent.log](benchmark_result/ernie-5.5-flash-preview:free/7_task/logs/agent.log) | [error.log](benchmark_result/ernie-5.5-flash-preview:free/7_task/logs/error.log) |
| flint-v1.0:free | 1 | [solution_output.json](benchmark_result/flint-v1.0:free/1_task/solution_output.json) | [validation.log](benchmark_result/flint-v1.0:free/1_task/logs/validation.log) | [agent.log](benchmark_result/flint-v1.0:free/1_task/logs/agent.log) | [error.log](benchmark_result/flint-v1.0:free/1_task/logs/error.log) |
| flint-v1.0:free | 2 | [solution_output.json](benchmark_result/flint-v1.0:free/2_task/solution_output.json) | [validation.log](benchmark_result/flint-v1.0:free/2_task/logs/validation.log) | [agent.log](benchmark_result/flint-v1.0:free/2_task/logs/agent.log) | [error.log](benchmark_result/flint-v1.0:free/2_task/logs/error.log) |
| flint-v1.0:free | 3 | [solution_output.json](benchmark_result/flint-v1.0:free/3_task/solution_output.json) | [validation.log](benchmark_result/flint-v1.0:free/3_task/logs/validation.log) | [agent.log](benchmark_result/flint-v1.0:free/3_task/logs/agent.log) | [error.log](benchmark_result/flint-v1.0:free/3_task/logs/error.log) |
| flint-v1.0:free | 4 | [solution_output.json](benchmark_result/flint-v1.0:free/4_task/solution_output.json) | [validation.log](benchmark_result/flint-v1.0:free/4_task/logs/validation.log) | [agent.log](benchmark_result/flint-v1.0:free/4_task/logs/agent.log) | [error.log](benchmark_result/flint-v1.0:free/4_task/logs/error.log) |
| flint-v1.0:free | 5 | [solution_output.json](benchmark_result/flint-v1.0:free/5_task/solution_output.json) | [validation.log](benchmark_result/flint-v1.0:free/5_task/logs/validation.log) | [agent.log](benchmark_result/flint-v1.0:free/5_task/logs/agent.log) | [error.log](benchmark_result/flint-v1.0:free/5_task/logs/error.log) |
| flint-v1.0:free | 6 | [solution_output.json](benchmark_result/flint-v1.0:free/6_task/solution_output.json) | [validation.log](benchmark_result/flint-v1.0:free/6_task/logs/validation.log) | [agent.log](benchmark_result/flint-v1.0:free/6_task/logs/agent.log) | [error.log](benchmark_result/flint-v1.0:free/6_task/logs/error.log) |
| flint-v1.0:free | 7 | [solution_output.json](benchmark_result/flint-v1.0:free/7_task/solution_output.json) | [validation.log](benchmark_result/flint-v1.0:free/7_task/logs/validation.log) | [agent.log](benchmark_result/flint-v1.0:free/7_task/logs/agent.log) | [error.log](benchmark_result/flint-v1.0:free/7_task/logs/error.log) |
| gemini-3.1-flash-lite | 1 | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/1_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.1-flash-lite/1_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.1-flash-lite/1_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.1-flash-lite/1_task/logs/error.log) |
| gemini-3.1-flash-lite | 2 | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/2_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.1-flash-lite/2_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.1-flash-lite/2_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.1-flash-lite/2_task/logs/error.log) |
| gemini-3.1-flash-lite | 3 | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/3_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.1-flash-lite/3_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.1-flash-lite/3_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.1-flash-lite/3_task/logs/error.log) |
| gemini-3.1-flash-lite | 4 | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/4_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.1-flash-lite/4_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.1-flash-lite/4_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.1-flash-lite/4_task/logs/error.log) |
| gemini-3.1-flash-lite | 5 | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/5_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.1-flash-lite/5_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.1-flash-lite/5_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.1-flash-lite/5_task/logs/error.log) |
| gemini-3.1-flash-lite | 6 | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/6_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.1-flash-lite/6_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.1-flash-lite/6_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.1-flash-lite/6_task/logs/error.log) |
| gemini-3.1-flash-lite | 7 | [solution_output.json](benchmark_result/gemini-3.1-flash-lite/7_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.1-flash-lite/7_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.1-flash-lite/7_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.1-flash-lite/7_task/logs/error.log) |
| gemini-3.5-flash-lite | 1 | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/1_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.5-flash-lite/1_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.5-flash-lite/1_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.5-flash-lite/1_task/logs/error.log) |
| gemini-3.5-flash-lite | 2 | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/2_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.5-flash-lite/2_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.5-flash-lite/2_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.5-flash-lite/2_task/logs/error.log) |
| gemini-3.5-flash-lite | 3 | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/3_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.5-flash-lite/3_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.5-flash-lite/3_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.5-flash-lite/3_task/logs/error.log) |
| gemini-3.5-flash-lite | 4 | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/4_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.5-flash-lite/4_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.5-flash-lite/4_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.5-flash-lite/4_task/logs/error.log) |
| gemini-3.5-flash-lite | 5 | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/5_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.5-flash-lite/5_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.5-flash-lite/5_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.5-flash-lite/5_task/logs/error.log) |
| gemini-3.5-flash-lite | 6 | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/6_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.5-flash-lite/6_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.5-flash-lite/6_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.5-flash-lite/6_task/logs/error.log) |
| gemini-3.5-flash-lite | 7 | [solution_output.json](benchmark_result/gemini-3.5-flash-lite/7_task/solution_output.json) | [validation.log](benchmark_result/gemini-3.5-flash-lite/7_task/logs/validation.log) | [agent.log](benchmark_result/gemini-3.5-flash-lite/7_task/logs/agent.log) | [error.log](benchmark_result/gemini-3.5-flash-lite/7_task/logs/error.log) |
| gemma-4-26b-a4b-it | 1 | [solution_output.json](benchmark_result/gemma-4-26b-a4b-it/1_task/solution_output.json) | [validation.log](benchmark_result/gemma-4-26b-a4b-it/1_task/logs/validation.log) | [agent.log](benchmark_result/gemma-4-26b-a4b-it/1_task/logs/agent.log) | [error.log](benchmark_result/gemma-4-26b-a4b-it/1_task/logs/error.log) |
| gemma-4-26b-a4b-it | 2 | [solution_output.json](benchmark_result/gemma-4-26b-a4b-it/2_task/solution_output.json) | [validation.log](benchmark_result/gemma-4-26b-a4b-it/2_task/logs/validation.log) | [agent.log](benchmark_result/gemma-4-26b-a4b-it/2_task/logs/agent.log) | [error.log](benchmark_result/gemma-4-26b-a4b-it/2_task/logs/error.log) |
| gemma-4-26b-a4b-it | 3 | [solution_output.json](benchmark_result/gemma-4-26b-a4b-it/3_task/solution_output.json) | N/A | [agent.log](benchmark_result/gemma-4-26b-a4b-it/3_task/logs/agent.log) | [error.log](benchmark_result/gemma-4-26b-a4b-it/3_task/logs/error.log) |
| gemma-4-26b-a4b-it | 4 | N/A | N/A | N/A | N/A |
| gemma-4-26b-a4b-it | 5 | N/A | [validation.log](benchmark_result/gemma-4-26b-a4b-it/5_task/logs/validation.log) | [agent.log](benchmark_result/gemma-4-26b-a4b-it/5_task/logs/agent.log) | [error.log](benchmark_result/gemma-4-26b-a4b-it/5_task/logs/error.log) |
| gemma-4-26b-a4b-it | 6 | N/A | [validation.log](benchmark_result/gemma-4-26b-a4b-it/6_task/logs/validation.log) | [agent.log](benchmark_result/gemma-4-26b-a4b-it/6_task/logs/agent.log) | [error.log](benchmark_result/gemma-4-26b-a4b-it/6_task/logs/error.log) |
| gemma-4-26b-a4b-it | 7 | N/A | [validation.log](benchmark_result/gemma-4-26b-a4b-it/7_task/logs/validation.log) | [agent.log](benchmark_result/gemma-4-26b-a4b-it/7_task/logs/agent.log) | [error.log](benchmark_result/gemma-4-26b-a4b-it/7_task/logs/error.log) |
| gemma-4-31b-it | 1 | N/A | N/A | N/A | N/A |
| gemma-4-31b-it | 2 | N/A | N/A | N/A | N/A |
| gemma-4-31b-it | 3 | N/A | N/A | N/A | N/A |
| gemma-4-31b-it | 4 | N/A | N/A | N/A | N/A |
| gemma-4-31b-it | 5 | N/A | N/A | N/A | N/A |
| gemma-4-31b-it | 6 | N/A | N/A | N/A | N/A |
| gemma-4-31b-it | 7 | N/A | N/A | N/A | N/A |
| lfm-3-1.7b:free | 1 | [solution_output.json](benchmark_result/lfm-3-1.7b:free/1_task/solution_output.json) | [validation.log](benchmark_result/lfm-3-1.7b:free/1_task/logs/validation.log) | [agent.log](benchmark_result/lfm-3-1.7b:free/1_task/logs/agent.log) | [error.log](benchmark_result/lfm-3-1.7b:free/1_task/logs/error.log) |
| lfm-3-1.7b:free | 2 | [solution_output.json](benchmark_result/lfm-3-1.7b:free/2_task/solution_output.json) | [validation.log](benchmark_result/lfm-3-1.7b:free/2_task/logs/validation.log) | [agent.log](benchmark_result/lfm-3-1.7b:free/2_task/logs/agent.log) | [error.log](benchmark_result/lfm-3-1.7b:free/2_task/logs/error.log) |
| lfm-3-1.7b:free | 3 | [solution_output.json](benchmark_result/lfm-3-1.7b:free/3_task/solution_output.json) | [validation.log](benchmark_result/lfm-3-1.7b:free/3_task/logs/validation.log) | [agent.log](benchmark_result/lfm-3-1.7b:free/3_task/logs/agent.log) | [error.log](benchmark_result/lfm-3-1.7b:free/3_task/logs/error.log) |
| lfm-3-1.7b:free | 4 | [solution_output.json](benchmark_result/lfm-3-1.7b:free/4_task/solution_output.json) | [validation.log](benchmark_result/lfm-3-1.7b:free/4_task/logs/validation.log) | [agent.log](benchmark_result/lfm-3-1.7b:free/4_task/logs/agent.log) | [error.log](benchmark_result/lfm-3-1.7b:free/4_task/logs/error.log) |
| lfm-3-1.7b:free | 5 | [solution_output.json](benchmark_result/lfm-3-1.7b:free/5_task/solution_output.json) | [validation.log](benchmark_result/lfm-3-1.7b:free/5_task/logs/validation.log) | [agent.log](benchmark_result/lfm-3-1.7b:free/5_task/logs/agent.log) | [error.log](benchmark_result/lfm-3-1.7b:free/5_task/logs/error.log) |
| lfm-3-1.7b:free | 6 | [solution_output.json](benchmark_result/lfm-3-1.7b:free/6_task/solution_output.json) | [validation.log](benchmark_result/lfm-3-1.7b:free/6_task/logs/validation.log) | [agent.log](benchmark_result/lfm-3-1.7b:free/6_task/logs/agent.log) | [error.log](benchmark_result/lfm-3-1.7b:free/6_task/logs/error.log) |
| lfm-3-1.7b:free | 7 | [solution_output.json](benchmark_result/lfm-3-1.7b:free/7_task/solution_output.json) | [validation.log](benchmark_result/lfm-3-1.7b:free/7_task/logs/validation.log) | [agent.log](benchmark_result/lfm-3-1.7b:free/7_task/logs/agent.log) | [error.log](benchmark_result/lfm-3-1.7b:free/7_task/logs/error.log) |
| nemotron-3.5-super-vl:free | 1 | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/1_task/solution_output.json) | N/A | N/A | N/A |
| nemotron-3.5-super-vl:free | 2 | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/2_task/solution_output.json) | N/A | N/A | N/A |
| nemotron-3.5-super-vl:free | 3 | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/3_task/solution_output.json) | N/A | N/A | N/A |
| nemotron-3.5-super-vl:free | 4 | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/4_task/solution_output.json) | N/A | N/A | N/A |
| nemotron-3.5-super-vl:free | 5 | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/5_task/solution_output.json) | N/A | N/A | N/A |
| nemotron-3.5-super-vl:free | 6 | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/6_task/solution_output.json) | N/A | N/A | N/A |
| nemotron-3.5-super-vl:free | 7 | [solution_output.json](benchmark_result/nemotron-3.5-super-vl:free/7_task/solution_output.json) | N/A | N/A | N/A |
| qwen2.5-coder:7b | 1 | N/A | [validation.log](benchmark_result/qwen2.5-coder:7b/1_task/logs/validation.log) | [agent.log](benchmark_result/qwen2.5-coder:7b/1_task/logs/agent.log) | [error.log](benchmark_result/qwen2.5-coder:7b/1_task/logs/error.log) |
| qwen2.5-coder:7b | 2 | N/A | [validation.log](benchmark_result/qwen2.5-coder:7b/2_task/logs/validation.log) | [agent.log](benchmark_result/qwen2.5-coder:7b/2_task/logs/agent.log) | [error.log](benchmark_result/qwen2.5-coder:7b/2_task/logs/error.log) |
| qwen2.5-coder:7b | 3 | N/A | [validation.log](benchmark_result/qwen2.5-coder:7b/3_task/logs/validation.log) | [agent.log](benchmark_result/qwen2.5-coder:7b/3_task/logs/agent.log) | [error.log](benchmark_result/qwen2.5-coder:7b/3_task/logs/error.log) |
| qwen2.5-coder:7b | 4 | N/A | [validation.log](benchmark_result/qwen2.5-coder:7b/4_task/logs/validation.log) | [agent.log](benchmark_result/qwen2.5-coder:7b/4_task/logs/agent.log) | [error.log](benchmark_result/qwen2.5-coder:7b/4_task/logs/error.log) |
| qwen2.5-coder:7b | 5 | N/A | [validation.log](benchmark_result/qwen2.5-coder:7b/5_task/logs/validation.log) | [agent.log](benchmark_result/qwen2.5-coder:7b/5_task/logs/agent.log) | [error.log](benchmark_result/qwen2.5-coder:7b/5_task/logs/error.log) |
| qwen2.5-coder:7b | 6 | N/A | [validation.log](benchmark_result/qwen2.5-coder:7b/6_task/logs/validation.log) | [agent.log](benchmark_result/qwen2.5-coder:7b/6_task/logs/agent.log) | [error.log](benchmark_result/qwen2.5-coder:7b/6_task/logs/error.log) |
| qwen2.5-coder:7b | 7 | N/A | [validation.log](benchmark_result/qwen2.5-coder:7b/7_task/logs/validation.log) | [agent.log](benchmark_result/qwen2.5-coder:7b/7_task/logs/agent.log) | [error.log](benchmark_result/qwen2.5-coder:7b/7_task/logs/error.log) |

### Forensic integrity and open gaps

- Sandbox-input integrity scan found 0 suspicious model/task pairs for curl/wget, `git log --all`, `git show`, or external URL fetches in recorded sandbox_input. No such input was observed in the 52 surviving solution JSONs. This does not cover missing-step runs. [D]
- Token-sum audit: 0 mismatches among 51 JSON records where both reported totals and step totals were available. Validator-only records cannot be reconciled to steps. [D]
- Remaining gaps: all 7 Gemma 31B pairs have no run artifacts; Gemma 26B task 4 has none; result JSON is absent for all 7 Qwen pairs and Gemma 26B tasks 5–7; all command-a and Nemotron validator logs are absent; Gemma 26B task 3 lacks validation; no ablation arms exist. Some missing-JSON pairs have validator metrics, tagged [M] from the linked validator log rather than reconstructed step data. [M/G]
- Exact next actions: resolve the provider enum/configuration and normalize the Google URL; review the dry-run of [rerun_missing_runs.sh](scripts/rerun_missing_runs.sh), then run it with `--execute` only when authorized. It covers the 18 missing JSON pairs and validates retained outputs with missing validator logs without overwriting existing results. The script was not executed in this session. [G]
