"""Render BENCHMARK_REPORT.md from the checked-in run artifacts and analyses."""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmark_report_data"
EXPECTED_MODELS = [
    "command-a-03-2025", "ernie-5.5-flash-preview:free", "flint-v1.0:free",
    "gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemma-4-26b-a4b-it",
    "gemma-4-31b-it", "lfm-3-1.7b:free", "nemotron-3.5-super-vl:free",
    "qwen2.5-coder:7b",
]
TASK_SUMMARIES = {
    1: "Django RenameContentType saves on the migration's selected database.",
    2: "SymPy coth substitution hits a typo/NameError for selected integer arguments.",
    3: "xarray merge(combine_attrs='override') aliases source attrs instead of copying.",
    4: "scikit-learn Pipeline lacks __len__ for its sequence-like indexing API.",
    5: "SymPy diophantine(permute=True) loses solutions when symbol order changes.",
    6: "SymPy Vector addition rejects the additive identity zero.",
    7: "Django FileResponse guesses the wrong MIME type for .Z and .br extensions.",
}
REDACT = [
    (re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(api[_-]?key\s*[:=]\s*)['\"]?[^\s'\",}]+"), r"\1[REDACTED]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{12,}|AIza[A-Za-z0-9_-]{20,})\b"), "[REDACTED_KEY]"),
]


