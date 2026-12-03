# MISSION

You are an LLM evaluation engineer. Write `BENCHMARK_REPORT.md` (at the repository root, **in English**) for the 42 project "Agent Smith": a Thought → Code → Observation code agent with a Python sandbox, an MCP server and SWE-bench Verified tasks, running on free tiers only.

The report relies on my REAL results: 10 models × 7 SWE-bench tasks = 70 runs. Your job has two parts:
1. Produce a report that satisfies every expectation of the subject, filling every gap with legitimate content (see section 2).
2. Perform a forensic analysis of the logs of every run to explain exactly what went wrong in each failure (see Phase 2).

Grading targets:
- Satisfy every mandatory criterion (the report FAILS if any is missing: <5 models, <3 tasks, token counts, provider reliability, intermediary metrics, or ablation).
- Aim for 5/5 on depth: 10+ models, 7+ tasks, visualizations, systematic ablation, cost analysis, reproducibility details, novel insights.

---

# 1. AVAILABLE DATA

Layout:
- `benchmark_result/<model>/<N>_task/logs/{agent.log, error.log, validation.log}` and `solution_output.json` (N = 1..7)
- `tasks/<N>_swebench_task.json` (instance_id, repo, problem_statement, docker_image, eval_script, hints_text)
- `models.json`, `swebench_config.json`, `sandbox_template.json`, `benchmark.py`, `cache/`
- `student/` (agent code), `sandbox/`, `mcp_tools_swebench.py`, `moulinette/`
- `archives/` (improvement.md, benchmark_prompt.md, road_map.txt, readme_BAF.md…), `evaluations/`, git history

The 10 models:
command-a-03-2025, ernie-5.5-flash-preview:free, flint-v1.0:free, gemini-3.1-flash-lite, gemini-3.5-flash-lite, gemma-4-26b-a4b-it, gemma-4-31b-it, lfm-3-1.7b:free, nemotron-3.5-super-vl:free, qwen2.5-coder:7b.

Providers: derive them from `api_url` (per step in solution_output.json) and from `models.json`. At least 2 distinct providers are required.

Likely gaps (verify): no `solution_output.json` for gemma-4-26b-a4b-it (tasks 4 to 7), gemma-4-31b-it (all tasks) and qwen2.5-coder:7b (all tasks).

`solution_output.json` schema (SolutionOutput): task_id, benchmark, success, solution, iterations, total_requests, total_input_tokens, total_output_tokens, total_time_seconds, steps[], system_prompt, error, timestamp. Each step (StepMetrics): step, input_tokens, output_tokens, request_time_ms, timestamp, api_url, model_name, llm_output, sandbox_input, sandbox_output, retries.

Exam limits for SWE-bench: ≤ 30 iterations, ≤ 300,000 input tokens, ≤ 10,000 output tokens (reasoning tokens included), ≤ 900 s. Exceeding any limit = task failure.

---

# 2. DATA PROVENANCE RULES (replaces "no invention" with "generate, but never fabricate measurements")

Every table, figure and claim in the report carries a provenance tag:
- **[M] Measured**: read directly from solution_output.json, logs or validation.log.
- **[D] Derived**: computed by a script from [M] data (means, medians, CI, M1-M3, exam pass probability, failure counts).
- **[G] Generated**: written by you: interpretation, root-cause diagnoses, hypotheses, protocols, recommendations, scripts, figures.
- **[R] Re-run**: produced by NEW, REAL executions of my actual agent that you launch yourself (if you have the tools, Docker, and the keys in `.env`). The new solution_output.json files must be saved in the repo and cited.

**You must close every gap relative to the subject's expectations using [D], [G] or [R].**
**You may NOT close a gap with invented measurements**: no made-up pass/fail, tokens, iterations, times, retries, availability figures, ablation results or intermediary metrics. The reviewer cross-checks the report against the real solution.json files, and fabricated values are treated as cheating (grade 0). If a number cannot be [M], [D] or [R], write "N/A: <reason>" and deliver the script or command that would produce it.

