
# Story 2.1: Tarih ve tazelik filtrelerini düzelt (S-006)

- **Date:** 2026-12-21
- **Status:** done
- **Rigor Tier:** 2
- **Sprint:** SP-002
- **Priority:** High
- **Story points:** 3
- **Assignee:** Developer
- **Epic:** Epic 2

<!-- YAML Frontmatter (auto-filled)
baseline_commit: 830905e
experiment_refs: []
-->

<!-- Methodology record: docs/development/stories/S-006.md -->

## Story

As a haber kullanıcısı,
I want RSS tarih dizgilerinin saat dilimini koruyarak ayrıştırılmasını ve "bugün" filtresinin doğru takvim gününü kullanmasını,
so that yanlış gün/saat sınırında haberler dışarıda kalmaz veya eski haberler içeride kalmaz.

## Acceptance Criteria

1. [AC-001] **Given** `published` RFC 2822 biçiminde `+0300` saat dilimi içeriyor **When** `_is_fresh` çağrılır **Then** saat dilimi korunur ve UTC'ye normalize edilerek karşılaştırma doğru yapılır (47 saat önceki +0300 tarih taze, 49 saat önceki +0300 tarih eski sayılır).
   - Test: `tests/test_freshness_normalization.py::test_is_fresh_rfc2822_preserves_timezone_offset`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_freshness_normalization.py -q`

2. [AC-002] **Given** `_is_today` çağrılıyor **When** gün sınırı UTC takvim gününe göre değerlendirilir **Then** dokümantasyon ile kod aynı UTC kuralını uygular; UTC gün sınırı yakınındaki aware saat dilimleri UTC'ye çevrilerek karşılaştırılır ve sınır senaryosu test edilir.
   - Test: `tests/test_freshness_normalization.py::test_is_today_uses_utc_calendar_day_and_boundary`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_freshness_normalization.py -q`

