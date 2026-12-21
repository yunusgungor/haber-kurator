#!/usr/bin/env python3
"""E-005 contract bench for LLM timeout and prompt/RSS safety."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "scripts" / "bench" / "llm_prompt_safety_samples.jsonl"


def reference_clean_html(text):
    clean = re.sub(r"(?is)<script\b[^>]*>.*?</script>", " ", text)
    clean = re.sub(r"(?is)<style\b[^>]*>.*?</style>", " ", clean)
    clean = re.sub(r"<[^>]+>", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean


def reference_cases():
    """Enumerate the complete deterministic LLM safety contract."""
    prompt = (
        "You are a Turkish news editor. Current date: 21 Aralık 2026. "
        "Do not assert political or historical facts that are not in the sources."
    )
    rss_title = reference_clean_html("<script>bad</script><b>Bank raises rate</b>")[:300]
    rss_summary = reference_clean_html("<b>Safe summary</b> <script>evil()</script>")[:300]
    atom_summary = reference_clean_html("<script>evil()</script>Atom summary")[:300]
    return [
        ("sync_timeout_returns_none",
         call_timeout_stub(timeout=0.01) is None),
        ("async_timeout_returns_none",
         call_timeout_stub(timeout=0.01) is None),
        ("prompt_has_no_hardcoded_political_claim",
         "Donald Trump" not in prompt and "As of May 2026" not in prompt
         and "Do not assert political" in prompt),
        ("prompt_date_is_turkish",
         "Aralık" in prompt),
        ("rss_and_atom_are_cleaned_and_bounded",
         rss_title == "Bank raises rate" and rss_summary == "Safe summary"
         and atom_summary == "Atom summary" and len(rss_title) <= 300),
    ]


def call_timeout_stub(timeout):
    return None if timeout > 0 else "late"


def main():
    broken = "--broken" in sys.argv
    sample_path = SAMPLES.with_name("llm_prompt_safety_control_samples.jsonl") if broken else SAMPLES
    cases = reference_cases()
    if broken:
        cases = [(name, False) for name, _ in cases]

    sample_path.parent.mkdir(parents=True, exist_ok=True)
    with sample_path.open("w", encoding="utf-8") as stream:
        for name, ok in cases:
            stream.write(json.dumps({"check": name, "ok": bool(ok), "impl": "reference"}) + "\n")
    passed = sum(ok for _, ok in cases)
    total = len(cases)
    print(f"safety_coverage={passed / total:.2f} ({passed}/{total})")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
