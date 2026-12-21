# Story 1.2: Otomatik yayında doğrulama ve kalite kapılarını zorunlu kıl (S-003)

- **Date:** 2026-12-21
- **Status:** done
- **Rigor Tier:** 2
- **Sprint:** SP-001
- **Priority:** Medium
- **Story points:** 5
- **Assignee:** Developer
- **Epic:** Epic 1

<!-- YAML Frontmatter (auto-filled)
baseline_commit: e5ba94792ffa8bbfcda6e70d38e0413c3bc631e7
experiment_refs:
  - id: E-004
    scope: "AC-001, AC-002, AC-003, AC-004"
    status: APPROVED
-->

<!-- Methodology record: docs/development/stories/S-003.md -->

## Story

As a haber editörü,
I want `auto_publish`'in doğrulama eşiği altındaki veya kalite kapılarından geçmeyen taslakları Memos'a göndermemesini ve durumu yalnızca başarılı yayından sonra `published` yapmasını,
so that tek kaynaklı veya düşük kaliteli haberin yanlışlıkla yayınlanmasını önlemek.

## Acceptance Criteria

1. [AC-001] **Given** bir kümenin `verification_level` değeri `CONFIG["auto_publish_min_level"]` altında **When** `auto_publish` çalışır **Then** küme taslak/yayın aşamasına alınmaz, `blocked`/`skipped` sayılır ve Memos'a POST yapılmaz.
   - Test: `tests/test_publish_gate.py::test_low_verification_is_blocked_before_run_and_memos`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_publish_gate.py -q`

2. [AC-002] **Given** doğrulamalı kümenin taslağı `scan_slop` REJECT veya `hallucination_check` FAIL döndürüyor **When** `auto_publish` çalışır **Then** yayın engellenir, bulgular run klasörüne yazılır ve Memos çağrılmaz.
   - Test: `tests/test_publish_gate.py::test_slop_and_hallucination_rejections_are_blocked_with_report`, `tests/test_publish_gate.py::test_hallucination_fail_blocks_with_findings`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_publish_gate.py -q`

3. [AC-003] **Given** Memos POST başarısız oluyor **When** `auto_publish` tamamlanır **Then** run `published` durumuna geçmez, `failed` sayacı artar ve Memos çağrısı tek kez denenir.
   - Test: `tests/test_publish_gate.py::test_memos_failure_keeps_verified_state_and_calls_once`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_publish_gate.py -q`

4. [AC-004] **Given** Memos POST başarılı ve bir memo kimliği dönüyor **When** `auto_publish` tamamlanır **Then** run durumu `published` olur ve `articles` listesine memo kimliğiyle kaydedilir.
   - Test: `tests/test_publish_gate.py::test_memos_success_publishes_after_post_and_records_id`
   - Type: agent-verifiable
   - Measured: true
   - Verify: `uv run pytest tests/test_publish_gate.py -q`

## Technical Tasks

- [x] Task 1: `auto_publish` doğrulama kapısını `CONFIG["auto_publish_min_level"]` ile erken uygular; altındaki kümeler run oluşturmadan `blocked` sayılır ve Memos'a gitmez (AC: AC-001)
- [x] Task 2: `scan_slop` REJECT ve `hallucination_check` FAIL kapıları run klasörüne `publish-gate-report.md` yazarak yayını engeller (AC: AC-002)
  - [x] Subtask 2.1: Run `published` durumuna taşınmadan önce yaratılır (`human_review=True` ile ilk durum `verified` kalır)
  - [x] Subtask 2.2: Kapı bulguları slop ve halüsinasyon bulgularıyla rapor dosyasına yazılır
- [x] Task 3: Memos çağrısı yalnızca kapılar geçince tek kez yapılır; başarısızlıkta durum `verified` kalır ve `failed` artar (AC: AC-003)
- [x] Task 4: Başarılı Memos yanıtında `published` durumu POST sonrası güncellenir ve makale `memo_id` ile kaydedilir (AC: AC-004)
- [x] Task 5: Regresyon testleri `tests/test_publish_gate.py` altında eklendi; tam paket çalıştırıldı (AC: AC-001, AC-002, AC-003, AC-004)

## Definition of Done

- [x] DoD-001: All acceptance criteria met (AC: AC-001, AC-002, AC-003, AC-004)
  - Verify: `uv run pytest -q`
  - Evidence: `uv run pytest tests/test_publish_gate.py -q` → 5 passed; full suite 122 passed in 44.43s
- [x] DoD-002: Publish gate contract approved
  - Verify: `python3 scripts/bench/bench_publish_gate.py`
  - Evidence: E-004 APPROVED; gate_coverage=1.00 (5/5); control 0.00 (0/5)
- [x] DoD-003: Scope followed; existing Memos bridge and retry contracts intact
  - Verify: `git diff --name-only`
  - Evidence: writer gate/state order changed; adapter untouched; 122 passed
- [x] DoD-004: Code review and QR completed
  - Verify: QR-003
  - Evidence: QR-003 APPROVED; planning artifact reconciled (epics.md story 1.2 remains accurate)

## Dev Notes

- `auto_publish` önceden `published` durumunu Memos POST'tan önce yazıyor ve doğrulama/slop/halüsinasyon kapılarını uygulamıyordu.
- Run `publish_verified_news(c, human_review=True)` ile `verified` başlangıç durumunda yaratılır; `published` geçişi yalnızca Memos kimliği döndükten sonra `update_state` ile yapılır.
- Düşük doğrulamalı kümeler `active_runs` altında klasör oluşturmadan `blocked` sayacına eklenir.
- Kapı bulguları `publish-gate-report.md` dosyasına yazılır.

### Project Structure Notes

- Değişiklik `haber_kurator/modules/writer.py` içinde; yeni testler `tests/test_publish_gate.py`; deney bench `scripts/bench/bench_publish_gate.py`.

### References

- [Source: docs/planning/epics.md#Story 1.2]
- [Source: docs/design/prds/prd-haber-kurator-2026-12-21/prd.md#FR-25]
- [Source: docs/design/architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md#AD-1, #AD-2]
- [Source: docs/experiments/E-004.md]

## Dev Agent Record

### Agent Model Used

### Debug Log References

### Completion Notes List

- auto_publish doğrulama eşiği, slop/halüsinasyon kapıları ve Memos sonrası durum geçişi uygulandı; 5 yeni test ve 122 toplam test geçti.

### File List

- `haber_kurator/modules/writer.py`
- `tests/test_publish_gate.py`
- `scripts/bench/bench_publish_gate.py`
- `scripts/bench/publish_gate_samples.jsonl`
- `scripts/bench/publish_gate_control_samples.jsonl`
- `docs/experiments/E-004.md`
- `docs/development/native/1-2-publish-gate-and-state-consistency.md`
- `docs/development/stories/S-003.md`
- `docs/development/native/sprint-status.yaml`
- `docs/quality/QR-003.md`

### Change Log

- 2026-12-21: Story oluşturuldu; E-004 publish gate contract onaylandı.
- 2026-12-21: auto_publish doğrulama ve kalite kapıları, Memos sonrası published geçişi uygulandı; 122 test geçti, QR-003 APPROVED.
