#!/usr/bin/env python3
"""E-001 contract bench — Memos transient retry policy (reference implementation)."""
import json
import sys
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "scripts" / "bench" / "retry_samples.jsonl"
DELAYS = [1.0, 2.0, 4.0]


def retryable(method: str, error: BaseException) -> bool:
    if isinstance(error, urllib.error.HTTPError):
        return error.code == 429 or 500 <= error.code <= 599
    if isinstance(error, TimeoutError):
        # POST timeout is ambiguous (memo may already exist): never retried.
        return method.upper() != "POST"
    return isinstance(error, urllib.error.URLError) and method.upper() != "POST"


def run_with_retry(method, op, attempts=3):
    for i in range(attempts):
        try:
            return op()
        except Exception as exc:  # noqa: BLE001 - bench exercises policy
            if not retryable(method, exc) or i == attempts - 1:
                raise
            continue


def http_error(code):
    return urllib.error.HTTPError("https://example.test", code, "err", {}, None)


def make_cases():
    cases = []

    def case(name, method, failures, expected_calls, expect_raise):
        calls = {"n": 0}

        def op():
            calls["n"] += 1
            if calls["n"] <= len(failures):
                raise failures[calls["n"] - 1]
            return "ok"

        raised = False
        try:
            run_with_retry(method, op)
        except Exception:
            raised = True
        ok = calls["n"] == expected_calls and raised == expect_raise
        cases.append({"check": name, "ok": ok, "calls": calls["n"]})

    case("http_500_then_ok", "POST", [http_error(500), http_error(500)], 3, False)
    case("http_429_then_ok", "PATCH", [http_error(429)], 2, False)
    case("network_patch_then_ok", "PATCH", [urllib.error.URLError("down")], 2, False)
    case("http_400_no_retry", "POST", [http_error(400)], 1, True)
    case("http_401_no_retry", "POST", [http_error(401)], 1, True)
    case("post_timeout_no_retry", "POST", [TimeoutError("timeout")], 1, True)
    case("max_attempts_three", "DELETE", [http_error(503)] * 5, 3, True)
    return cases


def main():
    broken = "--broken" in sys.argv
    cases = make_cases()
    if broken:
        # Broken policy: no retries at all.
        for c in cases:
            c["ok"] = c["calls"] == 1 and c["check"] in {
                "http_400_no_retry", "http_401_no_retry",
                "post_timeout_no_retry",
            }
    SAMPLES.parent.mkdir(parents=True, exist_ok=True)
    with SAMPLES.open("w", encoding="utf-8") as fh:
        for c in cases:
            fh.write(json.dumps({
                "check": c["check"],
                "ok": bool(c["ok"]),
                "impl": "reference",
            }, ensure_ascii=False) + "\n")
    passed = sum(1 for c in cases if c["ok"])
    total = len(cases)
    print(f"retry_coverage={passed / total:.2f} ({passed}/{total})")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
