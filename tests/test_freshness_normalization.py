"""Tests for date/freshness normalization (Story 2.1 / S-006)."""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from haber_kurator_core import HaberKuratorCore


TIMEZONES = [
    timezone(timedelta(hours=3)),
    timezone(timedelta(hours=-5)),
]

TURKISH_MONTHS = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]


def test_is_fresh_rfc2822_preserves_timezone_offset():
    """RFC 2822 dates keep their timezone offset and compare correctly in UTC."""
    now = datetime.now(timezone.utc)
    plus3 = timezone(timedelta(hours=3))

    recent = (now - timedelta(hours=47)).astimezone(plus3)
    old = (now - timedelta(hours=49)).astimezone(plus3)

    recent_str = recent.strftime("%a, %d %b %Y %H:%M:%S %z")
    old_str = old.strftime("%a, %d %b %Y %H:%M:%S %z")

    assert HaberKuratorCore._is_fresh(recent_str)
    assert not HaberKuratorCore._is_fresh(old_str)


def test_is_today_uses_utc_calendar_day_and_boundary():
    """_is_today uses the UTC calendar day after converting aware timestamps."""
    fixed_now = datetime(2026, 12, 24, 0, 30, tzinfo=timezone.utc)

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_now.astimezone(tz) if tz else fixed_now.replace(tzinfo=None)

    same_utc_day = datetime(
        2026, 12, 24, 0, 15, tzinfo=timezone.utc
    ).astimezone(timezone(timedelta(hours=-5)))
    same_utc_day_str = same_utc_day.strftime("%a, %d %b %Y %H:%M:%S %z")

    previous_utc_day = datetime(
        2026, 12, 23, 23, 45, tzinfo=timezone.utc
    ).astimezone(timezone(timedelta(hours=3)))
    previous_utc_day_str = previous_utc_day.strftime("%a, %d %b %Y %H:%M:%S %z")

    with patch("haber_kurator.modules.fetcher.datetime", FrozenDateTime):
        assert HaberKuratorCore._is_today(same_utc_day_str) is True
        assert HaberKuratorCore._is_today(previous_utc_day_str) is False


def test_turkish_month_dates_are_parsed_for_freshness():
    """Turkish month-name dates are parsed: old stale, recent fresh; unknown kept."""
    old = datetime.now(timezone.utc) - timedelta(days=60)
    old_date = f"{old.day} {TURKISH_MONTHS[old.month - 1]} {old.year}"
    assert not HaberKuratorCore._is_fresh(old_date)

    recent = datetime.now(timezone.utc) - timedelta(hours=5)
    recent_str = (
        f"{recent.day} {TURKISH_MONTHS[recent.month - 1]} {recent.year} "
        f"{recent.hour:02d}:{recent.minute:02d}"
    )
    assert HaberKuratorCore._is_fresh(recent_str)
    assert HaberKuratorCore._is_fresh(recent_str.upper())

    parsed = HaberKuratorCore._parse_published_utc("25 Eylül 2026 PAZARTESİ 14:30")
    assert parsed == datetime(2026, 9, 25, 14, 30, tzinfo=timezone.utc)

    # Unparseable text is kept (documented fail-open rule).
    assert HaberKuratorCore._is_fresh("tarih belirtilmemiş")
