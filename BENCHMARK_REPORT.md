# Agent Smith — SWE-bench Verified Benchmark Report

## 1. Setup

### 1.1 Models & providers

| Model | Provider | api_url | Free tier | Hosted/local
|---|---|---|---|---|
| command-a-03-2025 | Cohere | https://api.cohere.ai/compatibility/v1 | Yes | API
| ernie-5.5-flash-preview:free | OpenRouter | https://openrouter.ai/api/v1 | Yes | API
| flint-v1.0:free | OpenRouter | https://openrouter.ai/api/v1 | Yes | API
| gemini-3.1-flash-lite | Google | https://generativelanguage.googleapis.com/v1beta/openai | Yes | API
| gemini-3.5-flash-lite | Google | https://generativelanguage.googleapis.com/v1beta/openai | Yes | API
| gemma-4-26b-a4b-it | Google | https://generativelanguage.googleapis.com/v1beta/openai | Yes | API
| gemma-4-31b-it | Google (config fragment only) |https://generativelanguage.googleapis.com/v1beta/openai | Yes | API
| lfm-3-1.7b:free | OpenRouter | https://openrouter.ai/api/v1 | Yes | API
| nemotron-3.5-super-vl:free | OpenRouter | https://openrouter.ai/api/v1 | Yes | API
| qwen2.5-coder:7b | Ollama/local (config fragment only) | N/A | Yes | Local endpoint

### 1.2 Tasks

| # | Instance | Repository | One-line bug summary | Difficulty indicator |
|---:|---|---|---|---|
| 1 | [django__django-11066](tasks/1_swebench_task.json) | django/django | Django RenameContentType saves on the migration's selected database. | 5/8 known Final Pass; 2 N/A out of 10 expected |
| 2 | [sympy__sympy-13480](tasks/2_swebench_task.json) | sympy/sympy | SymPy coth substitution hits a typo/NameError for selected integer arguments. | 7/8 known Final Pass; 2 N/A out of 10 expected |
| 3 | [pydata__xarray-4629](tasks/3_swebench_task.json) | pydata/xarray | xarray merge(combine_attrs='override') aliases source attrs instead of copying. | 5/7 known Final Pass; 3 N/A out of 10 expected |
| 4 | [scikit-learn__scikit-learn-13439](tasks/4_swebench_task.json) | scikit-learn/scikit-learn | scikit-learn Pipeline lacks __len__ for its sequence-like indexing API. | 4/7 known Final Pass; 3 N/A out of 10 expected |
| 5 | [sympy__sympy-18189](tasks/5_swebench_task.json) | sympy/sympy | SymPy diophantine(permute=True) loses solutions when symbol order changes. | 5/8 known Final Pass; 2 N/A out of 10 expected |
| 6 | [sympy__sympy-14711](tasks/6_swebench_task.json) | sympy/sympy | SymPy Vector addition rejects the additive identity zero. | 2/8 known Final Pass; 2 N/A out of 10 expected |
| 7 | [django__django-16642](tasks/7_swebench_task.json) | django/django | Django FileResponse guesses the wrong MIME type for .Z and .br extensions. | 1/8 known Final Pass; 2 N/A out of 10 expected |

**A-posteriori selection rationale :** the selected panel spans Django, SymPy, xarray, and scikit-learn and exercises database routing symbolic math, metadata aliasing, and estimator API behavior.

### 1.3 Agent configuration

- SWE-bench limits: 30 iterations, 300000 input tokens, 10000 output tokens, 900 seconds; temperature 0.0.
- Stop sequence: none active; the `stop` field for `<end_code>` is commented out in the request schema.
- Extractor: We decided to restrict only on python code block.
- Prompt: `Writer.SYSTEM_TEMPLATE`; the saved prompt SHA-256 values across JSON records: a094957bdd14c08921690e5dc252643ed257b1fdbd723e4ac77006ea6adb4b03.
- Sandbox: Python imports restricted by [sandbox_template.json](sandbox_template.json), filesystem allowlist `/testbed` and `/tmp/agent`, 30-second tool execution cap and 512 MB memory cap.
- Key rotation/retries: same-provider key rotation exists in `LLMClient`; code switches on 401/402 and rotates after repeated transient retries. No cross-provider fallback is implemented; key identity/effectiveness is not instrumented.