Gap-filling playbook:
- **Missing run** (no solution_output.json): (1) diagnose the cause from the logs [G]; (2) if you can legitimately re-run it, do so [R] with the unchanged agent and report both the failed attempt and the re-run; (3) otherwise mark "N/A", classify it (infra / agent bug / model), and give me the exact command to run.
- **Missing ablations**: design at least 3 [G], write the harness (e.g. `scripts/run_ablation.sh` + config flags), run them [R] if possible (same model, same tasks, one factor changed, before/after). If you cannot run them, deliver the harness, the protocol and an EMPTY results template; do not fill the numbers.
- **Missing task-selection rationale**: derive a data-based justification [D/G] (repo diversity, problem size, difficulty observed across models). If the original reasoning isn't documented, write it as an a-posteriori justification, label it as such, and ask me to confirm. Never claim a past decision I did not make.
- **Missing intermediary metrics**: compute M1-M3 from the step data [D]. If a run has no steps, N/A.
- **Missing cost data**: compute efficiency metrics [D] (tokens and requests per solved task). Theoretical cost only with public prices that I provide.
- **Missing visualizations / tables / prose / scripts / reproducibility notes**: generate them.

Other integrity rules:
1. Every number is traceable: add the source file path to each row of the results table. A reviewer will pick a random solution.json and check token counts, task_id and populated sandbox_input/sandbox_output.
2. Tokens are exact, never rounded or estimated. Verify that total_input_tokens = sum of per-step input_tokens (same for output); flag inconsistencies.
3. Distinguish: `success` (agent believes it solved), **Validated** (moulinette validates, per validation.log), **Within limits** (all 4 limits respected). **Final Pass = Validated AND Within limits.** Flag false positives and "validated but over limits".
4. Separate model failure from infrastructure failure and from agent-code failure. Never blame a model for a quota, a provider outage or a bug in my agent.
5. No API key or secret anywhere in the report or in log excerpts (redact them; env variable names only).
6. Flag any sign of cheating in sandbox_input (curl/wget to GitHub, `git log --all`, `git show` of fix commits, external URL fetches). A single case = grade 0, so say it clearly if any exists.
7. The files are named `solution_output.json`; the grading scale says `solution.json`. State this equivalence.
8. Include a short "Data provenance & AI usage" paragraph stating which parts are [M]/[D]/[G]/[R] and that the report was drafted with AI assistance and reviewed by me.

---

# 3. METHOD (in this order)

**Phase 0: inventory.** List the 70 (model, task) pairs and what exists for each. Read a few logs to learn their formats. Ask me your questions about ambiguous data BEFORE writing, but continue working on everything that doesn't depend on my answers.

**Phase 1: extraction.** Write a reproducible Python 3.10 script (`scripts/aggregate_benchmark.py`, stdlib + matplotlib) that walks benchmark_result/, parses solution_output.json and logs, and outputs a complete table (CSV/JSON): one row per (model, task) plus aggregates. It generates the figures. It must be re-runnable and referenced in the report.

**Phase 2: log forensics (every failure, no exceptions).**
Scope: every run that is not a clean Final Pass, i.e. Final Pass = false, missing solution_output.json, success ≠ Validated, a non-null `error` field, retries > 0, any limit above 80% usage, or any anomaly. Also skim the successful runs for lucky or suspicious passes.

Step 2a, automated first pass: write `scripts/log_forensics.py` that scans agent.log, error.log, validation.log and the steps, and tags each run with candidate error signatures by regex (HTTP 401/403/404/429/5xx, "context length", "rate limit", "quota", timeouts, tracebacks, "no code block", "SyntaxError", blocked import/path, "old_str not found", Docker pull/start/cleanup errors, empty patch, patch-apply failure, FAIL_TO_PASS / PASS_TO_PASS failures). Do not trust the regex alone.

