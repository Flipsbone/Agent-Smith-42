#!/usr/bin/env python3
"""Index likely failure evidence from SWE-bench outputs and logs.

Regex matches are leads, not verdicts. The emitted file records exact source
locations and bounded redacted excerpts so each post-mortem can be reviewed.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

SIGNATURES = {
    "http_401": r"\b401\b|unauthori[sz]ed|invalid[_ -]?api[_ -]?key",
    "http_403": r"\b403\b|forbidden|permission denied",
    "http_404": r"\b404\b|not found|model.*not found",
    "http_429_rate_limit": r"\b429\b|rate.?limit|too many requests",
    "http_5xx": r"\b5\d\d\b|server error|bad gateway|service unavailable",
    "context_length": r"context length|maximum context|prompt too long|token limit",
    "quota": r"quota|credits? exhausted|insufficient[_ ]quota|billing",
    "timeout": r"timed? ?out|timeout|deadline exceeded|time limit",
    "traceback": r"Traceback \(most recent call last\)|\bException\b|\bError:",
    "no_code_block": r"No ```python block|No valid code extracted|No code block",
    "syntax_error": r"SyntaxError|invalid syntax|unexpected indent",
    "blocked_import_or_path": r"blocked import|unauthorized import|not authorized|outside allowed|permission denied.*path",
    "old_str_not_found": r"old_str not found|could not find.*old|pattern.*not found",
    "docker_pull": r"pull access denied|manifest unknown|failed to pull|error pulling",
    "docker_start": r"failed to start|start container.*error|container.*not running",
    "docker_cleanup": r"failed.*(?:stop|remove|cleanup)|cleanup error",
    "empty_patch": r"empty patch|no patch|patch is empty|solution.*empty",
    "patch_apply_failure": r"git apply|patch failed|failed to apply|does not apply",
    "fail_to_pass": r"FAIL_TO_PASS|fail.to.pass",
    "pass_to_pass": r"PASS_TO_PASS|pass.to.pass",
    "iteration_limit": r"Max iterations reached|iteration limit|maximum iterations",
    "output_format": r"No valid code extracted|No ```python block|Extracted code: *$",
    "invalid_final_answer": r"doesn't look like a git patch|does not look like a git patch|no valid final patch",
    "repeated_tool_error": r"TypeError: .*not callable|NameError:|repeated|already called",
}
REDACTIONS = [
    (re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(api[_-]?key\s*[:=]\s*)['\"]?[^\s'\",}]+"), r"\1[REDACTED]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{12,}|AIza[A-Za-z0-9_-]{20,})\b"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)(OPENROUTER_API_KEY|GOOGLE_API_KEY|GROQ_API_KEY|COHERE_API_KEY)(?:_\d+)?\s*[:=]\s*[^\s,;]+"), r"\1=[REDACTED]"),
]


def redact(text: str) -> str:
    for rx, replacement in REDACTIONS:
        text = rx.sub(replacement, text)
    return text


def read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def matching_lines(path: Path, label: str, text: str) -> list[dict[str, Any]]:
    indexed_lines = list(enumerate(read_lines(path), 1))
    if path.name == "agent.log":
        # Ignore task/prompt payloads that quote words like 429, final_answer,
        # Docker, or URLs. Only inspect actual diagnostic records.
        indexed_lines = [(i, line) for i, line in indexed_lines if re.search(r"\[(?:ERROR|WARNING)\]|Traceback \(most recent call last\)|LLMClientError|HTTP/1\.[01]\"\s+[45]\d\d", line, re.I)]
    lines = [line for _, line in indexed_lines]
    text = "\n".join(lines)
    found = []
    for signature, pattern in SIGNATURES.items():
        if re.search(pattern, text, re.I):
            line_no = 1
            excerpt = ""
            for i, line in indexed_lines:
                if re.search(pattern, line, re.I):
                    line_no, excerpt = i, line.strip()
                    break
            if not excerpt:
                # Structured JSON step content has step-number evidence instead
                # of a physical source line.
                excerpt = next((line.strip() for line in text.splitlines() if re.search(pattern, line, re.I)), signature)
            found.append({"signature": signature, "source": label, "line": line_no,
                          "excerpt": redact(excerpt[:500])})
    return found


def step_text(step: dict[str, Any]) -> str:
    return "\n".join(str(step.get(k) or "") for k in ("sandbox_input", "sandbox_output"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--runs", type=Path, default=None, help="runs.json from aggregate_benchmark.py")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    root = args.root.resolve()
    runs_path = (args.runs or root / "benchmark_report_data" / "runs.json").resolve()
    rows = json.loads(runs_path.read_text(encoding="utf-8"))
    report = []
    for row in rows:
        model, task = row["model"], row["task"]
        run_dir = root / "benchmark_result" / model / f"{task}_task"
        output_path = run_dir / "solution_output.json"
        logs_dir = run_dir / "logs"
        data = None
        try:
            data = json.loads(output_path.read_text(encoding="utf-8")) if output_path.is_file() else None
        except json.JSONDecodeError:
            pass
        evidence = []
        signatures: set[str] = set[str]()
        for log_name in ("agent.log", "error.log", "validation.log"):
            path = logs_dir / log_name
            if path.is_file():
                text = "\n".join(read_lines(path))
                found = matching_lines(path, str(path.relative_to(root)), text)
                evidence.extend(found)
                signatures.update(x["signature"] for x in found)
        if data:
            for step in data.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                txt = step_text(step)
                for signature, pattern in SIGNATURES.items():
                    if re.search(pattern, txt, re.I):
                        signatures.add(signature)
                        excerpt_lines = [x.strip() for x in txt.splitlines() if re.search(pattern, x, re.I)]
                        evidence.append({"signature": signature, "source": str(output_path.relative_to(root)),
                                         "step": step.get("step"), "excerpt": redact("\n".join(excerpt_lines[:3])[:500])})
        flagged_reasons = []
        if row.get("final_pass") is not True: flagged_reasons.append("not a clean Final Pass / missing run")
        if row.get("agent_success") is not True: flagged_reasons.append("success is false or unavailable")
        if row.get("validated") is not True: flagged_reasons.append("validation not PASS")
        if row.get("within_limits") is not True: flagged_reasons.append("limits not confirmed within bounds")
        if data and data.get("error") is not None: flagged_reasons.append("non-null error field")
        if row.get("requests_retried") and row["requests_retried"] > 0: flagged_reasons.append("one or more request retries")
        for field, limit in (("iterations", 30), ("input_tokens", 300000), ("output_tokens", 10000), ("wall_time_seconds", 900)):
            value = row.get(field)
            if isinstance(value, (int, float)) and value >= 0.8*limit:
                flagged_reasons.append(f"{field} >= 80% of configured cap")
        if row.get("anomalies") not in (None, "none observed"): flagged_reasons.append("data anomaly")
        if row.get("suspicious_sandbox_commands") not in (None, "N/A", ""): flagged_reasons.append("possible prohibited sandbox command/URL")
        if not output_path.is_file():
            # Missing solution with no logs cannot establish why it is missing.
            evidence.append({"signature": "missing_solution_output", "source": str(run_dir.relative_to(root)),
                             "line": None, "excerpt": "No solution_output.json exists in this run directory."})
        # A regex candidate alone does not make a run a post-mortem case: clean
        # prompts commonly mention final_answer, tests, Docker, and URLs. Include
        # records only when the requested review trigger is independently met.
        if flagged_reasons:
            report.append({
                "model": model, "task": task, "task_id": row.get("task_id"),
                "outcome": {k: row.get(k) for k in ("final_pass", "validated", "agent_success", "within_limits")},
                "reasons_flagged": sorted(set(flagged_reasons)),
                "candidate_signatures": sorted(signatures),
                "evidence": evidence,
                "error_field": redact(str(data.get("error"))) if data and data.get("error") is not None else None,
                "manual_review_required": True,
                "forensic_note": "Regex candidates do not prove root cause. Confirm the full relevant log/step before assigning blame.",
            })
    out = (args.out or root / "benchmark_report_data" / "forensics.json").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Indexed {len(report)} flagged run records; wrote redacted evidence to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())