"""LLM timeout and prompt/RSS sanitization contracts."""

import asyncio

from haber_kurator.modules import llm, writer, fetcher
from haber_kurator_core import HaberKuratorCore, NewsSource, SourceTier


def test_sync_llm_timeout_returns_none(monkeypatch):
    async def slow_call(*args, **kwargs):
        await asyncio.sleep(5)
        return "late"

    import sys
    module = type(sys)("agent.auxiliary_client")
    module.async_call_llm = slow_call
    sys.modules["agent"] = type(sys)("agent")
    sys.modules["agent.auxiliary_client"] = module
    try:
        result = llm.call_llm_sync([{"role": "user", "content": "hi"}], timeout=0.05)
        assert result is None
    finally:
        sys.modules.pop("agent.auxiliary_client", None)
        sys.modules.pop("agent", None)


def test_async_llm_timeout_returns_none(monkeypatch):
    async def slow_call(*args, **kwargs):
        await asyncio.sleep(5)
        return "late"

    import sys
    module = type(sys)("agent.auxiliary_client")
    module.async_call_llm = slow_call
    sys.modules["agent"] = type(sys)("agent")
    sys.modules["agent.auxiliary_client"] = module
    try:
        result = asyncio.run(llm.call_llm_with_fallback(
            [{"role": "user", "content": "hi"}], timeout=0.05
        ))
        assert result is None
    finally:
        sys.modules.pop("agent.auxiliary_client", None)
        sys.modules.pop("agent", None)


def test_writer_prompt_has_no_hardcoded_political_claim(monkeypatch):
    captured = {}

    def fake_call(messages, task="curator", timeout=60):
        captured["text"] = messages[0]["content"] + "\n" + messages[1]["content"]
        return "[Özet]\nHaber\n[Detaylar]\n- a\n[Kaynak]\n- b"

    monkeypatch.setattr(writer, "call_llm_sync", fake_call)
    mixin = writer.WriterMixin()
    mixin._llm_available = True
    cluster = {
        "story_title": "Bank rate decision",
        "items": [type("I", (), {"source_name": "Reuters", "title": "Rate", "url": "https://r.test", "summary": "s"})()],
        "sources": ["Reuters"], "best_url": "https://r.test",
    }
    article = mixin._generate_turkish_summary(cluster)
    assert article
    assert "Donald Trump" not in captured["text"]
    assert "As of May 2026" not in captured["text"]
    assert "Do not assert political or historical facts" in captured["text"]
    months = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
              "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    assert any(f"Current date: " in captured["text"] for _ in [0])
    assert any(m in captured["text"] for m in months)


def test_clean_html_strips_script_style_and_tags():
    core = HaberKuratorCore.__new__(HaberKuratorCore)
    cleaned = core._clean_html('<script>alert(1)</script><b>Hello</b> <style>x{}</style>world &amp; more')
    assert "<" not in cleaned and "alert" not in cleaned and "x{}" not in cleaned
    assert cleaned == "Hello world & more"


def test_rss_title_and_atom_summary_are_sanitized_and_bounded(monkeypatch):
    core = HaberKuratorCore.__new__(HaberKuratorCore)
    core._rss_cache = {}
    rss = b"""<rss version='2.0'><channel><item>
      <title>&lt;script&gt;bad&lt;/script&gt;Bank raises rate</title>
      <link>https://x.test/a</link>
      <description>&lt;b&gt;Safe summary&lt;/b&gt; &lt;script&gt;evil()&lt;/script&gt;</description>
    </item></channel></rss>"""
    monkeypatch.setattr(core, "_fetch_url_with_retry", lambda *a, **k: (rss, {}))
    src = NewsSource(name="X", base_url="https://x.test", category="news", tier=SourceTier.PRIMARY)
    items = core._fetch_rss_feed("https://x.test/rss", src)
    assert len(items) == 1
    assert "<" not in items[0].title and "bad" not in items[0].title
    assert "Bank raises rate" in items[0].title
    assert items[0].summary == "Safe summary"
    assert len(items[0].title) <= 300 and len(items[0].summary) <= 300

    atom = b"""<feed xmlns='http://www.w3.org/2005/Atom'><entry>
      <title>&lt;b&gt;Atom title&lt;/b&gt;</title>
      <link href='https://x.test/b'/>
      <summary>&lt;script&gt;evil()&lt;/script&gt;Atom summary</summary>
    </entry></feed>"""
    core._rss_cache = {}
    monkeypatch.setattr(core, "_fetch_url_with_retry", lambda *a, **k: (atom, {}))
    items = core._fetch_rss_feed("https://x.test/atom", src)
    assert len(items) == 1
    assert items[0].title == "Atom title"
    assert items[0].summary == "Atom summary"