Step 2b, manual reading: for each flagged run, actually read the logs and the step content (llm_output, sandbox_input, sandbox_output, error) and write a post-mortem record:
- **Run**: model, task, outcome (+ validation result)
- **Timeline**: ≤ 5 key events with step numbers and timestamps (first tool call, first edit, first run_tests, point of failure, end)
- **Root cause**: one sentence, plus a category: provider/quota/infra, model capability, output format not recognized by the extractor, hallucinated observation (missing stop sequence), infinite/repeated loop, edit failure, syntax/lint error, sandbox violation, MCP tool bug, Docker issue, iteration limit, token limit, 900 s timeout, premature or missing final_answer, empty or invalid patch, wrong fix (target tests still failing), regression (previously passing tests broken), crash
- **Evidence**: file path + line number or step number + a verbatim excerpt of ≤ 3 lines (secrets redacted)
- **Blame**: model / system prompt / extractor / MCP tools / sandbox / Docker / provider / moulinette / config
- **Contributing factors**
- **Counterfactual and fix**: what concrete change to my agent or setup would have changed the outcome, with a rough effort estimate
- **Confidence**: LOW / MEDIUM / HIGH

For runs with no solution_output.json, determine precisely why (crash before writing, killed by timeout, quota exhaustion, model not found, container failure, etc.) and whether the same cause explains the other missing runs of the same model.

Step 2c, cross-run synthesis: group post-mortems by root cause. A cause that appears across ≥ 3 models or tasks is a **systemic agent issue**, not a model weakness. Rank systemic issues by number of runs affected. Express "what would change if fixed" only as a hypothesis [G], never as a result. Each systemic issue becomes a candidate ablation.

**Phase 3: gap-filling and re-runs** per the playbook in section 2 (ablations, missing runs).

**Phase 4: analysis.** Compute the metrics of section 4.