### 1.4 Protocol

- Intended design: one run for each of 10 models × 7 tasks = 70 pairs.
- Final Pass = moulinette Validated AND Within limits.

### 1.5 Reproducibility

run a task within tasks directory :

with command:
```
uv run python -m agent_swebench \
  --task-file [the_task_you_choose] \
  --output swebench_solution.json \
  --model-name [selected_model] \
  --provider-url [selected_provider] 
```

then run moulinette on it:
```
make validate-swebench # with your selected task
```

## 2. Results

### 2.1 Full 10 × 7 table

Final Pass is N/A if evidence cannot determine it. Per-run tokens are exact values from JSON or a validator log; validation-only rows are explicitly marked. [M/D]

| Model | Task | Final Pass | Validated | Agent success | Within limits | Iterations | Input tokens | Output tokens | Wall time (s) | Failure category | Source file | Provenance |
|---|---:|:---:|:---:|:---:|:---:|---:|---:|---:|---:|---|---|---|
| command-a-03-2025 | 1 | Yes | Yes | Yes | Yes | 6 | 28635 | 423 | 117.54 | pass |
| command-a-03-2025 | 2 | Yes | Yes | Yes | Yes | 6 | 19509 | 324 | 120.34 | pass |
| command-a-03-2025 | 3 | Yes | Yes | Yes | Yes | 7 | 59072 | 580 | 146.90 | pass | 
| command-a-03-2025 | 4 | Yes | Yes | Yes | Yes | 6 | 47827 | 707 | 140.12 | pass |
| command-a-03-2025 | 5 | Yes | Yes | Yes | Yes | 4 | 23944 | 396 | 122.44 | pass |
| command-a-03-2025 | 6 | No | No | Yes | Yes | 13 | 75099 | 5793 | 377.89 | wrong fix: NameError in submitted patch |
| command-a-03-2025 | 7 | No | No | Yes | Yes | 11 | 39412 | 1351 | 230.36 | wrong fix: MIME mapping |
| ernie-5.5-flash-preview:free | 1 | Yes | Yes | Yes | Yes | 5 | 20071 | 141 | 66.84 | pass |
| ernie-5.5-flash-preview:free | 2 | Yes | Yes | Yes | Yes | 7 | 19046 | 236 | 113.50 | pass |
| ernie-5.5-flash-preview:free | 3 | Yes | Yes | Yes | Yes | 5 | 18382 | 256 | 153.16 | pass |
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



### 2.2 Failure analysis

Automated candidate matching was followed by diagnosis from the available agent/error/validation logs and step evidence. Signature matches alone are not treated as causes; categories below retain explicit unknowns.

| Model | Provider/infra | Agent/system | Model/correctness | Data/validation unknown |
|---|---:|---:|---:|---:|
| command-a-03-2025 | 0 | 0 | 2 | 0 |
| ernie-5.5-flash-preview:free | 2 | 0 | 1 | 0 |
| flint-v1.0:free | 4 | 3 | 0 | 0 |
| gemini-3.1-flash-lite | 2 | 1 | 0 | 0 |
| gemini-3.5-flash-lite | 1 | 0 | 1 | 0 |
| gemma-4-26b-a4b-it | 4 | 2 | 0 | 1 |
| gemma-4-31b-it | 0 | 0 | 0 | 7 |
| lfm-3-1.7b:free | 0 | 7 | 0 | 0 |
| nemotron-3.5-super-vl:free | 0 | 3 | 0 | 4 |
| qwen2.5-coder:7b | 0 | 5 | 1 | 1 |


