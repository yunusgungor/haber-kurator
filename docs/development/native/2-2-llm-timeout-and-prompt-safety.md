# Story 2.2: LLM timeout ve prompt güvenliğini uygula (S-004)

- **Date:** 2026-12-21
- **Status:** done
- **Rigor Tier:** 2
- **Sprint:** SP-001 dışı — sonraki sprint adayı
- **Priority:** High
- **Story points:** 3
- **Assignee:** Developer
- **Epic:** Epic 2

<!-- YAML Frontmatter (auto-filled)
baseline_commit: 05d03a1
experiment_refs:
  - id: E-005
    scope: "AC-001, AC-002, AC-003"
    status: APPROVED
-->

<!-- Methodology record: docs/development/stories/S-004.md -->

## Story

As a güvenlik ve kalite sorumlusu,
I want LLM çağrılarının zaman aşımına uğramasını ve haber prompt'larına yalnızca sanitize edilmiş kaynak verisinin girmesini,
so that pipeline'ın kilitlenmesini, sabit siyasi iddiaları ve prompt enjeksiyonu riskini önlemek.

## Acceptance Criteria

1. [AC-001] **Given** LLM çağrısı `timeout` süresini aşıyor **When** `call_llm_sync` veya async yol çalıştırılır **Then** çağrı kesilir, `None`/güvenli hata dönülür ve pipeline devam eder.
   - Test: `tests/test_llm_prompt_safety.py::test_sync_llm_timeout_returns_none`, `tests/test_llm_prompt_safety.py::test_async_llm_timeout_returns_none`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_llm_prompt_safety.py -q`

2. [AC-002] **Given** `_generate_turkish_summary` prompt'u oluşturulur **When** prompt incelenir **Then** sabit "As of May 2026, Donald Trump..." benzeri siyasi/tarihsel iddia bulunmaz ve tarih Türkçe/yerel biçimde verilir.
   - Test: `tests/test_llm_prompt_safety.py::test_writer_prompt_has_no_hardcoded_political_claim`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_llm_prompt_safety.py -q`

3. [AC-003] **Given** RSS başlığı veya Atom özeti `<script>`/HTML etiketi içeriyor **When** haber nesnesi oluşturulur veya prompt'a eklenir **Then** `_clean_html` ve uzunluk sınırıyla temizlenmiş metin kullanılır; ham HTML prompt'a girmez.
   - Test: `tests/test_llm_prompt_safety.py::test_clean_html_strips_script_style_and_tags`, `tests/test_llm_prompt_safety.py::test_rss_title_and_atom_summary_are_sanitized_and_bounded`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_llm_prompt_safety.py -q`

## Technical Tasks

- [x] Task 1: `_call_llm_async`, `call_llm_sync` ve `call_llm_with_fallback` timeout ile sınırlandı; aşımda güvenli `None` döner (AC: AC-001)
- [x] Task 2: Writer prompt'undan sabit siyasi/tarihsel iddia kaldırıldı; tarih Türkçe ay adıyla verilir (AC: AC-002)
- [x] Task 3: `_clean_html` script/style bloklarını ve HTML'i temizler; RSS başlığı ve Atom özeti sanitize ve 300 karakterle sınırlandırılır (AC: AC-003)
- [x] Task 4: Regresyon testleri ve E-005 sözleşme bench'i eklendi; tam paket çalıştırıldı (AC: AC-001, AC: AC-002, AC: AC-003)

## Definition of Done

- [x] DoD-001: All acceptance criteria met (AC: AC-001, AC-002, AC-003)
  - Verify: `uv run pytest -q`
  - Evidence: `uv run pytest tests/test_llm_prompt_safety.py -q` → 5 passed; full suite 127 passed in 41.22s
- [x] DoD-002: Safety contract approved
  - Verify: `python3 scripts/bench/bench_llm_prompt_safety.py`
  - Evidence: E-005 APPROVED; safety_coverage=1.00 (5/5); control 0.00 (0/5)
- [x] DoD-003: Scope followed; existing contracts intact
  - Verify: `git diff --name-only`
  - Evidence: llm/writer/fetcher changed; publish gate untouched; 127 passed
- [x] DoD-004: Code review and QR completed
  - Verify: QR-004
  - Evidence: QR-004 APPROVED; epics.md Story 2.2 remains accurate

## Dev Notes

- `call_llm_sync` timeout parametresini kullanmıyordu; async çağrılar `asyncio.wait_for` ile sınırlandı.
- Politika/tarih sabiti prompt'tan kaldırıldı; tarih Türkçe ay adlarıyla üretiliyor.
- Atom yolu `_clean_html` kullanmıyordu; RSS başlığı da temizlenmiyordu. Artık ikisi de sanitize ve 300 karakterle sınırlı.

### Project Structure Notes

- Değişiklikler `haber_kurator/modules/llm.py`, `writer.py`, `fetcher.py`; testler `tests/test_llm_prompt_safety.py`.

### References

- [Source: docs/planning/epics.md#Story 2.2]
- [Source: docs/design/prds/prd-haber-kurator-2026-12-21/prd.md#FR-26]
- [Source: docs/design/architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md#AD-6, #AD-7]
- [Source: docs/experiments/E-005.md]

## Dev Agent Record

### Agent Model Used

### Debug Log References

### Completion Notes List

- LLM timeout, prompt sabiti temizliği ve RSS/Atom sanitizasyonu uygulandı; 5 yeni test ve 127 toplam test geçti.

### File List

- `haber_kurator/modules/llm.py`
- `haber_kurator/modules/writer.py`
- `haber_kurator/modules/fetcher.py`
- `tests/test_llm_prompt_safety.py`
- `scripts/bench/bench_llm_prompt_safety.py`
- `scripts/bench/llm_prompt_safety_samples.jsonl`
- `scripts/bench/llm_prompt_safety_control_samples.jsonl`
- `docs/experiments/E-005.md`
- `docs/development/native/2-2-llm-timeout-and-prompt-safety.md`
- `docs/development/stories/S-004.md`
- `docs/development/native/sprint-status.yaml`
- `docs/quality/QR-004.md`

### Change Log

- 2026-12-21: LLM timeout, prompt güvenliği ve RSS/Atom sanitizasyonu uygulandı; E-005 APPROVED, QR-004 APPROVED.
