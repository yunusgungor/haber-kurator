# Structural Scope: STRUCT-002 — Eşik yapılandırması, doküman senkronu, CI ve eski test scriptinin kaldırılması

- **Status:** declared
- **Justification:** Bu kapsamdaki değişiklikler ölçülebilir yeni bir davranış üretmez: otomatik yayın eşiği 2 sabiti aynı varsayılan değerle `CONFIG["auto_publish_min_level"]` altına taşınır (etkin davranış aynı), kaynak sayısı doküman metinleri tek doğruluk kaynağı JSON'daki 36 değerine çekilir, GitHub Actions iş akışı pytest çalıştırır ve kaldırılmış API sembollerine başvuran eski `scripts/stress_test.sh` kaldırılır. Memos retry davranışsal değişikliği bu kaydın dışındadır; onu E-001 deney kaydı kapsar.
- **Scope:** haber_kurator/modules/models.py, haber_kurator/modules/fetcher.py, README.md, SKILL.md, USER_GUIDE.md, plugin.yaml, AGENTS.md, .github/workflows/ci.yml, scripts/stress_test.sh, docs/project-context.md
- **Declared:** 21.12.2026
- **Reviewed-By:**

## What a reviewer must check

1. Does every path in `Scope` really make no measurable claim? Retry davranışı E-001'de ölçülür; bu kapsamda davranış değişmez.
2. Is the justification about the code, or about the schedule? Gerekçe davranış korumasına dayanır.
3. Has the declaration grown since the last review? Kapsam yalnızca listedeki dosyalardır.
4. If a claim moved into these paths, the declaration is wrong and the story fails. Open an experiment instead.