| Root cause | Run records | Models affected | Classification / evidence summary |
|---|---:|---:|---|
| Validation artifact missing | 4 | nemotron-3.5-super-vl:free | The seven command-a validator logs are present; remaining count is retained from the existing cross-model audit. |
| Iteration cap reached without final_answer | 11 | flint-v1.0:free, gemini-3.1-flash-lite, gemma-4-26b-a4b-it, lfm-3-1.7b:free, qwen2.5-coder:7b | Grouped from linked logs/results; see Appendix A for pair-level evidence. |
| Provider quota/rate-limit event | 9 | ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite, gemma-4-26b-a4b-it | Grouped from linked logs/results; see Appendix A for pair-level evidence. |
| No run artifacts | 8 | gemma-4-26b-a4b-it, gemma-4-31b-it | Grouped from linked logs/results; see Appendix A for pair-level evidence. |
| Output budget exhausted before final submission | 5 | flint-v1.0:free, nemotron-3.5-super-vl:free | Grouped from linked logs/results; see Appendix A for pair-level evidence. |
| Final output was not a valid Git patch | 5 | gemma-4-26b-a4b-it, lfm-3-1.7b:free, qwen2.5-coder:7b | Grouped from linked logs/results; see Appendix A for pair-level evidence. |
| Patch applied but validation correctness failed | 5 | command-a-03-2025, ernie-5.5-flash-preview:free, gemini-3.5-flash-lite, qwen2.5-coder:7b | Two command-a patches were applied but failed correctness: undefined `sympy` in task 6 and an incorrect `.tar.Z` MIME mapping in task 7. |
| Provider/configuration startup failure | 3 | gemma-4-26b-a4b-it | Grouped from linked logs/results; see Appendix A for pair-level evidence. |
| Transient provider errors recovered | 1 | gemini-3.1-flash-lite | Grouped from linked logs/results; see Appendix A for pair-level evidence. |
| Solution JSON missing after validator PASS | 1 | qwen2.5-coder:7b | Grouped from linked logs/results; see Appendix A for pair-level evidence. |

### 2.3 Cost and efficiency

- Nominal paid cost: $0 under the mission's free-tier-only assumption.
- Other 6/7 models use more tokens; the 4/7 and 1/7 models use no fewer tokens per solved task. This ignores provider availability and therefore is not a pipeline recommendation by itself.

### 2.4 Visualizations

- Model × task heatmap: [figures/model_task_heatmap.svg](figures/model_task_heatmap.svg). Gray=N/A; green=Final Pass; red=known non-pass. Source: generated from runs.json [D].
- Success rates and 95% Wilson intervals: [figures/success_rate_wilson.svg](figures/success_rate_wilson.svg). Source: model aggregates [D].
- Tokens versus outcome: [figures/tokens_vs_success.svg](figures/tokens_vs_success.svg). Green=pass, red=known fail; token axis is log-like in SVG positioning. Source: exact per-run totals [M/D].
- Iteration distribution: [figures/iteration_distribution.svg](figures/iteration_distribution.svg). Each dot is a measured run/validator record, x-axis 0–30 iterations; missing values omitted. Source: runs.json [M/D].
- Failure/outcome categories: [figures/failure_cause_stacked.svg](figures/failure_cause_stacked.svg). Heuristic categories include unknowns and are not causal estimates. Source: run classification [D/G].
- Provider reliability: [figures/provider_reliability.svg](figures/provider_reliability.svg). Availability is an instrumentation-derived response/attempt proxy; see Section 3. Source: provider aggregates [D].

## 3. Provider reliability

`request_time_ms` measures the entire client call, including retry/backoff delays; successful StepMetrics responses divided by total_requests is an accepted-response/attempt proxy.

