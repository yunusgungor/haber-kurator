# Structural Scope: STRUCT-001 — Sürüm/ifade tutarlılık düzeltmeleri (davranışsız)

- **Status:** declared
- **Justification:** Bu değişiklikler ölçülebilir hiçbir davranış iddiası taşımaz: sürüm numarası senkronizasyonu, bayat sürüm/durum/fallback yorum ve docstring düzeltmeleri, stress test script başlığındaki sürüm metni. Hiçbir fonksiyon mantığı, veri akışı, regex veya eşik değişmiyor; plugin davranışı aynı kalıyor.
- **Scope:** plugin_registry.py, scripts/stress_test.sh, haber_kurator_core.py, haber_kurator/modules/models.py, tests/test_haber_kurator_core.py
- **Declared:** 21.12.2026
- **Reviewed-By:**

## What a reviewer must check

1. Does every path in `Scope` really make no measurable claim? A component that computes
   user-visible ranking is an experiment, not a scaffold.
2. Is the justification about the code, or about the schedule? "We needed to move" is not a
   justification.
3. Has the declaration grown since the last review? Scope creep is the failure mode: a
   scaffold record that quietly acquires the product is the exemption eating the rule.
4. If a claim moved into these paths, the declaration is wrong and the story fails. Open an
   experiment instead.
