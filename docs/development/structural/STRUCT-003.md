# Structural Scope: STRUCT-003 — Test paketi ve CI toparlama kapsamı

- **Status:** ratified
- **Justification:** Bu kapsamdaki değişiklikler ürün davranışına dair ölçülebilir bir iddia taşımaz: pytest koleksiyon yapılandırması, kök dizindeki eski `test_turkish.py` test-dışı scriptinin kaldırılması, Python 3.12 sürüm pinlemesi ve pin uyarınca `uv.lock` yeniden kilitlemesi, kök `__init__.py`'nin pytest'in üst-seviye importunda göreli import hatası vermemesini sağlayan paket-korumalı giriş noktası ve CI iş akışının aynı pytest komutunu çalıştırması yalnızca doğrulama kabuğunu onarır. Paket olarak Hermes yüklemesi aynı kalır. Üretim modülleri ve Memos retry davranışı bu kapsamın dışındadır; Memos retry iddiaları E-001 deney kaydına aittir.
- **Scope:** .github/workflows/ci.yml, pyproject.toml, uv.lock, tests/**, test_turkish.py, .python-version, __init__.py
- **Declared:** 21.12.2026
- **Reviewed-By:** QR-001

## What a reviewer must check

1. Does every path in `Scope` really make no measurable claim? Üretim kodu değişmiyor; yalnızca test/CI kabuğu ve sürüm pinlemesi düzenleniyor.
2. Is the justification about the code, or about the schedule? Gerekçe testlerin güvenilir çalışmasına dayanır.
3. Has the declaration grown since the last review? Kapsam yalnızca yukarıdaki globlarla sınırlıdır.
4. If a claim moved into these paths, the declaration is wrong and the story fails. Open an experiment instead. Davranışsal yayın/Memos düzeltmeleri S-002 ve S-003 kapsamındadır.