| Provider | Models with observed endpoints | API URL(s) | Mean / median / p95 request time (ms) | Retries | Errors 401/403/404/429/5xx/timeouts | Accepted responses / attempts | Availability proxy | Tasks with solution | Tasks with no retry/error evidence |
|---|---|---|---:|---:|---|---:|---:|---:|---:|
| Cohere | command-a-03-2025 | https://api.cohere.ai/compatibility/v1 | 5587.39 / 3168.15 / 17204.55 | 0 | 0/0/0/0/0/0 | 53 / 53 | 100.0% | 7 | 7 |
| Google | gemini-3.1-flash-lite, gemini-3.5-flash-lite, gemma-4-26b-a4b-it | https://generativelanguage.googleapis.com/v1beta/openai | 7969.65 / 2045.86 / 47036.46 | 41 | 0/0/0/14/17/0 | 201 / 247 | 81.4% | 17 | 10 |
| Ollama/local endpoint | qwen2.5-coder:7b | http://127.0.0.1:35893 | N/A / N/A / N/A | 0 | 0/0/0/0/0/0 | 0 / 0 | N/A | 0 | 0 |
| OpenRouter | ernie-5.5-flash-preview:free, flint-v1.0:free, lfm-3-1.7b:free, nemotron-3.5-super-vl:free | https://openrouter.ai/api/v1 | 8002.24 / 1257.55 / 52914.05 | 205 | 0/0/0/175/0/0 | 347 / 563 | 61.6% | 28 | 4 |


## 4. Intermediary metrics

Measurement:
- M1 uses final-patch file paths (`+++ b/...`) and the first matching `read_file`/`edit_file` call in sandbox_input; normalized step = step / iterations.
- M2 compares numeric failing-test counts across first and later `run_tests` observations. The tool usually returns only exit status and a generic success sentence, so numeric failure deltas cannot be recovered; M2 is N/A where counts are not present.
- M3 is the difference between the first passing `run_tests` step and the final_answer step. Metrics require surviving steps; validation-only records are not silently reconstructed.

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

Three argued insights :
1. For command-a alone, M1 first-edit steps were 3, 3, 4, 3, 1, 3, and 5 (median 3); the five passes and two failures overlap, so edit timing alone did not separate outcomes in this small panel.
2. M3 is measurable for 25 runs and has median 2 iterations after tests first pass (20 successful, 2 failed, 3 unknown outcome). Models often do extra work after a green test signal; a bounded finalization reserve is a plausible improvement, not a measured gain.
3. Among complete JSON traces, Final Pass was 21/23 known outcomes for runs that called run_tests at least once, versus 2/14 known outcomes without a recorded test call. This is a strong descriptive association but likely reverse-causal/selection-biased (successful agents are more likely to test); it cannot show that adding a test call alone improves pass rate. M2 numeric failure reductions remain unavailable in these tool outputs.

## 5. Ablation study

The five files in the cache directory represent five runs using the same model (baidu/ernie-5.5-flash-preview:free), provider (OpenRouter), and task (`django__django-13551`). The first run is the baseline; each of the next three changes one setting; the last combines all three changes. Each configuration was run once.

Percent changes are relative to the baseline. Total time includes provider calls and any retries, so retry counts are shown alongside request counts.

| Configuration | Setting | Iterations | Input tokens (Δ) | Output tokens (Δ) | Time (s, Δ) | Requests / retries |
|---|---|---:|---:|---:|---:|---:|
| Baseline | Default settings | 16 | 120,784 (—) | 4,040 (—) | 268.41 (—) | 25 / 9 |
| Ablation 1 | `MAX_READ_LINES`: 500 → 200 | 11 (−31.3%) | 36,534 (−69.8%) | 1,475 (−63.5%) | 95.06 (−64.6%) | 17 / 6 |
| Ablation 2 | `MAX_OUTPUT_CHARS`: 4,000 → 2,000 | 17 (+6.3%) | 83,927 (−30.5%) | 1,203 (−70.2%) | 80.27 (−70.1%) | 21 / 4 |
| Ablation 3 | Shortened system prompt | 9 (−43.8%) | 23,175 (−80.8%) | 718 (−82.2%) | 58.47 (−78.2%) | 13 / 4 |
| Combined ablations | All three settings above | 9 (−43.8%) | 24,148 (−79.8%) | 474 (−88.3%) | 67.53 (−74.8%) | 14 / 5 |

