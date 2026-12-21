"""Publish gate and state-order contracts for auto_publish."""

from unittest.mock import patch

import pytest

from haber_kurator_core import HaberKuratorCore, FetchedNewsItem, SourceTier
from haber_kurator.modules import writer


def _item(name, url, tier):
    return FetchedNewsItem(
        title="Central bank raises interest rate to 25 percent",
        url=url,
        source_name=name,
        source_tier=tier,
        summary="The central bank announced it raised the rate to 25 percent.",
        category="business",
    )


def _cluster(items, slug_title="Central bank raises interest rate to 25 percent"):
    sources = [i.source_name for i in items]
    return {
        "story_title": slug_title,
        "items": items,
        "sources": sources,
        "source_tiers": [i.source_tier.value for i in items],
        "source_count": len(sources),
        "tier_count": {
            "primary": sum(1 for i in items if i.source_tier == SourceTier.PRIMARY),
            "major": sum(1 for i in items if i.source_tier == SourceTier.MAJOR),
            "specialized": sum(1 for i in items if i.source_tier == SourceTier.SPECIALIZED),
        },
        "categories": ["business"],
        "best_url": items[0].url if items else "",
    }


@pytest.fixture
def core(tmp_path, monkeypatch):
    monkeypatch.setattr(writer.time, "sleep", lambda *_: None)
    c = HaberKuratorCore(tmp_path)
    c.setup()
    c._llm_available = False
    return c


HIGH_ITEMS = [
    _item("Reuters", "https://reuters.com/rate", SourceTier.PRIMARY),
    _item("Associated Press (AP)", "https://apnews.com/rate", SourceTier.PRIMARY),
]
LOW_ITEMS = [_item("Local Paper", "https://local.test/rate", SourceTier.SPECIALIZED)]


def _run(core, cluster, post_memo):
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(core, "fetch_all_news", lambda *a, **k: cluster["items"])
    monkeypatch.setattr(core, "cluster_stories", lambda items: [cluster])
    monkeypatch.setattr(core, "scan_slop", lambda text: {
        "score": "PASS", "tier1_count": 0, "tier2_count": 0,
        "tier3_count": 0, "bonus_count": 0, "findings": [],
        "all_findings": [],
    })
    monkeypatch.setattr(core, "hallucination_check", lambda slug: {
        "pass": True, "total_findings": 0, "findings": [],
    })
    monkeypatch.setattr(core, "post_to_memos", post_memo)
    try:
        return core.auto_publish(max_articles=5)
    finally:
        monkeypatch.undo()


def test_low_verification_is_blocked_before_run_and_memos(core):
    calls = []
    result = _run(core, _cluster(LOW_ITEMS, "Local rate report"), lambda *a: calls.append(a))
    assert result["blocked"] == 1
    assert result["published"] == 0
    assert calls == []
    assert not any(core.active_runs.iterdir())


def test_slop_and_hallucination_rejections_are_blocked_with_report(core):
    calls = []
    cluster = _cluster(HIGH_ITEMS)
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(core, "fetch_all_news", lambda *a, **k: cluster["items"])
    monkeypatch.setattr(core, "cluster_stories", lambda items: [cluster])
    monkeypatch.setattr(core, "scan_slop", lambda text: {
        "score": "REJECT", "tier1_count": 3, "tier2_count": 0,
        "tier3_count": 0, "bonus_count": 0, "findings": ["groundbreaking"],
        "all_findings": ["groundbreaking"],
    })
    monkeypatch.setattr(core, "hallucination_check", lambda slug: {
        "pass": True, "total_findings": 0, "findings": [],
    })
    monkeypatch.setattr(core, "post_to_memos", lambda *a: calls.append(a))
    try:
        result = core.auto_publish(max_articles=5)
        slug = next(core.active_runs.iterdir()).name
        assert result["blocked"] == 1
        assert result["published"] == 0
        assert calls == []
        assert core.get_state(slug) == "verified"
        report = (core.active_runs / slug / "publish-gate-report.md").read_text(encoding="utf-8")
        assert "REJECT" in report and "BLOCKED" in report
    finally:
        monkeypatch.undo()