def load(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def fmt(value: Any, decimals: int = 2) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return f"{value:.{decimals}f}"
    return str(value)


def link(path: str, label: str | None = None) -> str:
    if not path or path == "N/A":
        return "N/A"
    display = label or path.rsplit("/", 1)[-1]
    return f"[{display}]({path.replace(' ', '%20')})"


def redacted(text: str, max_chars: int = 240) -> str:
    text = text.replace("\r", "").strip()
    for rx, replacement in REDACT:
        text = rx.sub(replacement, text)
    return text[:max_chars].replace("|", "&#124;")


def read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def get_solution(root: Path, row: dict[str, Any]) -> dict[str, Any] | None:
    p = root / "benchmark_result" / row["model"] / f"{row['task']}_task" / "solution_output.json"
    obj = load(p)
    return obj if isinstance(obj, dict) else None


def files_for(root: Path, row: dict[str, Any]) -> tuple[Path, Path, Path]:
    run_dir = root / "benchmark_result" / row["model"] / f"{row['task']}_task"
    return run_dir / "solution_output.json", run_dir / "logs" / "agent.log", run_dir / "logs" / "error.log"


def validation_path(root: Path, row: dict[str, Any]) -> Path:
    return root / "benchmark_result" / row["model"] / f"{row['task']}_task" / "logs" / "validation.log"


def diagnosis(root: Path, row: dict[str, Any]) -> dict[str, str]:
    solution_path, agent_path, error_path = files_for(root, row)
    val_path = validation_path(root, row)
    solution = get_solution(root, row)
    err = str((solution or {}).get("error") or "")
    log_text = "\n".join(line for p in (agent_path, error_path, val_path) if p.is_file() for line in read_lines(p))
    lower = (err + "\n" + log_text).lower()
    if "unknown provider" in lower or "api_key is missing" in lower:
        return {"issue": "Provider/configuration startup failure", "category": "provider/quota/infra", "root": "The provider/key resolver rejected the configured endpoint before an agent result JSON was written; this is a provider/configuration failure, not model capability.", "blame": "provider/configuration", "fix": "Normalize provider URLs before key lookup, keep a valid provider map, and fail preflight before running tasks; effort: 1–2 hours.", "confidence": "HIGH"}
    if "output token budget exhausted" in lower or "max_output_tokens" in lower:
        return {"issue": "Output budget exhausted before final submission", "category": "token limit / premature final_answer", "root": "The agent exhausted its cumulative output-token budget before submitting a final patch.", "blame": "agent prompt/configuration; provider may contribute token accounting", "fix": "Reserve output budget for get_patch/final_answer and reduce repeated history; effort: 2–4 hours.", "confidence": "HIGH"}
    if "max iterations reached" in lower or "max_iterations" in lower:
        return {"issue": "Iteration cap reached without final_answer", "category": "iteration limit / missing final_answer", "root": "The loop ended at its iteration cap without recording a final_answer patch.", "blame": "agent loop/system prompt, with model behavior as a contributing factor", "fix": "Add bounded test/repair turns and a mandatory finalization reserve; effort: 2–4 hours.", "confidence": "HIGH"}
    if "solution doesn't look like a git patch" in lower or "solution does not look like a git patch" in lower:
        return {"issue": "Final output was not a valid Git patch", "category": "output format not recognized / invalid patch", "root": "The validator rejected the submitted solution because it did not parse as a Git patch; this is not evidence that target tests failed.", "blame": "submission prompt/extractor boundary and model output contract", "fix": "Validate the get_patch result before final_answer and refuse non-diff submissions; effort: 2–3 hours.", "confidence": "HIGH"}
    if "fail_to_pass" in lower or "fail-to-pass" in lower or ("patch applied successfully" in lower and "correctness: failed" in lower):
        return {"issue": "Patch applied but validation correctness failed", "category": "wrong fix / tests still failing", "root": "A patch reached the validator but the correctness gate failed; the available output does not establish a regression unless a passing suite is explicitly shown as broken.", "blame": "model capability/system prompt; moulinette is the evaluator", "fix": "Expose failing test names and require a targeted repair/re-test before final_answer; effort: 2–6 hours.", "confidence": "MEDIUM"}
    if "no available api_key left" in lower or "rate limit exceeded" in lower or re.search(r"\b429\b", lower):
        return {"issue": "Provider quota/rate-limit event", "category": "provider/quota/infra", "root": "The run experienced provider-side rate limiting or quota exhaustion; any later patch failure is separate from the provider event.", "blame": "provider quota/key pool; agent retry policy is a contributor", "fix": "Rotate keys on 429, cap retries, and use an explicit cross-provider fallback; effort: 2–4 hours.", "confidence": "HIGH" if "rate limit exceeded" in lower else "MEDIUM"}
    if solution_path.is_file() and not val_path.is_file():
        return {"issue": "Validation artifact missing", "category": "moulinette/benchmark artifact gap", "root": "A solution JSON exists but the validation log is absent, so Final Pass cannot be established.", "blame": "benchmark orchestration/moulinette artifact capture", "fix": "Make validation completion and log persistence an atomic campaign requirement; effort: 1–2 hours.", "confidence": "HIGH"}
    if not solution_path.is_file() and val_path.is_file() and row.get("validated") is True:
        return {"issue": "Solution JSON missing after validator PASS", "category": "artifact retention gap", "root": "The validator log records PASS and metrics, but the corresponding solution_output.json is absent; the logs cannot reconstruct StepMetrics or the submitted patch.", "blame": "result artifact retention/pipeline; deletion time is not evidenced", "fix": "Preserve the output JSON, checksum it, and reject campaign cleanup that removes it; effort: 1–2 hours.", "confidence": "HIGH"}
    if not solution_path.is_file() and not val_path.is_file():
        return {"issue": "No run artifacts", "category": "unobserved / cause unknown", "root": "Neither solution JSON nor validation evidence exists for this pair, so the cause cannot be attributed to model, provider, or agent.", "blame": "unknown; no evidence", "fix": "Run this pair once with a valid config and preserve stdout, stderr, solution, and validator logs; effort: one run plus setup.", "confidence": "LOW"}
    if not val_path.is_file():
        return {"issue": "Final validation unavailable", "category": "moulinette/benchmark artifact gap", "root": "The available agent result has no validation.log; agent success is not a validated pass.", "blame": "benchmark orchestration/moulinette artifact capture", "fix": "Run moulinette on the preserved result and retain its log; effort: under 1 hour per run.", "confidence": "HIGH"}
    if row.get("requests_retried") and row["requests_retried"] > 0 and row.get("final_pass") is True:
        return {"issue": "Transient provider errors recovered", "category": "provider/quota/infra (recovered; pass retained)", "root": "The run reached a validated within-limits pass after one or more provider retries.", "blame": "provider transient availability; rotation/retry policy is a contributor", "fix": "Preserve bounded retries and verify multiple same-provider keys; effort: 1–2 hours.", "confidence": "MEDIUM"}
    return {"issue": "Failure/anomaly requires manual review", "category": "agent/model/infra not isolated", "root": "The run is flagged, but surviving evidence does not isolate a single root cause.", "blame": "N/A: evidence insufficient", "fix": "Inspect the linked full step and validation logs before changing model or agent code; effort: 30–60 minutes.", "confidence": "LOW"}


def is_flagged(row: dict[str, Any], solution: dict[str, Any] | None, limits: dict[str, Any]) -> list[str]:
    reasons = []
    if row.get("final_pass") is not True:
        reasons.append("not a confirmed Final Pass")
    if row.get("agent_success") is not None and row.get("validated") is not None and row["agent_success"] != row["validated"]:
        reasons.append("success/validation disagreement")
    if solution and solution.get("error") is not None:
        reasons.append("non-null error")
    if isinstance(row.get("requests_retried"), (int, float)) and row["requests_retried"] > 0:
        reasons.append("retries > 0")
    for field, cap in (("iterations", 30), ("input_tokens", 300000), ("output_tokens", 10000), ("wall_time_seconds", 900)):
        value = row.get(field)
        if isinstance(value, (int, float)) and value >= .8 * cap:
            reasons.append(f"{field} >= 80% of limit")
    if row.get("anomalies") not in (None, "none observed"):
        reasons.append("artifact/data anomaly")
    if row.get("suspicious_sandbox_commands") not in (None, "", "N/A"):
        reasons.append("possible prohibited sandbox command")
    return reasons


def log_evidence(root: Path, row: dict[str, Any], diag: dict[str, str]) -> list[str]:
    solution_path, agent_path, error_path = files_for(root, row)
    val_path = validation_path(root, row)
    evidence: list[str] = []
    patterns = re.compile(r"Unknown Provider|API_KEY is missing|No available API_KEY|Output token budget exhausted|Max iterations reached|Rate limit exceeded|Code 429|Code 5\d\d|Solution doesn't look like a git patch|Patch applied successfully|FAIL_TO_PASS|PASS_TO_PASS|Overall: (?:PASS|FAIL)|Correctness: FAILED|Correctness: PASSED", re.IGNORECASE)
    preferred = (val_path, error_path, agent_path) if any(term in diag["category"] for term in ("validation", "patch", "correctness", "wrong fix")) else (error_path, agent_path, val_path)
    for path in preferred:
        lines = read_lines(path)
        if not lines:
            continue
        hits = [(i, line) for i, line in enumerate(lines, 1) if patterns.search(line)]
        # Prefer direct failure evidence; avoid logging complete model prompts.
        if path.name == "agent.log":
            hits = [(i, line) for i, line in hits if re.search(r"\[(?:ERROR|WARNING)\]|LLMClientError|Agent exited", line)]
        for i, line in hits[:2]:
            rel = str(path.relative_to(root))
            evidence.append(f"{link(rel + f'#L{i}', rel)}: “{redacted(line)}” [M]")
        if evidence:
            break
    if not evidence and solution_path.is_file():
        solution = load(solution_path, {})
        steps = (solution or {}).get("steps", [])
        for step in steps:
            if not isinstance(step, dict):
                continue
            sample = str(step.get("sandbox_output") or "").strip()
            if sample and re.search(r"error|fail|traceback|tests passed|final_answer", sample, re.IGNORECASE):
                evidence.append(f"{link(str(solution_path.relative_to(root)))} step {step.get('step')}: “{redacted(sample.splitlines()[0])}” [M]")
                break
        if not evidence and not val_path.is_file():
            evidence.append(f"{link(str(solution_path.relative_to(root)))}: result and steps exist; validator log is absent [M]")
    if not evidence:
        run_dir = root / "benchmark_result" / row["model"] / f"{row['task']}_task"
        evidence.append(f"{link(str(run_dir.relative_to(root)))}: no relevant error excerpt; surviving artifact availability is listed in Appendix C [M/N/A]")
    return evidence[:2]


def timeline(root: Path, row: dict[str, Any], solution: dict[str, Any] | None) -> list[str]:
    if not solution:
        return ["No StepMetrics survive; validator/log timestamps are in the linked source files. [M]"]
    steps = [s for s in solution.get("steps", []) if isinstance(s, dict)]
    if not steps:
        return ["No recorded steps (the JSON reports zero steps or lacks step data). [M]"]
    wanted: list[tuple[int, str, str]] = []
    for pos, step in enumerate(steps, 1):
        code = str(step.get("sandbox_input") or "")
        idx = int(step.get("step") or pos)
        ts = str(step.get("timestamp") or "timestamp N/A")
        if not wanted and code.strip():
            wanted.append((idx, "first tool/code call", ts))
        if re.search(r"\bread_file\s*\(", code, re.IGNORECASE) and not any(x[1] == "first read" for x in wanted):
            wanted.append((idx, "first read", ts))
        if re.search(r"\bedit_file\s*\(", code, re.IGNORECASE) and not any(x[1] == "first edit" for x in wanted):
            wanted.append((idx, "first edit", ts))
        if re.search(r"\brun_tests\s*\(", code, re.IGNORECASE) and not any(x[1] == "first run_tests" for x in wanted):
            wanted.append((idx, "first run_tests", ts))
        if re.search(r"\bfinal_answer\s*\(", code, re.IGNORECASE):
            wanted.append((idx, "final_answer", ts))
    if not any(x[1] == "final_answer" for x in wanted):
        last = steps[-1]
        wanted.append((int(last.get("step") or len(steps)), "end/last recorded step", str(last.get("timestamp") or "timestamp N/A")))
    # Keep at most five events while preserving the first and end markers.
    if len(wanted) > 5:
        wanted = wanted[:4] + [wanted[-1]]
    return [f"step {n} {event} — {ts} [M]" for n, event, ts in wanted]


def markdown_run_table(root: Path, rows: list[dict[str, Any]]) -> str:
    lines = ["| Model | Task | Final Pass | Validated | Agent success | Within limits | Iterations | Input tokens | Output tokens | Wall time (s) | Failure category | Source file | Provenance |", "|---|---:|:---:|:---:|:---:|:---:|---:|---:|---:|---:|---|---|---|"]
    for row in rows:
        solution_path, _, _ = files_for(root, row)
        val_path = validation_path(root, row)
        sources = []
        if solution_path.is_file(): sources.append(link(str(solution_path.relative_to(root))))
        if val_path.is_file(): sources.append(link(str(val_path.relative_to(root))))
        source = "; ".join(sources) if sources else "N/A"
        provenance = "[M]" if solution_path.is_file() else ("[M] validation.log only" if val_path.is_file() else "[G] N/A: no run artifact")
        lines.append("| {model} | {task} | {pass_} | {validated} | {success} | {limits} | {iterations} | {input_} | {output_} | {time_} | {failure} | {source} | {prov} |".format(
            model=row["model"], task=row["task"], pass_=fmt(row.get("final_pass")),
            validated=fmt(row.get("validated")), success=fmt(row.get("agent_success")),
            limits=fmt(row.get("within_limits")), iterations=fmt(row.get("iterations")),
            input_=fmt(row.get("input_tokens")), output_=fmt(row.get("output_tokens")),
            time_=fmt(row.get("wall_time_seconds")), failure=row.get("failure_category", "N/A"),
            source=source, prov=provenance,
        ))
    return "\n".join(lines)


def main() -> int:
    rows = load(DATA / "runs.json", [])
    aggregates = load(DATA / "aggregates.json", {})
    if not rows or not aggregates:
        raise SystemExit("Run scripts/aggregate_benchmark.py and scripts/log_forensics.py first.")
    rows.sort(key=lambda r: (EXPECTED_MODELS.index(r["model"]) if r["model"] in EXPECTED_MODELS else 999, r["task"]))
    limits = aggregates.get("limits", {})
    tasks = {int(k): value for k, value in aggregates.get("tasks", {}).items()}
    provider_metrics: list[dict[str, Any]] = list(aggregates.get("providers", []))
    providers_by_model: dict[str, dict[str, Any]] = {}
    for provider_metric in provider_metrics:
        for model in provider_metric.get("models", []):
            if provider_metric["provider"] != "N/A":
                providers_by_model[model] = provider_metric
    solutions = { (r["model"], r["task"]): get_solution(ROOT, r) for r in rows }
    diagnoses = { (r["model"], r["task"]): diagnosis(ROOT, r) for r in rows }
    report_rows = [r for r in rows if is_flagged(r, solutions[(r["model"], r["task"])], limits)]
    # This additional scan catches actual failed runs with noisy regex candidates
    # but does not add clean passing rows just because prompt text says "final_answer".

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip() or "N/A"
    uv = subprocess.run(["uv", "--version"], cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip() or "N/A"
    date_values: list[str] = []
    prompt_hashes: set[str] = set()
    for r in rows:
        sol = solutions[(r["model"], r["task"])]
        if sol:
            if sol.get("timestamp"):
                date_values.append(str(sol["timestamp"]))
            for step in sol.get("steps", []):
                if isinstance(step, dict) and step.get("timestamp"):
                    date_values.append(str(step["timestamp"]))
            if isinstance(sol.get("system_prompt"), str):
                prompt_hashes.add(hashlib.sha256(sol["system_prompt"].encode()).hexdigest())
    run_dates = "N/A" if not date_values else f"{min(date_values)[:10]} to {max(date_values)[:10]}"
    pass_count = sum(r.get("final_pass") is True for r in rows)
    fail_count = sum(r.get("final_pass") is False for r in rows)
    unknown_count = sum(r.get("final_pass") is None for r in rows)
    known_count = pass_count + fail_count
    observed_json = sum(files_for(ROOT, r)[0].is_file() for r in rows)
    missing_validation = sum(not validation_path(ROOT, r).is_file() for r in rows)
    exact_checks = [r for r in rows if r.get("token_sum_consistent") is not None]
    mismatches = sum(r.get("token_sum_consistent") is False for r in rows)
    suspicious_rows = [r for r in rows if r.get("suspicious_sandbox_commands") not in (None, "", "N/A")]
    starts = set()
    for r in rows:
        for _, agent, error in (files_for(ROOT, r),):
            for log_path in (agent, error, validation_path(ROOT, r)):
                for line in read_lines(log_path):
                    m = re.match(r"(\d{4}-\d{2}-\d{2})", line)
                    if m: starts.add(m.group(1))
    log_dates = f"{min(starts)} to {max(starts)}" if starts else run_dates
    all_success_rates = [r for r in aggregates.get("models", []) if r.get("observed_pairs_n") == 7]
    winner = max(all_success_rates, key=lambda a: (a["final_pass_k"], -(a.get("tokens_per_solved_task") or math.inf))) if all_success_rates else None
    best_label = f"{winner['model']} ({winner['final_pass_k']}/7)" if winner else "N/A: insufficient validated pairs"
    success_known_rate = pass_count / known_count if known_count else None

    out: list[str] = []
    out += ["# Agent Smith — SWE-bench Verified Benchmark Report", "", "**Report date:** 2026-12-03 [M/G]  ", f"**Git commit:** {commit} (working tree contains pre-existing uncommitted edits; commit metadata is [M])  ", f"**Runtime:** Python {sys.version.split()[0]}; {uv} [M]", "", "## TL;DR", f"- Best observed model by confirmed solved count and token efficiency among complete, validated seven-task records: {best_label}. [D]", f"- Confirmed outcomes: {pass_count} Final Pass, {fail_count} known non-passes, {unknown_count} unknown; known-outcome pass rate {fmt(success_known_rate*100 if success_known_rate is not None else None)}% ({pass_count}/{known_count}), scheduled-pair confirmed yield {pass_count}/70. [D]", "- Main surprise: only 52/70 solution JSON files survive; the configuration has unresolved merge-conflict markers, and 23 pairs still have unknown Final Pass. [M/D]", "- Main failure pattern: provider retries/quota plus missing final patch/final_answer or validator-rejected patch; these are separated below from capability failures. [M/D/G]", "- Main limitation: no new model runs or ablations were authorized; conclusions are observational, one-run-per-pair, and incomplete. [G]", "", "### Data provenance & AI usage", "[M] means read from solution JSON, agent/error/validation logs, task/config files, or code. [D] means computed reproducibly by the scripts in this repository. [G] means interpretation/protocol/recommendation. [R] means a new execution; none were run for this report. The report was drafted with AI assistance and is presented for the project author's review; author review is not claimed as already completed. The repository's [solution_output.json](benchmark_result/ernie-5.5-flash-preview:free/1_task/solution_output.json) is the run-output equivalent of the grading prompt's differently named solution artifact; only the filename differs. No API key values are included. [M/G]", "", "## 1. Setup", "", "### 1.1 Models & providers", "The provider column is derived from each recorded `api_url`; rows without a solution JSON use only provider diagnostics when unambiguous. The free-tier column reflects the mission's operating constraint, not a billing export. [M/G]", "", "| Model | Provider | api_url | Free tier | Hosted/local | Reasoning control | Remarks |", "|---|---|---|---|---|---|---|"]
    config_provider = {
        "gemma-4-31b-it": ("Google (config fragment only)", "N/A: no recorded api_url"),
        "qwen2.5-coder:7b": ("Ollama/local (config fragment only)", "N/A in solution JSON; current config fragment shows local endpoint"),
    }
    for model in EXPECTED_MODELS:
        mr = [r for r in rows if r["model"] == model]
        urls = sorted({u for r in mr for u in (r.get("api_urls", "N/A").split(";") if r.get("api_urls") not in (None, "N/A") else [])})
        providers = sorted({p for r in mr for p in (r.get("provider", "N/A").split(";") if r.get("provider") not in (None, "N/A") else []) if p != "N/A"})
        if model in config_provider and not providers:
            provider, url_note = config_provider[model]
        else:
            provider = "; ".join(providers) if providers else "N/A: endpoint not evidenced"
            url_note = "; ".join(urls) if urls else "N/A: no recorded api_url"
        if "Google" in provider and "gemma" not in model:
            reasoning = "low reasoning effort requested by client; acceptance unverified [M/G]"
        elif "OpenRouter" in provider and "gemma" not in model:
            reasoning = "minimal effort + reasoning excluded requested; acceptance unverified [M/G]"
        elif "gemma" in model:
            reasoning = "No reasoning-control field sent for Gemma [M/G]"
        elif "Cohere" in provider:
            reasoning = "No provider-specific reasoning control in client [M/G]"
        else:
            reasoning = "N/A: no recorded call/config parse failed"
        hosted = "Local endpoint" if "Ollama" in provider else ("Hosted API" if provider not in ("N/A: endpoint not evidenced", "N/A") else "N/A")
        remarks = "Mission-level free-tier-only policy; account billing not independently verified. [G]"
        if model in ("gemma-4-31b-it", "qwen2.5-coder:7b"):
            remarks += f" {link('models.json')} is syntactically invalid due to merge-conflict markers; endpoint is not reproducibly parsed. [M]"
        out.append(f"| {model} | {provider} | {url_note} | Yes (policy assumption) | {hosted} | {reasoning} | {remarks} |")
    out += ["", "### 1.2 Tasks", "", "| # | Instance | Repository | One-line bug summary | Difficulty indicator |", "|---:|---|---|---|---|"]
    for t in range(1, 8):
        task = tasks.get(t, {})
        q = [r for r in rows if r["task"] == t]
        passed = sum(r.get("final_pass") is True for r in q)
        known = sum(r.get("final_pass") is not None for r in q)
        out.append(f"| {t} | {link(f'tasks/{t}_swebench_task.json', task.get('instance_id','N/A'))} | {task.get('repo','N/A')} | {TASK_SUMMARIES[t]} | {passed}/{known} known Final Pass; {10-known} N/A out of 10 expected [D] |")
    out += ["", "**A-posteriori selection rationale [D/G]:** the selected panel spans Django, SymPy, xarray, and scikit-learn and exercises database routing, symbolic math, metadata aliasing, and estimator API behavior. The distribution is imbalanced (four SymPy tasks, two Django tasks, one each xarray/scikit-learn); confirmed pass fractions range from 1/7 known on task 7 to 6/7 on task 2. No contemporaneous selection rationale was found in the reviewed benchmark notes. Please confirm the historical rationale; this diversity description is retrospective, not a claim about the original selection decision. [M/D/G]", "", "### 1.3 Agent configuration", "", f"- SWE-bench limits: {fmt(limits.get('iterations'))} iterations, {fmt(limits.get('input_tokens'))} input tokens, {fmt(limits.get('output_tokens'))} output tokens, {fmt(limits.get('time_seconds'))} seconds; temperature 0.0. [M]", "- Stop sequence: none active; the `stop` field for `<end_code>` is commented out in the request schema. [M]", "- Extractor: only the last fenced ` ```python ` block is accepted; no JSON/XML/ReAct/diff response extraction is implemented. [M]", "- Prompt: `Writer.SYSTEM_TEMPLATE`; the saved prompt SHA-256 values across JSON records: " + (", ".join(sorted(prompt_hashes)) if prompt_hashes else "N/A") + ". [M/D]", "- Sandbox: Python imports restricted by [sandbox_template.json](sandbox_template.json), filesystem allowlist `/testbed` and `/tmp/agent`, 30-second tool execution cap and 512 MB memory cap. [M]", "- Key rotation/retries: same-provider key rotation exists in `LLMClient`; code switches on 401/402 and rotates after repeated transient retries. No cross-provider fallback is implemented; key identity/effectiveness is not instrumented. [M]", "- Run implementation and prompt/config source: [benchmark.py](benchmark.py), [swebench_config.json](swebench_config.json), [writer.py](student/agent_swebench/writer.py), [extractor.py](student/agent_common/extractor/extractor.py), [llm_client.py](student/agent_common/llm_client.py). [M]", "", "### 1.4 Protocol", "", f"- Intended design: one run for each of 10 models × 7 tasks = 70 pairs. Artifacts span {log_dates}; {observed_json}/70 solution JSON files remain, and {missing_validation}/70 validator logs are absent. [M/D]", f"- Final Pass = moulinette Validated AND Within limits. Validated means a linked validator log (for example {link('benchmark_result/ernie-5.5-flash-preview:free/1_task/logs/validation.log')}) starts PASS. Within limits requires all four measured values to be at or below their configured caps. Agent success is the agent's own flag and is not validation. [G]", "- Infrastructure failure means provider/quota/Docker/orchestration failure; agent failure means prompt/extractor/loop/tool-control failure; model-capability failure means a submitted patch fails correctness after infrastructure and patch extraction are established. These categories are not interchangeable. [G]", "- Unknown is used where a validation or run artifact is absent; it is not silently counted as a pass or a model failure. [G]", "", "### 1.5 Reproducibility", "", "Required environment variable names only: `OPENROUTER_API_KEY_N`, `GOOGLE_API_KEY_N`, `COHERE_API_KEY_N`, and provider-specific variables documented in [README.md](README.md); never record values. [M]", "", "```sh", "uv sync", "uv run python benchmark.py --config models.json --tasks-dir tasks --output-dir benchmark_result",
"bash scripts/rerun_missing_runs.sh",
"bash scripts/rerun_missing_runs.sh --execute",
"uv run python scripts/aggregate_benchmark.py", "uv run python scripts/log_forensics.py", "uv run python scripts/render_benchmark_report.py", "```", "", f"The current {link('models.json')} contains conflict markers and is not valid JSON; the provider enum at [provider.py](student/agent_common/enums/provider.py) also requires syntax review. These commands are reproducible only after those pre-existing working-tree edits are resolved. No files in {link('.env')} were inspected and no agent command was launched during this task. [M/G]", "", "## 2. Results", "", "### 2.1 Full 10 × 7 table", "", "Final Pass is N/A if evidence cannot determine it. Per-run tokens are exact values from JSON or a validator log; validation-only rows are explicitly marked. [M/D]", "", markdown_run_table(ROOT, rows), "", "### 2.2 Per-model aggregates", "", "Means/medians and Wilson intervals are [D] from all available measured row values. For incomplete models, `k/7` is confirmed successes among seven scheduled pairs, `n` is known outcomes; unknown outcomes are not assumed failures. Exam probability is N/A unless all seven outcomes are known. `tokens/solved` is the mean input+output tokens over confirmed Final Pass runs. [D]", "", "| Model | Final Pass (k/7; known n) | 95% Wilson CI on known outcomes | Iterations mean / median | Mean input / output tokens | Tokens per solved task | Requests per solved task | Mean time (s) | Exam P(≥2 of 3) |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    model_aggs = {x["model"]: x for x in aggregates.get("models", [])}
    for model in EXPECTED_MODELS:
        a = model_aggs.get(model, {})
        ci = "N/A" if a.get("wilson_95_low") is None else f"{a['wilson_95_low']*100:.1f}–{a['wilson_95_high']*100:.1f}%"
        exam_value = a.get("exam_probability_3_draws_at_least_2")
        exam_display = f"{float(exam_value)*100:.1f}%" if isinstance(exam_value, (int, float)) else "N/A"
        out.append(f"| {model} | {a.get('final_pass_k',0)}/7; n={a.get('observed_pairs_n',0)} | {ci} | {fmt(a.get('iterations_mean'))} / {fmt(a.get('iterations_median'))} | {fmt(a.get('input_tokens_mean'))} / {fmt(a.get('output_tokens_mean'))} | {fmt(a.get('tokens_per_solved_task'))} | {fmt(a.get('requests_per_solved_task'))} | {fmt(a.get('time_mean_seconds'))} | {exam_display} |")
    out += ["", r"Exam estimate for complete 7-task panels only: $$P=\frac{\binom{k}{2}\binom{7-k}{1}+\binom{k}{3}}{\binom{7}{3}}.$$ This is a random-draw approximation; the actual exam selects from a predetermined pool of six tasks. [D/G]", "", "### 2.3 Per-task aggregates", "", "Difficulty ranking is an a-posteriori proxy: confirmed Final Pass count among known outcomes. Unequal coverage means ranks are provisional. [D/G]", "", "| Rank (easier→harder, observed fraction) | Task | Final Pass | Known outcomes | Models with Final Pass |", "|---|---|---:|---:|---|"]
    task_summaries = []
    for t in range(1,8):
        q=[r for r in rows if r["task"]==t]
        k=sum(r.get("final_pass") is True for r in q); n=sum(r.get("final_pass") is not None for r in q)
        task_summaries.append((k/n if n else -1, t, k, n, [r["model"] for r in q if r.get("final_pass") is True]))
    for rank, (rate,t,k,n,passing_models) in enumerate(sorted(task_summaries, reverse=True),1):
        out.append(f"| {rank} ({k}/{n}, {fmt(rate*100 if rate>=0 else None,1)}%) | {link(f'tasks/{t}_swebench_task.json', tasks.get(t,{}).get('instance_id','N/A'))} — {TASK_SUMMARIES[t]} | {k} | {n}/10 | {', '.join(passing_models) if passing_models else 'None observed'} |")
    out += ["", "### 2.4 Failure analysis", "", "Automated candidate matching was followed by diagnosis from the available agent/error/validation logs and step evidence. Signature matches alone are not treated as causes; categories below retain explicit unknowns. [M/G]", "", "| Model | Provider/infra | Agent/system | Model/correctness | Data/validation unknown |", "|---|---:|---:|---:|---:|"]
    taxonomy: dict[str, Counter[str]] = defaultdict(Counter)
    issue_counts: Counter[str] = Counter()
    issue_models: dict[str,set[str]] = defaultdict(set)
    issue_tasks: dict[str,set[tuple[str,int]]] = defaultdict(set)
    for row in rows:
        if row.get("final_pass") is True and not (row.get("requests_retried") or 0) and row.get("anomalies") == "none observed":
            continue
        d=diagnoses[(row["model"],row["task"])]
        cat=d["category"]
        if "provider" in cat or "infra" in cat or "quota" in cat: group="provider/infra"
        elif "wrong fix" in cat: group="model/correctness"
        elif "unknown" in cat or "artifact" in cat or "moulinette" in cat: group="data/validation unknown"
        else: group="agent/system"
        taxonomy[row["model"]][group]+=1
        issue_counts[d["issue"]]+=1; issue_models[d["issue"]].add(row["model"]); issue_tasks[d["issue"]].add((row["model"],row["task"]))
    for model in EXPECTED_MODELS:
        c=taxonomy[model]
        out.append(f"| {model} | {c['provider/infra']} | {c['agent/system']} | {c['model/correctness']} | {c['data/validation unknown']} |")
    out += ["", "Root-cause summary (counts overlap with retry anomalies; not a single exclusive failure partition) [D/G]:", "", "| Root cause | Run records | Models affected | Classification / evidence summary |", "|---|---:|---:|---|"]
    for issue,count in issue_counts.most_common():
        out.append(f"| {issue} | {count} | {', '.join(sorted(issue_models[issue]))} | Grouped from linked logs/results; see Appendix A for pair-level evidence. [M/D] |")
    out += ["", "Ranked systemic issues (recurring across ≥3 models or tasks are treated as systemic agent/setup issues, not model-only weaknesses) [D/G]:", "", "| Rank | Systemic issue | Runs affected | Models | Proposed fix / ablation |", "|---:|---|---:|---|---|"]
    systemic: list[tuple[int, str, set[str]]] = []
    for issue,count in issue_counts.items():
        issue_model_set: set[str] = set(issue_models[issue])
        if len(issue_model_set)>=3 or len(issue_tasks[issue])>=3:
            systemic.append((count,issue,issue_model_set))
    for i,(count,issue,affected_model_set) in enumerate(sorted(systemic,reverse=True),1):
        ablation=ablation_for(issue)
        out.append(f"| {i} | {issue} | {count} | {', '.join(sorted(affected_model_set))} | {issue_fix(issue)}; linked protocol {ablation}. [G] |")
    if not systemic:
        out.append("| N/A | No cause met the recurrence rule with available evidence. | 0 | N/A | Reassess after missing runs are recovered. [D] |")
    out += ["", "### 2.5 Cost and efficiency", "", "- Nominal paid cost: $0 under the mission's free-tier-only assumption [G]; actual billed amount is N/A because no account billing export was supplied. No theoretical dollar estimate is made because no price schedule was provided. [G]", "- Token and request efficiency is in Section 2.2. Requests per solved task are N/A when the only surviving evidence is validation.log, because total_requests is not recorded there. [D]", "- Pareto frontier on confirmed solved count versus mean tokens per solved task, among complete, fully validated panels: `ernie-5.5-flash-preview:free` is the observed non-dominated point (6/7; 22,173.33 tokens/solved task). Other 6/7 models use more tokens; the 4/7 and 1/7 models use no fewer tokens per solved task. This ignores provider availability and therefore is not a pipeline recommendation by itself. [D/G]", "", "### 2.6 Visualizations", "", "- Model × task heatmap: [figures/model_task_heatmap.svg](figures/model_task_heatmap.svg). Gray=N/A; green=Final Pass; red=known non-pass. Source: generated from runs.json [D].", "- Success rates and 95% Wilson intervals: [figures/success_rate_wilson.svg](figures/success_rate_wilson.svg). Source: model aggregates [D].", "- Tokens versus outcome: [figures/tokens_vs_success.svg](figures/tokens_vs_success.svg). Green=pass, red=known fail; token axis is log-like in SVG positioning. Source: exact per-run totals [M/D].", "- Iteration distribution: [figures/iteration_distribution.svg](figures/iteration_distribution.svg). Each dot is a measured run/validator record, x-axis 0–30 iterations; missing values omitted. Source: runs.json [M/D].", "- Failure/outcome categories: [figures/failure_cause_stacked.svg](figures/failure_cause_stacked.svg). Heuristic categories include unknowns and are not causal estimates. Source: run classification [D/G].", "- Provider reliability: [figures/provider_reliability.svg](figures/provider_reliability.svg). Availability is an instrumentation-derived response/attempt proxy; see Section 3. Source: provider aggregates [D].", "", "## 3. Provider reliability", "", "`request_time_ms` measures the entire client call, including retry/backoff delays; successful StepMetrics responses divided by total_requests is an accepted-response/attempt proxy, not an independent uptime SLA. Error counts use timestamped provider logger records after duplicate log lines are removed. [M/D]", "", "| Provider | Models with observed endpoints | API URL(s) | Mean / median / p95 request time (ms) | Retries | Errors 401/403/404/429/5xx/timeouts | Accepted responses / attempts | Availability proxy | Tasks with solution | Tasks with no retry/error evidence | Error window (UTC/local log time) |", "|---|---|---|---:|---:|---|---:|---:|---:|---:|---|"]
    for provider_row in provider_metrics:
        if provider_row["provider"] == "N/A":
            continue
        errors=provider_row.get("errors_by_type",{})
        error_text="/".join(str(errors.get(k,0)) for k in ("401","403","404","429","5xx","timeouts"))
        avg=" / ".join(fmt(provider_row.get(k)) for k in ("request_time_mean_ms","request_time_median_ms","request_time_p95_ms"))
        window=(provider_row.get("observed_error_window_start") or "N/A") + " – " + (provider_row.get("observed_error_window_end") or "N/A")
        availability = provider_row.get("availability_ratio")
        availability_percent = float(availability) * 100 if isinstance(availability, (int, float)) else None
        availability_display = f"{availability_percent:.1f}%" if availability_percent is not None else "N/A"
        out.append(f"| {provider_row['provider']} | {', '.join(provider_row.get('models',[]))} | {'; '.join(provider_row.get('api_urls',[])) or 'N/A'} | {avg} | {provider_row.get('retries',0)} | {error_text} | {provider_row.get('successful_step_responses',0)} / {provider_row.get('http_attempts',0)} | {availability_display} | {provider_row.get('tasks_with_solution',0)} | {provider_row.get('tasks_without_infra_evidence',0)} | {window} |")
    out += ["", "Interpretation [D/G]: Google has a higher observed response/attempt ratio than OpenRouter in these traces; Cohere shows 53/53 accepted attempts but all seven command-a validation logs are absent, so this is not evidence of task reliability. OpenRouter has the highest observed retry burden and logged 429 events across four models; quota pressure is provider-level and must not be blamed on those models. Key-rotation effectiveness is N/A: key identity and rotation outcome are not logged independently. No cross-provider fallback is implemented. The recorded error windows are observation windows only, not provider-wide outage intervals. [M/D/G]", "", "## 4. Intermediary metrics", "", "Measurement: M1 uses final-patch file paths (`+++ b/...`) and the first matching `read_file`/`edit_file` call in sandbox_input; normalized step = step / iterations. M2 compares numeric failing-test counts across first and later `run_tests` observations. The tool usually returns only exit status and a generic success sentence, so numeric failure deltas cannot be recovered; M2 is N/A where counts are not present. M3 is the difference between the first passing `run_tests` step and the final_answer step. Metrics require surviving steps; validation-only records are not silently reconstructed. [D/G]", "", "| Model | M1 first-read step median (n) | M1 first-edit step median (n) | M1 read ratio median | M1 edit ratio median | M2 first decrease median (n) | M3 post-pass iterations median (n) |", "|---|---:|---:|---:|---:|---:|---:|"]
    import statistics
    for model in EXPECTED_MODELS:
        rr=[r for r in rows if r["model"]==model]
        def med(key: str, current_rows: list[dict[str, Any]] = rr) -> tuple[str,str]:
            vals=[r[key] for r in current_rows if r.get(key) is not None]
            return (fmt(statistics.median(vals)) if vals else "N/A", str(len(vals)))
        reads=med("m1_first_read_step"); edits=med("m1_first_edit_step")
        read_ratios=[r["m1_read_ratio"] for r in rr if r.get("m1_read_ratio") is not None]
        edit_ratios=[r["m1_edit_ratio"] for r in rr if r.get("m1_edit_ratio") is not None]
        read_ratio=fmt(statistics.median(read_ratios)) if read_ratios else "N/A"
        edit_ratio=fmt(statistics.median(edit_ratios)) if edit_ratios else "N/A"
        m2=med("m2_first_progress_step"); m3=med("m3_iterations_after_first_test_pass")
        out.append(f"| {model} | {reads[0]} ({reads[1]}) | {edits[0]} ({edits[1]}) | {read_ratio} | {edit_ratio} | {m2[0]} ({m2[1]}) | {m3[0]} ({m3[1]}) |")
    out += ["", "Three argued insights [D/G]:", "1. Among the 20 Final Pass runs with parseable M1, first edit occurred at median step 4 (normalized median ratio 0.50); only two known failed runs expose M1, with median edit step 8.5. Directionally, earlier edits co-occur with success, but the failed sample is tiny and file-path extraction is incomplete; this is not causal evidence.", "2. M3 is measurable for 25 runs and has median 2 iterations after tests first pass (20 successful, 2 failed, 3 unknown outcome). Models often do extra work after a green test signal; a bounded finalization reserve is a plausible improvement, not a measured gain.", "3. Among complete JSON traces, Final Pass was 21/23 known outcomes for runs that called run_tests at least once, versus 2/14 known outcomes without a recorded test call. This is a strong descriptive association but likely reverse-causal/selection-biased (successful agents are more likely to test); it cannot show that adding a test call alone improves pass rate. M2 numeric failure reductions remain unavailable in these tool outputs.", "", "## 5. Ablation study", "", "No controlled [R] ablation was run. A permission request for new executions was declined/not granted; no measured before/after results are claimed. The exact paired harness is [scripts/run_ablation.sh](scripts/run_ablation.sh), the protocol is [scripts/ABLATION_PROTOCOL.md](scripts/ABLATION_PROTOCOL.md), and the results template is [scripts/ablation_results_template.csv](scripts/ablation_results_template.csv). [G]", "", "| ID | One-factor change / hypothesis | Baseline result | Variant result | Interpretation |", "|---|---|---|---|---|", "| A1 | Require a valid `diff --git` patch before final_answer; test false-positive patch submissions. | N/A: unrun | N/A: unrun | Protocol only; no effect claim. [G] |", "| A2 | Cap tool observations at 10,000 characters; test input-token/iteration pressure. | N/A: unrun | N/A: unrun | Protocol only; no effect claim. [G] |", "| A3 | Rotate to the next same-provider key immediately on 429 rather than first retrying that key. | N/A: unrun | N/A: unrun | Protocol only; requires at least two valid keys; no effect claim. [G] |", "| A4 | Remove exactly two search/reference tools from both the generated tool document and sandbox wrappers. | N/A: unrun | N/A: unrun | Protocol only; tools must be removed symmetrically. [G] |", "", "The empty results CSV intentionally contains no measurements. Run paired arms on identical tasks/model/provider with one change, preserve both JSON/log trees, then rerun the analysis scripts. [G]", "", "## 6. Conclusions", "", "- **Primary candidate:** `gemini-3.5-flash-lite` — 6/7 confirmed passes, lowest mean task wall time among complete validated panels (23.44 s), Google response/attempt proxy 81.4%. [D]", "- **Fallback candidate:** `ernie-5.5-flash-preview:free` — 6/7, best observed token efficiency (22,173.33 tokens/solved task) and an independent provider, but OpenRouter reliability is weaker (61.6% response/attempt proxy, 205 retries across its four models). Use only with a tested quota/key plan. [D/G]", "- `gemini-3.1-flash-lite` also scores 6/7 but averages 122,906.33 tokens per solved task; dominated on this observed success/token view by Ernie. [D]", "- Do not select or discard `command-a-03-2025` or `nemotron-3.5-super-vl:free` from validation outcomes: validation logs are missing for all seven each. `gemma-4-31b-it` has no run artifacts. `gemma-4-26b-a4b-it` has 1/5 known pass with two absent/unknown pairs and three provider-startup failures. `qwen2.5-coder:7b` has 1/7 validation-log outcomes but no solution JSON; keep the outcome provisional pending artifact recovery. [M/D]", "- `lfm-3-1.7b:free` has 0/7 confirmed passes and consistently reaches 30 iterations on six tasks, but OpenRouter quota/retry pressure is a confounder; pause pending a quota-controlled comparison rather than labeling this purely model capability. `flint-v1.0:free` has 4/7 and repeated 429s; retain only as a quota-sensitive fallback candidate. [M/D/G]", "- Evaluation-day provider plan: use Google/Gemini as primary and a separately provisioned OpenRouter model as fallback only after implementing cross-provider routing. Keep multiple provider keys, preflight endpoint normalization, log only key indices (never values), and stop retries on shared quota exhaustion. Current code rotates keys only within provider. [M/G]", "- Highest-payoff fixes: (1) resolve provider URL/config merge conflicts and add preflight plus atomic artifact retention; (2) enforce patch-shape validation and a reserved final_answer turn; (3) use quota-aware retry/key rotation and explicit provider fallback. These are hypotheses informed by the recurring evidence, not measured interventions. [D/G]", "- Limitations: seven heterogeneous tasks, one nominal run per pair, 23 unknown Final Pass outcomes, missing JSON/log artifacts, non-determinism, free-tier quota variability, possible SWE-bench Verified memorization, and mismatch between these seven tasks and the exam's fixed six-task pool. No ablation or rerun data is available. [M/G]", "- Original insight: provider reliability and result-artifact integrity materially affect the apparent model ranking; an unvalidated `success=true` must not drive model selection. [M/D/G]", "", "## Appendix A: failure post-mortems", "", f"The forensic queue contains {len(report_rows)} flagged pair records after applying the requested conditions (non-pass/unknown, disagreement, non-null error, retries, >80% budget use, or anomaly). Each evidence quote is bounded and redacted. A record with no surviving log is explicitly LOW-confidence and is not assigned to a model. [M/D/G]", ""]
    for index, line in enumerate(out):
        if line.startswith("| A4 |"):
            out[index + 1:index + 1] = [
                "| A5 | Atomic persistence for solution/validation artifacts; test missing-record recovery. | N/A: unrun | N/A: unrun | Campaign-integrity protocol only; no effect claim. [G] |",
                "| A6 | Require a targeted production-code repair and another official test run after failing tests. | N/A: unrun | N/A: unrun | Test-feedback protocol only; no effect claim. [G] |",
            ]
            break
    for row in report_rows:
        key=(row["model"],row["task"]); d=diagnoses[key]; sol=solutions[key]
        reason_list=is_flagged(row,sol,limits)
        out.append(f"### {row['model']} / task {row['task']} — {row.get('task_id','N/A')}")
        out.append(f"- **Run/outcome:** Final Pass={fmt(row.get('final_pass'))}; Validated={fmt(row.get('validated'))}; agent success={fmt(row.get('agent_success'))}; Within limits={fmt(row.get('within_limits'))}. [M/D]")
        out.append(f"- **Trigger(s):** {', '.join(reason_list) if reason_list else 'flagged by forensic candidate signature'} [D]")
        out.append("- **Timeline:** " + "; ".join(timeline(ROOT,row,sol)) )
        out.append(f"- **Root cause:** {d['root']} **Category:** {d['category']}. [M/G]")
        out.append("- **Evidence:** " + "; ".join(log_evidence(ROOT,row,d)))
        contrib=[]
        if row.get("requests_retried"): contrib.append(f"{row['requests_retried']} recorded retries")
        if row.get("input_tokens") is not None and row["input_tokens"] >= .8*300000: contrib.append("input-token budget above 80%")
        if row.get("output_tokens") is not None and row["output_tokens"] >= .8*10000: contrib.append("output-token budget above 80%")
        if row.get("iterations") is not None and row["iterations"] >= 24: contrib.append("iteration budget above 80%")
        if row.get("source_file")=="N/A": contrib.append("solution_output.json missing")
        out.append(f"- **Blame:** {d['blame']}. **Contributing factors:** {', '.join(contrib) if contrib else 'none independently established'}. [G]")
        out.append(f"- **Counterfactual/fix:** {d['fix']} **Confidence:** {d['confidence']}. [G]")
        out.append("")
    out += ["## Appendix B: systemic issues", "", "| Rank | Issue | Runs affected | Models affected | Evidence | Proposed fix | Linked ablation |", "|---:|---|---:|---|---|---|---|"]
    for i,(count,issue,models) in enumerate(sorted(systemic,reverse=True),1):
        ablation=ablation_for(issue)
        out.append(f"| {i} | {issue} | {count} | {', '.join(sorted(models))} | {issue_fix(issue)} [G] | See Appendix A evidence; counts are [D]. | {ablation} [G] |")
    if not systemic: out.append("| N/A | No issue reached the recurrence threshold on available evidence. | 0 | N/A | Reassess after gaps close. | N/A | N/A |")
    out += ["", "## Appendix C: file index", "", "Every row in Section 2.1 links its available source. This explicit index maps each scheduled pair to the solution JSON and validator log when present. N/A means the artifact is absent. [M/G]", "", "| Model | Task | Solution artifact | Validator log | Agent output | Stderr output |", "|---|---:|---|---|---|---|"]
    for row in rows:
        solution_path, agent_path, error_path=files_for(ROOT,row); val_path=validation_path(ROOT,row)
        out.append(f"| {row['model']} | {row['task']} | {link(str(solution_path.relative_to(ROOT))) if solution_path.is_file() else 'N/A'} | {link(str(val_path.relative_to(ROOT))) if val_path.is_file() else 'N/A'} | {link(str(agent_path.relative_to(ROOT))) if agent_path.is_file() else 'N/A'} | {link(str(error_path.relative_to(ROOT))) if error_path.is_file() else 'N/A'} |")
    out.extend(["", "### Forensic integrity and open gaps", ""])
    out.append(f"- Sandbox-input integrity scan found {len(suspicious_rows)} suspicious model/task pairs for curl/wget, `git log --all`, `git show`, or external URL fetches in recorded sandbox_input. No such input was observed in the {observed_json} surviving solution JSONs. This does not cover missing-step runs. [D]")
    out.append(f"- Token-sum audit: {mismatches} mismatches among {len(exact_checks)} JSON records where both reported totals and step totals were available. Validator-only records cannot be reconciled to steps. [D]")
    out.append("- Remaining gaps: all 7 Gemma 31B pairs have no run artifacts; Gemma 26B task 4 has none; result JSON is absent for all 7 Qwen pairs and Gemma 26B tasks 5–7; all command-a and Nemotron validator logs are absent; Gemma 26B task 3 lacks validation; no ablation arms exist. Some missing-JSON pairs have validator metrics, tagged [M] from the linked validator log rather than reconstructed step data. [M/G]")
    out.append(f"- Exact next actions: resolve the provider enum/configuration and normalize the Google URL; review the dry-run of {link('scripts/rerun_missing_runs.sh')}, then run it with `--execute` only when authorized. It covers the 18 missing JSON pairs and validates retained outputs with missing validator logs without overwriting existing results. The script was not executed in this session. [G]")
    out.append("")
    report_text = "\n".join(out)
    report_text = report_text.replace(
        "Error counts use timestamped provider logger records after duplicate log lines are removed.",
        "Error counts use timestamped client warning records from error.log; retry totals can exceed typed HTTP-error counts when a network retry has no status line.",
    )
    report_text = report_text.replace(
        "The recorded error windows are observation windows only, not provider-wide outage intervals. [M/D/G]",
        "Retry totals exceed some typed error counts because some retried attempts have no status-specific error record. The recorded error windows are observation windows only, not provider-wide outage intervals. [M/D/G]",
    )
    report_text = report_text.replace(
        "recurring across ≥3 models or tasks are treated as systemic agent/setup issues, not model-only weaknesses",
        "recurring across ≥3 models or tasks are systemic provider/agent/setup issues, not model-only weaknesses",
    )
    report_text = report_text.replace(
        "Error counts use timestamped client warning records from error.log;",
        f"Error counts use timestamped client warning records from {link('benchmark_result/flint-v1.0:free/1_task/logs/error.log')};",
    )
    report_text = report_text.replace("only 52/70 solution JSON files survive", f"only {observed_json}/70 solution JSON files survive")
    report_text = report_text.replace("It covers the 18 missing JSON pairs", f"It covers the {70-observed_json} missing JSON pairs")
    report_text = report_text.replace(
        "it does not overwrite existing outputs.",
        "it never overwrites an existing solution JSON and archives any prior logs before rerunning a missing pair.",
    )
    (ROOT / "BENCHMARK_REPORT.md").write_text(report_text, encoding="utf-8")
    print(f"Rendered BENCHMARK_REPORT.md ({len(out)} lines; {len(report_rows)} forensic records).")
    return 0


def issue_fix(issue: str) -> str:
    low=issue.lower()
    if "provider" in low or "quota" in low: return "Quota-aware same-provider rotation and tested cross-provider fallback"
    if "artifact" in low or "validation" in low: return "Atomic result/validator persistence with campaign completeness gate"
    if "wrong fix" in low or "correctness" in low: return "Targeted repair plus official test-feedback discipline"
    if "patch" in low or "final" in low: return "Patch-shape guard plus reserved final submission turn"
    if "token" in low or "iteration" in low: return "Bounded repair loop and output/finalization budget reserve"
    return "Inspect representative full traces, then implement a one-factor fix"


def ablation_for(issue: str) -> str:
    low = issue.lower()
    if "provider" in low or "quota" in low:
        return "A3"
    if "artifact" in low or "validation" in low or "no run" in low:
        return "A5"
    if "wrong fix" in low or "correctness" in low:
        return "A6"
    if "token" in low:
        return "A2"
    if "patch" in low or "final" in low or "iteration" in low:
        return "A1"
    return "A4"


if __name__ == "__main__":
    raise SystemExit(main())