3. [AC-003] **Given** `published` Türkçe ay adlı bir tarih metni (örn. "25 Eylül 2026") içeriyor **When** `_is_fresh` çağrılır **Then** Türkçe ay adı ayrıştırılır; eski Türkçe tarih stale, son 48 saat içindeki Türkçe tarih fresh döner. Ayrıştırılamayan biçimler belgelenmiş "unparseable → keep" kuralıyla korunur.
   - Test: `tests/test_freshness_normalization.py::test_turkish_month_dates_are_parsed_for_freshness`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_freshness_normalization.py -q`

## Technical Tasks

- [x] Task 1: `_is_fresh` RFC 2822 ayrıştırmasını saat dilimini koruyacak şekilde düzelt (`email.utils.parsedate_to_datetime`; naive sonuç UTC varsayılır; UTC'ye normalize edip `now` ile karşılaştır) (AC: AC-001)
  - [x] Subtask 1.1: Mevcut `strptime(published[:25], ...)` zaman dilimini atan davranışı kaldır
  - [x] Subtask 1.2: `+0300` gibi ofsetli tarihlerde 47 saat/fresh ve 49 saat/stale sınır testleri ekle
- [x] Task 2: `_is_today` UTC takvim günü kuralını kod ve docstring'de tekilleştir; aware tarihleri UTC'ye çevirip `.date()` al; UTC gün sınırı senaryosunu test et (AC: AC-002)
  - [x] Subtask 2.1: Docstring'deki "local timezone" ifadesini UTC kuralıyla değiştir
  - [x] Subtask 2.2: Aware `+0300`/`-0500` tarihlerin UTC gün sınırında doğru sınıflandığını doğrula
- [x] Task 3: Türkçe ay adlarını (Ocak–Aralık, büyük/küçük harf duyarsız) ayrıştıran yardımcı ekle ve `_is_fresh` içinde kullan; eski Türkçe tarih stale, yeni tarih fresh; bilinmeyen biçim fail-open keep (AC: AC-003)
  - [x] Subtask 3.1: Mevcut yıl-fallback davranışını koru (`test_is_fresh_old_year_in_text`, `test_is_fresh_current_year_in_text` geçmeli)
  - [x] Subtask 3.2: "25 Eylül 2026" ve saat içeren Türkçe tarih biçimlerini destekle
- [x] Task 4: `tests/test_freshness_normalization.py` testlerini ekle ve tüm paketi regresyona karşı çalıştır (AC: AC-001, AC: AC-002, AC: AC-003)

### Review Findings

- [x] [Review][Patch] Türkçe ay adları büyük harf İ/I ile ayrıştırılmıyor; PAZARTESİ saati kaybediliyor [haber_kurator/modules/fetcher.py:376-382]
- [x] [Review][Patch] Küçük harf z ISO-8601 soneki reddediliyor; rstrip('Z') birden çok Z kabul ediyor [haber_kurator/modules/fetcher.py:368]
- [x] [Review][Patch] Geçersiz gün değeri sonraki ay eşleşmelerini kesiyor [haber_kurator/modules/fetcher.py:387-391]
- [x] [Review][Patch] _is_today içindeki date-prefix dalı ölü kod [haber_kurator/modules/fetcher.py:432-436]
- [x] [Review][Patch] _is_today UTC gece yarısı rollover test yarışı [tests/test_freshness_normalization.py:42-59]
- [x] [Review][Patch] Türkçe tarih testi sabit '25 Eylül 2026' tarihine bağlı (saat-bağımlı) [tests/test_freshness_normalization.py:64-65]
- [x] [Review][Patch] S-006 ve native story QR/DoD metadata tutarsızlıkları [docs/development/stories/S-006.md:39-58]
- [x] [Review][Patch] _is_fresh docstring 'Turkish/DMY' ve 'unparseable→keep' fazla iddialı [haber_kurator/modules/fetcher.py:397-412]
- [x] [Review][Patch] _is_fresh fallback yıl kontrolü naive local time kullanıyor [haber_kurator/modules/fetcher.py:410-411]
- [x] [Review][Defer] Gelecek tarihli zaman damgaları koşulsuz taze sayılıyor [haber_kurator/modules/fetcher.py:407] — deferred, pre-existing

## Definition of Done

- [x] DoD-001: All acceptance criteria met (AC: AC-001, AC: AC-002, AC: AC-003)
  - Verify: `uv run pytest tests/test_freshness_normalization.py -q`
  - Evidence: 3 passed
- [x] DoD-002: Unit tests added and passing; full regression suite passes (AC: AC-001, AC: AC-002, AC: AC-003)
  - Verify: `uv run pytest -q`
  - Evidence: 130 passed in 52.14s
- [x] DoD-003: Timezone rule and unparseable→keep behavior documented consistently in code (AC: AC-002, AC: AC-003)
  - Verify: docstring/code review (`_is_fresh`, `_is_today`)
  - Evidence: `_is_today` docstring UTC'ye güncellendi; `_is_fresh` docstring parser kapsamı, UTC normalizasyonu ve eski yıl fallback istisnasını belirtiyor
- [x] DoD-004: Code review completed
  - Verify: QR record created
  - Evidence: docs/quality/QR-005.md (APPROVED)

## Dev Notes

- Mevcut kod `haber_kurator/modules/fetcher.py` içinde: `_parse_published_utc` (satır ~354), `_is_fresh` (satır ~395) ve `_is_today` (satır ~420).
- **Bug 1:** RFC 2822 ayrıştırması `published[:25]` kesip `%z` olmadan `strptime` kullanıyor; `+0300` gibi saat dilimi atılıyor ve naive UTC varsayılıyor. Çevrimdışı testte 47 saat önceki +0300 tarih aslında 50 saat UTC geçmişte kalır.
- **Bug 2:** `_is_today` docstring "local timezone" diyor, kod `datetime.now(timezone.utc).date()` ve aware `dt.date()` kullanıyor; aware tarih kendi diliminde gün üretir, UTC'ye çevrilmiyor. Proje kuralı (PRD FR-05, project-context) tüm tarih karşılaştırmalarının UTC'ye normalize edilmesini söyler → tek kural UTC kabul edildi.
- **Bug 3:** "25 Eylül 2026" gibi Türkçe ay adlı tarihler ayrıştırılmıyor; yalnızca yıl-fallback metin kontrolü çalışıyor.
- **Preserve:** mevcut `tests/test_haber_kurator_core.py` içindeki `test_is_fresh_*` testleri (boş tarih → True, yıl-fallback, custom max_age, ISO) geçmeye devam etmeli.
- **Stdlib yeterli:** yeni bağımlılık ekleme; `email.utils.parsedate_to_datetime` ve `datetime` kullan.
- **Başarısızlık davranışı:** ayrıştırılamayan tarih hâlâ fail-open `True` (keep) — backend veya biçim değişikliğinde haber kaybını önler.
- **Rigor Tier 2** — ölçüm temeli deterministik `Test:` spesifikasyonları; ayrı E kaydı gerektirmez; QR yine zorunlu.

### Project Structure Notes

- Değişiklikler `haber_kurator/modules/fetcher.py`; yeni testler `tests/test_freshness_normalization.py`.
- Mevcut `_fetch_rss_feed` RSS `pubDate` ve Atom `published` alanlarını olduğu gibi `published` alanına yazar; ayrıştırma yalnızca `_is_fresh`/`_is_today` içinde yapılır.

### References

- [Source: docs/planning/epics.md#Story 2.1]
- [Source: docs/design/prds/prd-haber-kurator-2026-12-21/prd.md#FR-04, #FR-05]
- [Source: docs/design/architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md#AD-4]
- [Source: docs/project-context.md#Critical Implementation Rules]
- [Source: docs/development/IR-002.md]
- [Source: docs/development/SP-002.md]

## Dev Agent Record

### Agent Model Used

deepseek-v4.1-flash (Claude Code)

### Debug Log References

- `uv run pytest tests/test_freshness_normalization.py -q` → 3 passed
- `uv run pytest -q` → 130 passed in 52.14s

### Completion Notes List

- `_parse_published_utc` yardımcısı RFC 2822 (`email.utils.parsedate_to_datetime`, offset korunur), ISO-8601 ve Türkçe ay adlı tarihleri aware UTC'ye normalize eder.
- `_is_fresh` ve `_is_today` aynı yardımcıyı kullanır; `_is_today` UTC takvim gününe göre karşılaştırır ve docstring'i UTC kuralına güncellendi.
- Ayrıştırılamayan tarih hâlâ fail-open `True` (keep); mevcut yıl-fallback korundu.

### File List

- `haber_kurator/modules/fetcher.py`
- `tests/test_freshness_normalization.py`

### Change Log

- 2026-12-23: Tarih/tazelik normalizasyonu düzeltildi, yeni testler eklendi.

## Quality Record (QR)

| DoD Item | Status | Evidence | Date |
|----------|--------|----------|------|
| DoD-001 | ✅ passed | 3 focused tests passed | 2026-12-24 |
| DoD-002 | ✅ passed | 130 passed in 42.28s | 2026-12-24 |
| DoD-003 | ✅ passed | `_is_fresh` / `_is_today` docstring'leri güncellendi | 2026-12-24 |
| DoD-004 | ✅ passed | QR-005 APPROVED | 2026-12-24 |

### QR Summary

- **Total DoD Items**: 4
- **Passed**: 4
- **Failed**: 0
- **QR Record Path**: docs/quality/QR-005.md
