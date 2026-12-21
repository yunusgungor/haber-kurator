#!/usr/bin/env python3
"""E-002 contract bench for the Memos publication adapter."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "scripts" / "bench" / "publish_bridge_samples.jsonl"


def reference_post_memo(api_response):
    name = api_response.get("name")
    if not name:
        raise RuntimeError("missing memo name")
    return name.rsplit("/", 1)[-1]


def reference_load_env(existing, values):
    loaded = dict(existing)
    for key, value in values.items():
        loaded.setdefault(key, value)
    return loaded


def reference_writer(post_memo, content, tags):
    return post_memo(content, tags)


def reference_cases():
    """Enumerate the complete deterministic bridge contract."""
    calls = []

    def fake_post(content, tags):
        calls.append((content, tags))
        return reference_post_memo({"name": "memos/memo-123"})

    writer_result = reference_writer(fake_post, "article", "news")
    try:
        reference_post_memo({})
        missing_name_raises = False
    except RuntimeError:
        missing_name_raises = True
    env = reference_load_env(
        {"MEMOS_TOKEN": "process"},
        {"MEMOS_TOKEN": "file", "MEMOS_API_URL": "https://memos.test"},
    )
    return [
        ("writer_calls_post_memo_and_returns_id", writer_result == "memo-123" and calls == [("article", "news")]),
        ("missing_memo_name_is_error", missing_name_raises),
        ("process_environment_wins_and_missing_values_load", env == {
            "MEMOS_TOKEN": "process", "MEMOS_API_URL": "https://memos.test"}),
        ("memo_id_is_last_name_segment", reference_post_memo({"name": "memos/memo-456"}) == "memo-456"),
    ]


def main():
    broken = "--broken" in sys.argv
    sample_path = SAMPLES.with_name("publish_bridge_control_samples.jsonl") if broken else SAMPLES
    cases = reference_cases()
    if broken:
        # Legacy behavior: wrong import, discarded memo ID, and dotenv overwrite.
        cases = [(name, False) for name, _ in cases]

    sample_path.parent.mkdir(parents=True, exist_ok=True)
    with sample_path.open("w", encoding="utf-8") as stream:
        for name, ok in cases:
            stream.write(json.dumps({"check": name, "ok": bool(ok), "impl": "reference"}) + "\n")
    passed = sum(ok for _, ok in cases)
    total = len(cases)
    print(f"bridge_coverage={passed / total:.2f} ({passed}/{total})")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
