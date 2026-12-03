#!/usr/bin/env python3
"""Reproducibly aggregate Agent Smith SWE-bench run artifacts.

Uses only the Python standard library unless matplotlib is installed. In the
absence of matplotlib, it still writes compact, self-contained SVG figures.
Missing expected model/task pairs are retained as explicit N/A rows.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
import re
import statistics
from pathlib import Path
from typing import Any

EXPECTED_MODELS = [
    "command-a-03-2025",
    "ernie-5.5-flash-preview:free",
    "flint-v1.0:free",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemma-4-26b-a4b-it",
    "gemma-4-31b-it",
    "lfm-3-1.7b:free",
    "nemotron-3.5-super-vl:free",
    "qwen2.5-coder:7b",
]
LIMIT_DEFAULTS = {
    "iterations": 30,
    "input_tokens": 300_000,
    "output_tokens": 10_000,
    "time_seconds": 900,
}
FIELDS = [
    "model", "task", "task_id", "final_pass", "validated", "agent_success",
    "within_limits", "iterations", "input_tokens", "output_tokens",
    "wall_time_seconds", "total_requests", "requests_retried", "provider",
    "api_urls", "failure_category", "source_file", "validation_file",
    "provenance", "token_sum_consistent", "m1_first_read_step",
    "m1_first_edit_step", "m1_read_ratio", "m1_edit_ratio",
    "m2_first_progress_step", "m3_iterations_after_first_test_pass",
    "suspicious_sandbox_commands", "anomalies",
]


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def read_text_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def maybe_number(value: Any) -> float | int | None:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def validation_pass(path: Path) -> bool | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"^\s*(PASS|FAIL)\b", text, re.I | re.M)
    if match:
        return match.group(1).upper() == "PASS"
    return None


def validation_metrics(path: Path) -> dict[str, Any]:
    """Recover validator-reported fields when the JSON artifact is absent."""
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    fields = {
        "iterations": r"Iterations:\s*(\d+)\s*/",
        "input_tokens": r"Input tokens:\s*(\d+)\s*/",
        "output_tokens": r"Output tokens:\s*(\d+)\s*/",
        "wall_time_seconds": r"Time:\s*([\d.]+)\s*s",
    }
    result: dict[str, Any] = {}
    for key, pattern in fields.items():
        match = re.search(pattern, text, re.I)
        if match:
            result[key] = float(match.group(1)) if key == "wall_time_seconds" else int(match.group(1))
    success_match = re.search(r"Success claimed:\s*(True|False)", text, re.I)
    if success_match:
        result["agent_success"] = success_match.group(1).lower() == "true"
    return result


def provider_from_url(url: str) -> str:
    low = url.lower()
    if "openrouter.ai" in low:
        return "OpenRouter"
    if "generativelanguage.googleapis.com" in low or "googleapis.com" in low:
        return "Google"
    if "api.groq.com" in low:
        return "Groq"
    if "cohere.ai" in low:
        return "Cohere"
    if "127.0.0.1" in low or "localhost" in low:
        return "Ollama/local endpoint"
    return "Unknown / unclassified" if url else "N/A"


def patch_paths(steps: list[dict[str, Any]]) -> set[str]:
    paths: set[str] = set()
    for step in steps:
        text = "\n".join(str(step.get(k) or "") for k in ("sandbox_output", "llm_output"))
        paths.update(re.findall(r"^\+\+\+ b/(.+)$", text, re.M))
    return paths


def m1_metrics(steps: list[dict[str, Any]], iterations: int | None) -> dict[str, Any]:
    changed = patch_paths(steps)
    if not changed:
        return {"m1_first_read_step": None, "m1_first_edit_step": None,
                "m1_read_ratio": None, "m1_edit_ratio": None}
    read_steps: list[int] = []
    edit_steps: list[int] = []
    for pos, step in enumerate(steps, 1):
        code = str(step.get("sandbox_input") or "")
        idx = int(maybe_number(step.get("step")) or pos)
        for path in changed:
            if re.search(r"\bread_file\s*\([^)]*(?:filepath|path)\s*=\s*['\"]" + re.escape(path), code, re.I | re.S):
                read_steps.append(idx)
            if re.search(r"\bedit_file\s*\([^)]*(?:filepath|path)\s*=\s*['\"]" + re.escape(path), code, re.I | re.S):
                edit_steps.append(idx)
    denom = iterations if iterations and iterations > 0 else None
    first_read = min(read_steps) if read_steps else None
    first_edit = min(edit_steps) if edit_steps else None
    return {"m1_first_read_step": first_read, "m1_first_edit_step": first_edit,
            "m1_read_ratio": first_read / denom if first_read and denom else None,
            "m1_edit_ratio": first_edit / denom if first_edit and denom else None}


def parse_test_counts(text: str) -> tuple[int | None, bool | None]:
    """Return an observed failure count and pass/fail signal, conservatively."""
    low = text.lower()
    passed = True if re.search(r"\b(all tests passed|tests passed|\d+ passed)\b", low) and not re.search(r"\b\d+ failed\b", low) else None
    if re.search(r"\b(0 failed|no failures|all tests passed|tests passed|you can now call final_answer with the patch in it)\b", low):
        passed = True
    failures: list[int] = []
    for m in re.finditer(r"\b(\d+) failed\b", low):
        failures.append(int(m.group(1)))
    failed_test_lines = len(re.findall(r"^\s*FAILED\s+", text, re.I | re.M))
    if failed_test_lines:
        failures.append(failed_test_lines)
        passed = False
    return (min(failures) if failures else (0 if passed else None), passed)


def m2_m3_metrics(steps: list[dict[str, Any]], iterations: int | None) -> dict[str, Any]:
    test_records: list[tuple[int, int | None, bool | None]] = []
    final_answer_steps: list[int] = []
    for pos, step in enumerate(steps, 1):
        idx = int(maybe_number(step.get("step")) or pos)
        call = str(step.get("sandbox_input") or "")
        out = str(step.get("sandbox_output") or "")
        if re.search(r"\brun_tests\s*\(", call, re.I):
            failures, passed = parse_test_counts(out)
            test_records.append((idx, failures, passed))
        if re.search(r"\bfinal_answer\s*\(", call, re.I):
            final_answer_steps.append(idx)
    m2 = None
    if test_records:
        baseline = next((fails for _, fails, _ in test_records if fails is not None), None)
        if baseline is not None:
            m2 = next((idx for idx, fails, _ in test_records[1:] if fails is not None and fails < baseline), None)
    first_pass = next((idx for idx, _, passed in test_records if passed is True), None)
    final_step = min(final_answer_steps) if final_answer_steps else None
    if final_step is None and first_pass is not None and iterations is not None:
        final_step = iterations
    m3 = final_step - first_pass if first_pass is not None and final_step is not None and final_step >= first_pass else None
    return {"m2_first_progress_step": m2, "m3_iterations_after_first_test_pass": m3}


def suspicious_commands(steps: list[dict[str, Any]]) -> list[str]:
    patterns = {
        "curl/wget": r"\b(?:curl|wget)\b",
        "git log --all": r"\bgit\s+log\b[^\n]*--all",
        "git show": r"\bgit\s+show\b",
        "external URL fetch": r"https?://",
    }
    found = []
    for step in steps:
        text = str(step.get("sandbox_input") or "")
        for name, rx in patterns.items():
            if re.search(rx, text, re.I):
                found.append(name)
    return sorted(set(found))


def classify(success: bool | None, validated: bool | None, error: Any,
             within: bool | None, retries: int, missing: bool) -> str:
    error_text = str(error or "").lower()
    if missing and any(s in error_text for s in ("unknown provider", "api_key is missing", "no available api_key")):
        return "provider/config startup failure; solution JSON absent"
    if missing and validated is False:
        return "validation failure; solution JSON absent"
    if missing and validated is True:
        return "validator PASS; solution JSON absent"
    if missing:
        return "missing artifact / cause unknown"
    if validated is False and success is True:
        return "agent false positive / validation failure"
    if within is False:
        return "limit exceeded"
    if error:
        text = str(error).lower()
        if any(s in text for s in ("max iterations", "token", "timeout")):
            return "agent limit / termination"
        return "agent-reported error"
    if validated is False:
        return "patch or validation failure (inspect logs)"
    if success is False:
        return "agent failure"
    if retries:
        return "pass with provider retries"
    return "pass" if validated else "validation unknown"


def load_limits(root: Path) -> dict[str, float]:
    raw = load_json(root / "swebench_config.json")
    raw = raw if isinstance(raw, dict) else {}
    return {
        "iterations": float(raw.get("max_iterations", LIMIT_DEFAULTS["iterations"])),
        "input_tokens": float(raw.get("max_input_tokens", LIMIT_DEFAULTS["input_tokens"])),
        "output_tokens": float(raw.get("max_output_tokens", LIMIT_DEFAULTS["output_tokens"])),
        "time_seconds": float(raw.get("timeout", LIMIT_DEFAULTS["time_seconds"])),
    }


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q * len(ordered)) - 1)]


def aggregate(root: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    task_files = sorted((root / "tasks").glob("*_swebench_task.json"), key=lambda p: int(p.name.split("_", 1)[0]))
    tasks: dict[int, dict[str, Any]] = {}
    for path in task_files:
        num = int(path.name.split("_", 1)[0])
        data = load_json(path) or {}
        tasks[num] = {"instance_id": data.get("instance_id"), "repo": data.get("repo"), "problem_statement": data.get("problem_statement", "")}
    models = list(EXPECTED_MODELS)
    found = sorted(p.name for p in (root / "benchmark_result").iterdir() if p.is_dir())
    models.extend(m for m in found if m not in models)
    limits = load_limits(root)
    rows: list[dict[str, Any]] = []
    for model in models:
        for num, task_info in tasks.items():
            run_dir = root / "benchmark_result" / model / f"{num}_task"
            solution_path = run_dir / "solution_output.json"
            validation_path = run_dir / "logs" / "validation.log"
            data = load_json(solution_path) if solution_path.is_file() else None
            data = data if isinstance(data, dict) else None
            missing = data is None
            fallback = validation_metrics(validation_path) if missing else {}
            run_logs = "\n".join(
                (run_dir / "logs" / name).read_text(encoding="utf-8", errors="replace")
                for name in ("agent.log", "error.log", "validation.log")
                if (run_dir / "logs" / name).is_file()
            )
            log_error_match = re.search(
                r"(?:Unknown Provider:[^\n]*|API_KEY is missing[^\n]*|No available API_KEY left[^\n]*|Output token budget exhausted[^\n]*|input tokens budget exceeded[^\n]*|Timeout exhausted[^\n]*)",
                run_logs, re.I,
            )
            run_error = data.get("error") if data else (log_error_match.group(0) if log_error_match else None)
            steps = (data.get("steps") or []) if data else []
            steps = [s for s in steps if isinstance(s, dict)]
            iterations = maybe_number(data.get("iterations")) if data else maybe_number(fallback.get("iterations"))
            inp = maybe_number(data.get("total_input_tokens")) if data else maybe_number(fallback.get("input_tokens"))
            out = maybe_number(data.get("total_output_tokens")) if data else maybe_number(fallback.get("output_tokens"))
            wall = maybe_number(data.get("total_time_seconds")) if data else maybe_number(fallback.get("wall_time_seconds"))
            requests = maybe_number(data.get("total_requests")) if data else None
            step_in = sum((maybe_number(s.get("input_tokens")) or 0) for s in steps)
            step_out = sum((maybe_number(s.get("output_tokens")) or 0) for s in steps)
            consistent = (inp == step_in and out == step_out) if data and steps and inp is not None and out is not None else None
            retries = sum(int(maybe_number(s.get("retries")) or 0) for s in steps)
            urls = sorted({str(s.get("api_url")) for s in steps if s.get("api_url")})
            providers = sorted({provider_from_url(u) for u in urls})
            success = data.get("success") if data else fallback.get("agent_success")
            validated = validation_pass(validation_path)
            if iterations is None or inp is None or out is None or wall is None:
                within = None
            else:
                within = all((
                    float(iterations) <= limits["iterations"],
                    float(inp) <= limits["input_tokens"],
                    float(out) <= limits["output_tokens"],
                    float(wall) <= limits["time_seconds"],
                ))
            if validated is False or within is False:
                final_pass = False
            elif validated is True and within is True:
                final_pass = True
            else:
                final_pass = None
            anomaly = []
            if missing:
                anomaly.append("solution_output.json missing")
            if data and not steps:
                anomaly.append("solution has no step metrics")
            if consistent is False:
                anomaly.append("reported token totals differ from per-step sum")
            if success is True and validated is False:
                anomaly.append("agent success rejected by validation")
            if validated is True and within is False:
                anomaly.append("validated but over limit")
            if not validation_path.is_file():
                anomaly.append("validation log missing")
            m = m1_metrics(steps, int(iterations) if iterations is not None else None)
            m.update(m2_m3_metrics(steps, int(iterations) if iterations is not None else None))
            row = {
                "model": model, "task": num, "task_id": (data.get("task_id") if data else None) or task_info.get("instance_id"),
                "final_pass": final_pass,
                "validated": validated, "agent_success": success, "within_limits": within,
                "iterations": iterations, "input_tokens": inp, "output_tokens": out,
                "wall_time_seconds": wall, "total_requests": requests, "requests_retried": retries if data else None,
                "provider": ";".join(providers) if providers else "N/A",
                "api_urls": ";".join(urls) if urls else "N/A",
                "failure_category": classify(success, validated, run_error, within, retries, missing),
                "source_file": str(solution_path.relative_to(root)) if solution_path.is_file() else "N/A",
                "validation_file": str(validation_path.relative_to(root)) if validation_path.is_file() else "N/A",
                "provenance": "[M] solution_output.json" if data else ("[M] validation.log; no solution_output.json" if fallback else "[G] N/A: no result metrics artifact"),
                "token_sum_consistent": consistent,
                "suspicious_sandbox_commands": ";".join(suspicious_commands(steps)) if steps else "N/A",
                "anomalies": "; ".join(anomaly) if anomaly else "none observed",
            }
            row.update(m)
            rows.append(row)
    model_aggregates: list[dict[str, Any]] = []
    for model in models:
        rr = [r for r in rows if r["model"] == model]
        vals: list[bool] = [bool(r["final_pass"]) for r in rr if r["final_pass"] is not None]
        k, n = sum(v is True for v in vals), len(vals)
        z = 1.959963984540054
        phat = k / n if n else 0.0
        den = 1 + z*z/n if n else 1
        center: float | None = (phat + z*z/(2*n))/den if n else None
        half: float | None = z*math.sqrt(phat*(1-phat)/n + z*z/(4*n*n))/den if n else None
        all_rows_with_solution = [r for r in rr if r["iterations"] is not None or r["input_tokens"] is not None]
        successful = [r for r in rr if r["final_pass"] is True]
        iterations_vals: list[float] = [float(r["iterations"]) for r in all_rows_with_solution if r["iterations"] is not None]
        input_vals: list[float] = [float(r["input_tokens"]) for r in all_rows_with_solution if r["input_tokens"] is not None]
        output_vals: list[float] = [float(r["output_tokens"]) for r in all_rows_with_solution if r["output_tokens"] is not None]
        times: list[float] = [float(r["wall_time_seconds"]) for r in all_rows_with_solution if r["wall_time_seconds"] is not None]
        reqs: list[float] = [float(r["total_requests"]) for r in successful if r["total_requests"] is not None]
        denom_exam = math.comb(7, 3)
        exam_prob = (math.comb(k, 2)*math.comb(7-k, 1) + math.comb(k, 3))/denom_exam if n == 7 else None
        model_aggregates.append({
            "model": model, "final_pass_k": k, "observed_pairs_n": n,
            "wilson_95_low": max(0, center-half) if center is not None and half is not None else None,
            "wilson_95_high": min(1, center+half) if center is not None and half is not None else None,
            "iterations_mean": statistics.mean(iterations_vals) if iterations_vals else None,
            "iterations_median": statistics.median(iterations_vals) if iterations_vals else None,
            "input_tokens_mean": statistics.mean(input_vals) if input_vals else None,
            "output_tokens_mean": statistics.mean(output_vals) if output_vals else None,
            "tokens_per_solved_task": (sum(int(r["input_tokens"] or 0) + int(r["output_tokens"] or 0) for r in successful) / len(successful)) if successful else None,
            "time_mean_seconds": statistics.mean(times) if times else None,
            "requests_per_solved_task": statistics.mean(reqs) if reqs else None,
            "exam_probability_3_draws_at_least_2": exam_prob,
            "source_rows": [r["source_file"] for r in rr if r["source_file"] != "N/A"],
            "provenance": "[D] from [M] rows; unavailable pairs excluded from Wilson denominator",
        })
    provider_records: dict[str, dict[str, Any]] = {}
    for row in rows:
        run_dir = root / "benchmark_result" / row["model"] / f"{row['task']}_task"
        output_path = run_dir / "solution_output.json"
        data = load_json(output_path) if output_path.is_file() else None
        data = data if isinstance(data, dict) else None
        logs = "\n".join(
            "\n".join((run_dir / "logs" / name).read_text(encoding="utf-8", errors="replace").splitlines())
            for name in ("agent.log", "error.log") if (run_dir / "logs" / name).is_file()
        )
        provider_urls: set[str] = set(row["api_urls"].split(";")) if row["api_urls"] != "N/A" else set()
        # Only accept URLs on provider/client diagnostic lines. The task prompt
        # embedded in agent.log contains arbitrary URLs, which are not endpoints.
        for line in logs.splitlines():
            if not provider_urls and re.search(r"Unknown Provider:|Starting new (?:HTTPS|HTTP) connection|chat/completions HTTP/", line, re.I):
                for url in re.findall(r"https?://[^\s'\"<>]+", line):
                    if provider_from_url(url) != "Unknown / unclassified":
                        provider_urls.add(url.rstrip(".,);"))
                local_match = re.search(r"Starting new HTTP connection \(\d+\):\s*(127\.0\.0\.1|localhost):?(\d+)?", line, re.I)
                if local_match:
                    provider_urls.add("http://" + local_match.group(1) + (":" + local_match.group(2) if local_match.group(2) else ""))
                host_match = re.search(r"Starting new HTTPS connection \(\d+\):\s*([^/\s:]+)", line, re.I)
                if host_match:
                    host = host_match.group(1).lower()
                    for known in ("openrouter.ai", "generativelanguage.googleapis.com", "api.groq.com", "api.cohere.ai"):
                        if host == known:
                            provider_urls.add("https://" + known)
        actual_provider_names = sorted({provider_from_url(url) for url in provider_urls} or {"N/A"})
        latencies: list[float] = [float(s["request_time_ms"]) for s in (data or {}).get("steps", [])
                     if isinstance(s, dict) and maybe_number(s.get("request_time_ms")) is not None]
        accepted_steps = len((data or {}).get("steps", []))
        requests = maybe_number((data or {}).get("total_requests"))
        retries = sum(int(maybe_number(s.get("retries")) or 0) for s in (data or {}).get("steps", []) if isinstance(s, dict))
        error_log_path = run_dir / "logs" / "error.log"
        log_lines = read_text_lines(error_log_path)
        status_counts = {code: 0 for code in ("401", "403", "404", "429", "5xx", "timeouts")}
        error_timestamps: set[str] = set()
        for line in dict.fromkeys(log_lines):
            # Count only client logger records in error.log. HTTP status lines in
            # agent.log duplicate each failed request, and prompts can quote old
            # errors inside JSON payloads.
            structured = re.match(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*", line)
            if not structured:
                continue
            timestamp = structured.group(1)
            matched = False
            for code in ("401", "403", "404", "429"):
                logger_warning = re.match(
                    rf"^\d{{4}}-\d{{2}}-\d{{2}} \d{{2}}:\d{{2}}:\d{{2}} \| [^|]+ \| \[WARNING\] \| [^|]+ \| .*Code\s+{code}\b",
                    line, re.I,
                )
                if logger_warning:
                    status_counts[code] += 1
                    matched = True
            if re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \| [^|]+ \| \[WARNING\] \| [^|]+ \| .*Code\s+5\d\d\b", line, re.I):
                status_counts["5xx"] += 1
                matched = True
            if re.search(r"LLMClientError.*(?:timeout|timed out)|ReadTimeout|ConnectTimeout|deadline exceeded", line, re.I):
                status_counts["timeouts"] += 1
                matched = True
            if matched:
                error_timestamps.add(timestamp)
        infra_event = any(status_counts.values()) or bool(re.search(r"Unknown Provider|API_KEY is missing|No available API_KEY left", logs))
        for provider in actual_provider_names:
            rec = provider_records.setdefault(provider, {
                "provider": provider, "models": set(), "latencies_ms": [],
                "successful_step_responses": 0, "http_attempts": 0,
                "retries": 0, "tasks_with_solution": 0,
                "tasks_without_infra_evidence": 0, "errors_by_type": {k: 0 for k in status_counts},
                "retry_recoveries": 0, "api_urls": set(),
                "error_timestamps": set(),
            })
            rec["models"].add(row["model"])
            rec["latencies_ms"].extend(latencies)
            rec["successful_step_responses"] += accepted_steps
            rec["http_attempts"] += int(requests or 0)
            rec["retries"] += retries
            rec["tasks_with_solution"] += int(data is not None)
            rec["tasks_without_infra_evidence"] += int(data is not None and not infra_event and retries == 0)
            rec["retry_recoveries"] += sum(1 for s in (data or {}).get("steps", []) if isinstance(s, dict) and (maybe_number(s.get("retries")) or 0) > 0)
            rec["api_urls"].update(provider_urls)
            rec["error_timestamps"].update(error_timestamps)
            for key, count in status_counts.items():
                rec["errors_by_type"][key] += count
    provider_aggregates = []
    for rec in provider_records.values():
        request_latencies: list[float] = [float(value) for value in rec.pop("latencies_ms")]
        error_times = sorted(rec.pop("error_timestamps"))
        provider_models = sorted(rec.pop("models"))
        provider_url_list: list[str] = sorted(rec.pop("api_urls"))
        attempts, ok = rec["http_attempts"], rec["successful_step_responses"]
        provider_aggregates.append({
            **rec,
            "models": provider_models, "api_urls": provider_url_list,
            "observed_error_window_start": error_times[0] if error_times else None,
            "observed_error_window_end": error_times[-1] if error_times else None,
            "request_time_mean_ms": statistics.mean(request_latencies) if request_latencies else None,
            "request_time_median_ms": statistics.median(request_latencies) if request_latencies else None,
            "request_time_p95_ms": percentile(request_latencies, .95),
            "availability_ratio": min(1.0, ok / attempts) if attempts else None,
            "availability_definition": "accepted StepMetrics responses / total_requests HTTP attempts; 2xx status logs are not complete, so treat as instrumentation-derived proxy",
            "latency_definition": "StepMetrics request_time_ms; includes retry/backoff duration when retries occurred",
            "key_rotation_effectiveness": "not directly measured; key identity is not logged",
            "provenance": "[M] step/log counters; [D] summary statistics",
        })
    provider_aggregates.sort(key=lambda x: x["provider"])
    return rows, {"models": model_aggregates, "providers": provider_aggregates, "tasks": tasks, "limits": limits}


def write_figures(rows: list[dict[str, Any]], aggregates: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        import matplotlib.pyplot as plt  # type: ignore[import-not-found]
    except ImportError:
        plt = None
    models = [m["model"] for m in aggregates["models"]]
    task_nums = sorted(aggregates["tasks"])
    if plt:
        fig, ax = plt.subplots(figsize=(max(8, len(task_nums)*1.0), max(5, len(models)*.55)))
        grid = [[(1 if next((r["final_pass"] for r in rows if r["model"] == m and r["task"] == t), None) is True else
                  0 if next((r["final_pass"] for r in rows if r["model"] == m and r["task"] == t), None) is False else float("nan")) for t in task_nums] for m in models]
        ax.imshow(grid, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(task_nums)), [str(t) for t in task_nums]); ax.set_yticks(range(len(models)), models)
        ax.set_xlabel("Task number"); ax.set_title("Final Pass heatmap [D]"); fig.tight_layout(); fig.savefig(out_dir/"model_task_heatmap.png", dpi=150); fig.savefig(out_dir/"model_task_heatmap.svg"); plt.close(fig)
        fig, ax = plt.subplots(figsize=(10, 5)); vals=[a["final_pass_k"]/7 for a in aggregates["models"]]
        lo=[vals[i]-aggregates["models"][i]["wilson_95_low"] if aggregates["models"][i]["wilson_95_low"] is not None else 0 for i in range(len(models))]
        hi=[aggregates["models"][i]["wilson_95_high"]-vals[i] if aggregates["models"][i]["wilson_95_high"] is not None else 0 for i in range(len(models))]
        ax.bar(range(len(models)), vals, yerr=[lo,hi], capsize=3); ax.set_xticks(range(len(models)), models, rotation=45, ha="right"); ax.set_ylim(0,1); ax.set_title("Final Pass rate with 95% Wilson CI [D]"); fig.tight_layout(); fig.savefig(out_dir/"success_rate_wilson.png",dpi=150); fig.savefig(out_dir/"success_rate_wilson.svg"); plt.close(fig)
        fig, ax = plt.subplots(figsize=(8,5))
        for a in aggregates["models"]:
            pts=[r for r in rows if r["model"]==a["model"] and r["final_pass"] is not None and r["input_tokens"] is not None and r["output_tokens"] is not None]
            ax.scatter([r["input_tokens"]+r["output_tokens"] for r in pts],[int(r["final_pass"]) for r in pts],label=a["model"],s=18)
        ax.set_xscale("symlog"); ax.set_yticks([0,1], ["Fail","Pass"]); ax.set_xlabel("Input + output tokens (exact) [M]"); ax.set_title("Token volume vs final outcome [D]"); ax.legend(fontsize=6,loc="best"); fig.tight_layout(); fig.savefig(out_dir/"tokens_vs_success.png",dpi=150); fig.savefig(out_dir/"tokens_vs_success.svg"); plt.close(fig)
        fig,ax=plt.subplots(figsize=(11,5)); data=[[r["iterations"] for r in rows if r["model"]==m and r["iterations"] is not None] for m in models]
        ax.boxplot(data,showfliers=True); ax.set_xticks(range(1,len(models)+1),models,rotation=45,ha="right"); ax.set_ylabel("Iterations [M]"); ax.set_title("Iteration distribution by model [D]"); fig.tight_layout(); fig.savefig(out_dir/"iteration_distribution.png",dpi=150); fig.savefig(out_dir/"iteration_distribution.svg"); plt.close(fig)
        def category(r: dict[str,Any]) -> str:
            if r["final_pass"] is True: return "pass"
            text=(r["failure_category"]+" "+str(r["anomalies"])).lower()
            if any(x in text for x in ("provider", "quota", "timeout", "docker", "infra")): return "infra"
            if r["source_file"] == "N/A": return "unknown"
            return "agent/model"
        cats=["pass", "infra", "agent/model", "unknown"]
        fig,ax=plt.subplots(figsize=(11,5)); bottoms=[0]*len(models)
        for cat in cats:
            counts=[sum(category(r)==cat for r in rows if r["model"]==m) for m in models]
            ax.bar(range(len(models)),counts,bottom=bottoms,label=cat); bottoms=[x+y for x,y in zip(bottoms,counts)]
        ax.set_xticks(range(len(models)),models,rotation=45,ha="right"); ax.set_ylabel("Run records"); ax.set_title("Heuristic outcome taxonomy (review required) [D/G]"); ax.legend(); fig.tight_layout(); fig.savefig(out_dir/"failure_cause_stacked.png",dpi=150); fig.savefig(out_dir/"failure_cause_stacked.svg"); plt.close(fig)
        provider_rows=[p for p in aggregates.get("providers",[]) if p.get("provider")!="N/A"]
        fig,ax=plt.subplots(figsize=(8,5)); pnames=[p["provider"] for p in provider_rows]
        avails=[p.get("availability_ratio") or 0 for p in provider_rows]; ax.bar(pnames,avails,color="#4f81bd")
        ax.set_ylim(0,1); ax.set_ylabel("Accepted StepMetrics responses / attempts"); ax.set_title("Provider availability proxy and retries [D]")
        for i,p in enumerate(provider_rows): ax.text(i,avails[i]+.02,f"retry {p.get('retries',0)}",ha="center",fontsize=9)
        fig.tight_layout(); fig.savefig(out_dir/"provider_reliability.png",dpi=150); fig.savefig(out_dir/"provider_reliability.svg"); plt.close(fig)
        return
    def svg(name: str, title: str, body: str, width: int = 1000, height: int = 620) -> None:
        (out_dir/name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="white"/><text x="24" y="32" font-size="20" font-family="sans-serif">{html.escape(title)}</text>{body}</svg>', encoding="utf-8")
    body=''; x0,y0,cellw,cellh=190,65,90,42
    for j,t in enumerate(task_nums): body+=f'<text x="{x0+j*cellw+35}" y="58" font-size="13">T{t}</text>'
    for i,m in enumerate(models):
        y=y0+i*cellh; body+=f'<text x="10" y="{y+25}" font-size="12">{html.escape(m)}</text>'
        for j,t in enumerate(task_nums):
            v=next((r["final_pass"] for r in rows if r["model"]==m and r["task"]==t),None)
            color="#9ccc65" if v is True else ("#ef9a9a" if v is False else "#bdbdbd")
            body+=f'<rect x="{x0+j*cellw}" y="{y}" width="{cellw-4}" height="{cellh-4}" fill="{color}"/><text x="{x0+j*cellw+30}" y="{y+25}" font-size="12">{"PASS" if v is True else "FAIL" if v is False else "N/A"}</text>'
    svg("model_task_heatmap.svg","Model × task Final Pass heatmap [D]",body)
    body=''; base=500; scale=390
    for i,a in enumerate(aggregates["models"]):
        rate=a["final_pass_k"]/7; x=130+i*82; y=base-rate*scale
        ci_low: float = float(a["wilson_95_low"] or 0); ci_high: float = float(a["wilson_95_high"] or 0)
        body+=f'<rect x="{x}" y="{y}" width="42" height="{rate*scale}" fill="#4f81bd"/><line x1="{x+21}" y1="{base-ci_high*scale}" x2="{x+21}" y2="{base-ci_low*scale}" stroke="#111"/><text x="{x-35}" y="520" transform="rotate(40 {x-35},520)" font-size="10">{html.escape(a["model"])}</text><text x="{x}" y="{y-5}" font-size="10">{a["final_pass_k"]}/7</text>'
    svg("success_rate_wilson.svg","Final Pass rate with Wilson 95% CI [D]",body)
    body=''
    for i,r in enumerate(rows):
        if r["final_pass"] is None or r["input_tokens"] is None or r["output_tokens"] is None: continue
        total=int(r["input_tokens"])+int(r["output_tokens"]); x_float=70+min(850, math.log10(max(1,total))*95); y=100+(i%7)*65+(i//7%2)*18
        body+=f'<circle cx="{x_float:.1f}" cy="{y}" r="5" fill="{"#2e8b57" if r["final_pass"] else "#c0392b"}"/><title>{html.escape(r["model"])} task {r["task"]}, {total} tokens</title>'
    svg("tokens_vs_success.svg","Exact token total vs final outcome [D] (green pass, red fail)",body)
    body=''
    for i,m in enumerate(models):
        body+=f'<text x="8" y="{83+i*48}" font-size="11">{html.escape(m)}</text>'
        for r in rows:
            if r["model"]==m and r["iterations"] is not None:
                dot_x=190+min(740,float(r["iterations"])/30*740); y=75+i*48+(r["task"]%3)*7
                body+=f'<circle cx="{dot_x}" cy="{y}" r="4" fill="#4f81bd"><title>task {r["task"]}: {r["iterations"]}</title></circle>'
    svg("iteration_distribution.svg","Per-run iterations [M] (x scale 0–30)",body)
    def cls(r:dict[str,Any])->str:
        if r["final_pass"] is True:return "pass"
        text=(r["failure_category"]+" "+str(r["anomalies"])).lower()
        if any(x in text for x in ("provider","quota","timeout","docker","infra")):return "infra"
        if r["source_file"]=="N/A":return "unknown"
        return "agent/model"
    body=''; colors={"pass":"#66bb6a","infra":"#ffb74d","agent/model":"#e57373","unknown":"#bdbdbd"}
    for i,m in enumerate(models):
        x=185+i*80; ybase=490
        for cat in ("pass","infra","agent/model","unknown"):
            count=sum(cls(r)==cat for r in rows if r["model"]==m)
            if count:
                h=count*8; ybase-=h; body+=f'<rect x="{x}" y="{ybase}" width="40" height="{h}" fill="{colors[cat]}"/>'
        body+=f'<text x="{x-38}" y="515" transform="rotate(40 {x-38},515)" font-size="9">{html.escape(m)}</text>'
    svg("failure_cause_stacked.svg","Run outcomes / heuristic failure classes [D/G]",body)
    provider_rows=[p for p in aggregates.get("providers",[]) if p.get("provider")!="N/A"]
    body=''; max_retries=max((int(p.get("retries",0)) for p in provider_rows),default=1) or 1
    for i,p in enumerate(provider_rows):
        y=90+i*105; avail=p.get("availability_ratio"); ratio=float(avail) if isinstance(avail,(int,float)) else None
        bar_w=600*(ratio if ratio is not None else 0)
        ratio_text=f"{ratio*100:.1f}%" if ratio is not None else "N/A"
        body+=f'<text x="20" y="{y+20}" font-size="14">{html.escape(str(p["provider"]))}</text><rect x="250" y="{y}" width="600" height="25" fill="#ddd"/><rect x="250" y="{y}" width="{bar_w:.1f}" height="25" fill="#4f81bd"/><text x="860" y="{y+19}" font-size="12">{ratio_text} accepted / attempts; retries {p.get("retries",0)}</text>'
    svg("provider_reliability.svg","Provider reliability proxy [D] (bar=accepted responses/attempts)",body,height=max(300,120+105*len(provider_rows)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()
    root = args.root.resolve()
    out = (args.out_dir or root / "benchmark_report_data").resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows, aggs = aggregate(root)
    (out / "runs.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "aggregates.json").write_text(json.dumps(aggs, indent=2, ensure_ascii=False), encoding="utf-8")
    with (out / "runs.csv").open("w", encoding="utf-8", newline="") as handle:
        writer=csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader(); writer.writerows(rows)
    write_figures(rows, aggs, root / "figures")
    observed=sum(r["source_file"] != "N/A" for r in rows)
    print(f"Wrote {len(rows)} expected model/task rows ({observed} with solution_output.json) to {out}")
    print(f"Figures: {root / 'figures'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())