def test_hallucination_fail_blocks_with_findings(core):
    calls = []
    cluster = _cluster(HIGH_ITEMS)
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(core, "fetch_all_news", lambda *a, **k: cluster["items"])
    monkeypatch.setattr(core, "cluster_stories", lambda items: [cluster])
    monkeypatch.setattr(core, "scan_slop", lambda text: {
        "score": "PASS", "tier1_count": 0, "tier2_count": 0,
        "tier3_count": 0, "bonus_count": 0, "findings": [], "all_findings": [],
    })
    finding = {"type": "unsourced_statistic", "severity": "high", "text": "25 percent"}
    monkeypatch.setattr(core, "hallucination_check", lambda slug: {
        "pass": False, "total_findings": 1, "findings": [finding],
    })
    monkeypatch.setattr(core, "post_to_memos", lambda *a: calls.append(a))
    try:
        result = core.auto_publish(max_articles=5)
        slug = next(core.active_runs.iterdir()).name
        assert result["blocked"] == 1
        assert result["published"] == 0
        assert calls == []
        assert core.get_state(slug) == "verified"
        report = (core.active_runs / slug / "publish-gate-report.md").read_text(encoding="utf-8")
        assert "unsourced_statistic" in report and "BLOCKED" in report
    finally:
        monkeypatch.undo()


def test_memos_failure_keeps_verified_state_and_calls_once(core):
    calls = []
    cluster = _cluster(HIGH_ITEMS)
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(core, "fetch_all_news", lambda *a, **k: cluster["items"])
    monkeypatch.setattr(core, "cluster_stories", lambda items: [cluster])
    monkeypatch.setattr(core, "scan_slop", lambda text: {
        "score": "PASS", "tier1_count": 0, "tier2_count": 0,
        "tier3_count": 0, "bonus_count": 0, "findings": [], "all_findings": [],
    })
    monkeypatch.setattr(core, "hallucination_check", lambda slug: {
        "pass": True, "total_findings": 0, "findings": [],
    })

    def fail_post(*args):
        calls.append(args)
        return None

    monkeypatch.setattr(core, "post_to_memos", fail_post)
    try:
        result = core.auto_publish(max_articles=5)
        slug = next(core.active_runs.iterdir()).name
        assert result["failed"] == 1
        assert result["published"] == 0
        assert len(calls) == 1
        assert core.get_state(slug) == "verified"
    finally:
        monkeypatch.undo()


def test_memos_success_publishes_after_post_and_records_id(core):
    calls = []
    states_during_post = []
    cluster = _cluster(HIGH_ITEMS)
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(core, "fetch_all_news", lambda *a, **k: cluster["items"])
    monkeypatch.setattr(core, "cluster_stories", lambda items: [cluster])
    monkeypatch.setattr(core, "scan_slop", lambda text: {
        "score": "PASS", "tier1_count": 0, "tier2_count": 0,
        "tier3_count": 0, "bonus_count": 0, "findings": [], "all_findings": [],
    })
    monkeypatch.setattr(core, "hallucination_check", lambda slug: {
        "pass": True, "total_findings": 0, "findings": [],
    })

    def ok_post(*args):
        calls.append(args)
        states_during_post.extend(rs.state for rs in core._state_cache.values())
        return "memo-42"

    monkeypatch.setattr(core, "post_to_memos", ok_post)
    try:
        result = core.auto_publish(max_articles=5)
        slug = next(core.active_runs.iterdir()).name
        assert result["published"] == 1
        assert len(calls) == 1
        assert result["articles"][0]["memo_id"] == "memo-42"
        assert "published" not in states_during_post
        assert core.get_state(slug) == "published"
    finally:
        monkeypatch.undo()
