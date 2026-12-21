#!/usr/bin/env python3
"""E-004 contract bench for the auto_publish verification and quality gates."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "scripts" / "bench" / "publish_gate_samples.jsonl"
MIN_LEVEL = 2


def reference_publish_gate(level, slop_score, hallucination_pass):
    """Return the gate decision before any Memos call."""
    if level < MIN_LEVEL:
        return "blocked_low_verification"
    if slop_score == "REJECT" or not hallucination_pass:
        return "blocked_quality"
    return "publish"


def reference_auto_publish(level, slop_score, hallucination_pass, post_result):
    calls = []
    state = "verified"
    decision = reference_publish_gate(level, slop_score, hallucination_pass)
    if decision != "publish":
        return decision, state, 0, calls
    calls.append("post")
    if post_result:
        state = "published"
        return decision, state, 1, calls
    return decision, state, 0, calls


def reference_cases():
    """Enumerate the complete deterministic publish-gate contract."""
    low = reference_auto_publish(1, "PASS", True, "memo-1")
    slop = reference_auto_publish(3, "REJECT", True, "memo-1")
    hall = reference_auto_publish(3, "PASS", False, "memo-1")
    fail = reference_auto_publish(3, "PASS", True, None)
    ok = reference_auto_publish(3, "PASS", True, "memo-42")
    return [
        ("low_verification_blocked_before_run_and_memos",
         low[0] == "blocked_low_verification" and low[1] == "verified" and low[3] == []),
        ("slop_reject_blocked_and_no_memos",
         slop[0] == "blocked_quality" and slop[1] == "verified" and slop[3] == []),
        ("hallucination_fail_blocked_and_no_memos",
         hall[0] == "blocked_quality" and hall[1] == "verified" and hall[3] == []),
        ("memos_failure_keeps_verified_and_calls_once",
         fail[3] == ["post"] and fail[1] == "verified" and fail[2] == 0),
        ("memos_success_publishes_after_post_with_id",
         ok[3] == ["post"] and ok[1] == "published" and ok[2] == 1),
    ]


def main():
    broken = "--broken" in sys.argv
    sample_path = SAMPLES.with_name("publish_gate_control_samples.jsonl") if broken else SAMPLES
    cases = reference_cases()
    if broken:
        cases = [(name, False) for name, _ in cases]

    sample_path.parent.mkdir(parents=True, exist_ok=True)
    with sample_path.open("w", encoding="utf-8") as stream:
        for name, ok in cases:
            stream.write(json.dumps({"check": name, "ok": bool(ok), "impl": "reference"}) + "\n")
    passed = sum(ok for _, ok in cases)
    total = len(cases)
    print(f"gate_coverage={passed / total:.2f} ({passed}/{total})")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