**Phase 5: writing.** Follow the structure of section 4 EXACTLY (6 numbered sections in the subject's order, plus appendices).

**Phase 6: self-check.** Go through the checklist in section 5 and fix any gap.

---

# 4. EXACT STRUCTURE OF BENCHMARK_REPORT.md

Header: title, date, git commit, versions (Python 3.10, uv), TL;DR of at most 5 lines (best model, success rate, main surprise, main failure cause, main limitation), and the "Data provenance & AI usage" paragraph.

## 1. Setup
- 1.1 Models & providers: table (model, provider, api_url, free tier yes/no, hosted/local, reasoning yes/no, remarks). 10 models, ≥ 2 providers.
- 1.2 Tasks: table of the 7 tasks (instance_id, repo, one-line bug summary, difficulty indicators) and the selection rationale (labelled a-posteriori if undocumented).
- 1.3 Agent configuration: max_iterations, limits, temperature, stop sequences (`<end_code>`), supported extraction formats, system prompt version, sandbox config, multi-key rotation, provider fallback.
- 1.4 Protocol: 1 run per (model, task), same agent version, run dates, definitions of Final Pass / Validated / Within limits / infra failure / agent failure / model failure.
- 1.5 Reproducibility: exact commands (uv sync, benchmark.py, aggregation and forensics scripts), config files, required environment variables (names only), location of the backing solution_output.json files.

## 2. Results
- 2.1 Full 10 × 7 table (70 rows): Model | Task | Final Pass | Validated | Agent success | Within limits | Iterations | Input tokens | Output tokens | Wall time (s) | Failure category | Source file | Provenance tag.
- 2.2 Per-model aggregates: success k/7 with 95% Wilson CI, iterations mean/median, mean tokens, **tokens per solved task**, mean time, and **exam pass probability** (3 random tasks, ≥ 2 solved): P = [C(k,2)·C(7−k,1) + C(k,3)] / C(7,3). Note this is an approximation (the exam draws from a predetermined pool of 6 tasks).
- 2.3 Per-task aggregates: difficulty ranking, which models solve each task.
- 2.4 **Failure analysis** (from Phase 2): failure taxonomy counted per model and per category (model vs agent vs infra), a summary table of root causes, and the ranked list of systemic issues with the number of runs affected.
- 2.5 Cost and efficiency: monetary cost = 0 (free tiers); tokens and requests per solved task, quota consumption, Pareto frontier (success vs tokens).
- 2.6 Visualizations: model × task heatmap, success-rate bars with CI, tokens vs success scatter, iteration distribution, failure-cause stacked bars. Each with caption and source.

## 3. Provider reliability
Per model/provider: response time per request (mean, median, p95 of request_time_ms), retries (sum of StepMetrics.retries) and errors by type from error.log (429, 5xx, timeouts), **overall availability** (successful requests / total requests, and tasks completed without infra failure), observed unavailability windows, key-rotation effectiveness. Table + figure + interpretation: which provider is reliable, which is a risk for the exam.

## 4. Intermediary metrics
Compute ALL THREE for each relevant (model, task) by parsing sandbox_input/sandbox_output:
- M1, exploration efficiency: step of the first read, then first edit, of a file appearing in the final patch (also step / total iterations).
- M2, partial progress: step at which failing tests first decrease versus the baseline (first run_tests). N/A if never run.
- M3, submission discipline: iterations between "tests first pass" and final_answer (0 = ideal). N/A if tests never pass.

Summary tables per model (medians) and **at least 3 argued insights** (e.g. does an early edit predict success? do models that never re-run run_tests fail more?). Explain the measurement method.

## 5. Ablation study
At least 3 ablations, ideally systematic and driven by the systemic issues found in Phase 2. Same model, same tasks, one factor changed. First look for existing data (archives/improvement.md, benchmark_prompt.md, git history, older runs). For each ablation: hypothesis, exact change (diff or prompt excerpt, commit), model(s) and tasks, before/after table (pass, iterations, tokens, time, M1-M3), interpretation, confounding factors. Every number tagged [M]/[R]. If an ablation could not be run, provide protocol + harness + empty template, not numbers.

Ideas: system prompt variants, removal of unused tools (the subject asks this question), stop_sequences on/off, multi-format extractor on/off, observation truncation size, sandbox feedback messages, temperature, a fix for the top systemic issue.

## 6. Conclusions
- Model(s) selected for the final pipeline (primary + fallback), justified by data: success, exam pass probability, tokens, limit compliance, provider reliability.
- Models to discard and why, distinguishing model failure from agent and infra failure.
- Recommended provider and key-rotation strategy for evaluation day.
- Prioritized list of agent fixes from the forensic analysis.
- Limitations and threats to validity: N = 7, one run per pair, non-determinism, free-tier variability, possible memorization of SWE-bench Verified, tasks differing from the exam pool.
- Original insights.

## Appendix A: failure post-mortems
One record per failed or anomalous run, in the format of Phase 2b.

## Appendix B: systemic issues
Ranked table: issue, runs affected, models affected, evidence, proposed fix, linked ablation.

## Appendix C: file index
Mapping from every report row to its source file.

---

# 5. FINAL CHECKLIST

Mandatory (otherwise the report fails):
- [ ] ≥ 5 models, ≥ 2 providers, ≥ 3 tasks, selection rationale
- [ ] results table: pass/fail, iterations, input/output tokens, time
- [ ] provider reliability (average time, retries, availability)
- [ ] ≥ 2 intermediary metrics (here all 3)
- [ ] ≥ 1 before/after ablation
- [ ] conclusions grounded in data
- [ ] every number verifiable in a solution_output.json present in the repo

Failure analysis:
- [ ] every non-passing or anomalous run has a post-mortem with evidence (file + line/step)
- [ ] every missing solution_output.json has an explained cause
- [ ] model vs agent vs infra failures clearly separated
- [ ] systemic issues ranked and linked to ablations or fixes

Provenance:
- [ ] every table and claim is tagged [M]/[D]/[G]/[R]
- [ ] zero invented measurements; every N/A has a reason and a way to obtain the data

5 stars:
- [ ] 10 models, 7 tasks, visualizations, systematic ablation (≥ 3), cost analysis, reproducibility, original insights, statistical rigor

---

# 6. DELIVERABLES

1. `BENCHMARK_REPORT.md` (English)
2. `scripts/aggregate_benchmark.py`, `scripts/log_forensics.py`, ablation harness, and the figures
3. Any new [R] solution_output.json files, with the commands used
4. The list of remaining data gaps with the exact commands I must run to close them
5. A concise summary of the main failure causes and the 3 fixes with the best expected payoff
6. An oral defense cheat sheet in FRENCH (15 lines max): one insight from the intermediary metrics, what the ablation changed and taught, why each model was kept or discarded, and the main failure cause and its fix
7. One sentence for the "Resources" section of the README declaring the AI usage on this report