**Observed results.** All five records show `success=true`; each contains a `run_tests()` call with exit code 0 and a submitted patch. All patches add the email address to the token hash value. Moulinette then validated all five patches as `RESOLVED_FULL`, with metrics within limits; all five are Final Passes for this task. The validation summary is in [cache/ablation_moulinette_results.md](cache/ablation_moulinette_results.md). Run sources: [baseline](cache/base_solution.json), [reduced MAX_READ_LINES](cache/max_read_line_solution.json), [reduced MAX_OUTPUT_CHARS](cache/max_output_solution.json), [shortened system prompt](cache/system_prompt_solution.json), [combined settings](cache/all_in.json).

On this task, each individual ablation is associated with fewer tokens and lower measured time than the baseline. Reducing `MAX_READ_LINES` has the largest input-token reduction among the individual ablations; the shortened prompt has the lowest input-token count and shortest measured time. The combined settings reduce output tokens further (474, or −88.3%), but do not outperform the shortened prompt alone on input tokens or time: they use 973 more input tokens and take 9.06 seconds longer. Reducing `MAX_OUTPUT_CHARS` lowers output tokens, but this run takes one more iteration than the baseline.

**Limitations.** This is an exploratory comparison, not a robust estimate of causal effects: there is one run per configuration and only one task, with no repetitions. Although all five patches passed Moulinette, generation variability and provider retries may affect tokens, iteration counts, and elapsed time; notably, some runs had an initial submission-call error before a later successful retry. Repeat each configuration across multiple tasks and multiple runs per task before drawing generalizable conclusions.

## 6. Conclusions

- **Primary candidate:** `gemini-3.5-flash-lite` — 6/7 confirmed passes, lowest mean task wall time among complete validated panels (23.44 s), Google response/attempt proxy 81.4%.
- **Fallback candidate:** `ernie-5.5-flash-preview:free` — 6/7, best observed token efficiency (22,173.33 tokens/solved task) and an independent provider, but OpenRouter reliability is weaker (61.6% response/attempt proxy, 205 retries across its four models). Use only with a tested quota/key plan.
- `gemini-3.1-flash-lite` also scores 6/7 but averages 122,906.33 tokens per solved task; dominated on this observed success/token view by Ernie.
- `command-a-03-2025` is now a fully validated 5/7 candidate, with two model/patch correctness failures and no recorded provider retries; retain it as a credible Cohere option, but below the observed 6/7 leaders on this seven-task panel. `nemotron-3.5-super-vl:free` has incomplete validation evidence in the existing report; do not infer its outcome from agent success alone. `gemma-4-31b-it` has no run artifacts. `gemma-4-26b-a4b-it` has incomplete records and provider/configuration failures. `qwen2.5-coder:7b` has validator evidence but no solution JSON; keep token/request and step-level claims provisional pending artifact recovery.
- `lfm-3-1.7b:free` has 0/7 confirmed passes and consistently reaches 30 iterations on six tasks, but OpenRouter quota/retry pressure is a confounder; pause pending a quota-controlled comparison rather than labeling this purely model capability. `flint-v1.0:free` has 4/7 and repeated 429s; retain only as a quota-sensitive fallback candidate.
- Evaluation-day provider plan: use Google/Gemini as primary and a separately provisioned OpenRouter model as fallback only after implementing cross-provider routing. Keep multiple provider keys, preflight endpoint normalization, log only key indices (never values), and stop retries on shared quota exhaustion. Current code rotates keys only within provider.
- Highest-payoff fixes: (1) resolve provider URL/config merge conflicts and add preflight plus atomic artifact retention; (2) enforce patch-shape validation and a reserved final_answer turn; (3) use quota-aware retry/key rotation and explicit provider fallback. These are hypotheses informed by the recurring evidence, not measured interventions.
- Limitations: seven heterogeneous tasks, one nominal run per pair, free-tier quota variability, and mismatch between these seven tasks and the exam's fixed six-task pool. Section 5 adds five cached, Moulinette-validated single-run observations on one separate task (5/5 Final Pass); they do not establish a generalizable ablation effect.
- Original insight: provider reliability and result-artifact integrity materially affect the apparent model ranking; an unvalidated `success=true` must not drive model selection.

