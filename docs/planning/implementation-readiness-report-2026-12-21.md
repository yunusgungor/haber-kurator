---
stepsCompleted: [1, 2, 3, 4, 5, 6]
inputDocuments:
  - docs/design/prds/prd-haber-kurator-2026-12-21/prd.md
  - docs/design/architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md
  - docs/planning/epics.md
  - docs/planning/sprint-change-proposal-2026-12-21.md
  - docs/experiments/E-001.md
---

# Implementation Readiness Assessment Report

**Date:** 2026-12-21
**Project:** haber-kurator

## External Dependency and Integrated Project Readiness

| Candidate / selected component | Version/ref and primary sources | Compatibility and integration boundary | Maintenance, license, security | Gap / action |
|---|---|---|---|---|
| Hermes Agent Plugin API | Manifest v3.1.0 (`plugin.yaml`, `docs/project-context.md`) | `register(ctx)`: tool/hook/command/CLI/skill kayıt yüzeyleri; Python >=3.12 | Dış çalışma zamanı; bu makinede Hermes home mevcut değil | Canlı Hermes entegrasyon duman testi yok — S-001 sonrası kopyalanarak doğrulanmalı |
| Memos REST API v1 | `.env.example`: `https://memos.googig.cloud/api/v1/memos`; `memos_cli.py`; E-001 sözleşmesi | POST/PATCH/DELETE; Bearer token; 15s timeout; 429/5xx retry (POST timeout hariç) | E-001 APPROVED (retry_coverage 1.0, n=7); token yalnızca env'den | `WriterMixin.post_to_memos` gerçek API'yi çağırmıyor (`create_memo` yok) → S-002 P0 |
| Python runtime / paket yönetimi | `pyproject.toml` (`>=3.12`), `.github/workflows/ci.yml` (3.12), yerel ortam 3.14.7 | `uv sync --extra dev` + pytest; plugin bağımlılığı yalnızca `rich>=13.0.0` | Apache/MIT bağımlılık lisansları; `torch`/`sentence-transformers` kurulumu ağır | Python 3.12 pinlenmeli; ağır embedding bağımlılıkları opsiyonel extra'ya taşınmalı → S-005/S-001 |
| RSS / Google News kaynakları | `sources/news_sources.json` (36 kaynak: 5 PRIMARY, 17 MAJOR, 14 SPECIALIZED) | stdlib `urllib.request` + `ThreadPoolExecutor`; timeout/retry; RSS 2.0 + Atom | Kaynak URL'leri canlı doğrulanmadı; içerik güvenilmeyen veri | Başlık/Atom sanitizasyonu ve tarih ayrıştırma düzeltmeleri → S-004/S-006 |
| pytest | `>=9.0`; mevcut testler 103 + 7 = 110 test | `tests/` paketi + kök `__init__.py`/`test_turkish.py` etkileşimi koleksiyonu kırıyor | MIT; testler ağsız mock'lu olmalı | Yapılandırma/import düzeltmesi → S-001; CI şu an kırmızı |

## Document Inventory — Step 1

### PRD Files Found
- `docs/design/prds/prd-haber-kurator-2026-12-21/prd.md` (run folder — current layout; whole document)

### Architecture Files Found
- `docs/design/architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md` (run folder — current layout; whole document)

### Epics & Stories Files Found
- `docs/planning/epics.md` (whole document; 4 epics, 8 stories, FR-01–FR-27 coverage)
- `docs/planning/sprint-change-proposal-2026-12-21.md` (onaylı course correction girdisi)

### UX Design Files Found
- Yok — `docs/design/ux-designs/` boş; ürün CLI/plugin yüzeyli olduğundan UX tasarım sözleşmesi uygulanabilir değil.

### Supporting Records
- `docs/experiments/E-001.md` — APPROVED, Memos transient retry sözleşmesi
- `docs/project-context.md` — proje kuralları (test/CI bölümü kısmen bayat)

### Issues Found
- Duplicate formats: Yok
- Missing documents: UX (N/A — CLI/plugin), IR/SP/story kayıtları henüz yok (bu akış ve sprint-planning üretecek)
- Known stale doc: `docs/project-context.md` → stress_test/CI yok ifadeleri (S-007/S-008 kapsamı)

## PRD Analysis

### Functional Requirements

FR-01: Sistem JSON kaynak kataloğunu `sources/news_sources.json` yolundan yükler; aday yollar plugin root, `~/.hermes/plugins/haber-kurator/` ve CWD sırasıyla denenir; `HABER_SOURCES_JSON` yolu ezer; dosya yoksa boş sözlük döner.
FR-02: Kullanıcı kategori (`news`, `technology`, `business`, `science`) ve ülke (`turkey`, `global`) filtreleriyle kaynak alt kümesi seçebilir; her kaynak Tier, ağırlık, dil ve aktiflik bilgisini taşır.
FR-03: Sistem beslemeleri `ThreadPoolExecutor` ile paralel çeker; retry/backoff ve timeout uygular; başarısız kaynak akışı durdurmaz ve hata loglanır.
FR-04: Başlık benzerliğine göre tekilleştirme, promo/reklam eleme, varsayılan 48 saat (trending 24 saat) tazelik ve `today_only` takvim günü filtresi uygulanır.
FR-05: Tüm tarih karşılaştırmaları UTC'ye normalize edilir; naive/aware karışımı hata vermez.
FR-06: Maddeler başlık benzerliğiyle kümelere bölünür; embedding varsa `all-MiniLM-L6-v2` kosinüs eşiği 0.18, yoksa Türkçe karakter normalize anahtar-kelime eşiği 0.05 kullanılır; kümeler kaynak sayısına göre sıralanır.
FR-07: Her kaynak başlık+özetinden iddialar çıkarılır; 2+ bağımsız kaynakta geçen iddia `confirmed` sayılır; sayısal çelişkiler seviyeyi düşürür ve rapor `fact-check-report.md`'ye yazılır.
FR-08: Doğrulama seviyesi kademelerden hesaplanır; `CONFIG["min_verification_level"]` üstü `is_safe_to_publish` döner; rapor PASS/BLOCKED karar satırı içerir.
FR-09: `search_news` Google News RSS üzerinden arar, tekilleştirir, kümeler ve doğrular; sonuçlar doğrulanmış kümeler üstte sıralanır.
FR-10: `create_news_run` mevcut slug'ı ezmez; yeni run için `haber-object.md`, `idea.md`, `fact-check-report.md`, `context.md` oluşturur; eşik üstü VERIFIED/verified, altı REWRITE/captured başlar.
FR-11: Durumlar `captured → verified → published → corrected → archived` ve `STATE_TRANSITIONS` izinli geçişlerle değişir; eski adlar `STATE_ALIAS_MAP` ile normalize edilir; aynı durum idempotenttir; `force=True` yalnızca dosya sistemi kurtarmada kullanılır.
FR-12: Durum önbelleği `.state_cache/state.db` SQLite'ta tutulur; legacy JSON otomatik taşınır; `sync_state` durumu run dosyalarından yeniden türetir.
FR-13: Yalnızca `published` veya `corrected` run için `correction.md` yazılır; durum `corrected` olur; retraction ve correction ayrı bloklar taşır.
FR-14: VERIFIED run için `generate_brief` kaynak atıf zorunluluğu ve fact-check raporuyla `brief.md` üretir; LLM yoksa açıklayıcı hata döner.
FR-15: `generate_news` LLM varsa Türkçe özet, yoksa şablon üretir; her iki yol `[Özet]`, `[Detaylar]`, `[Kaynak]` yapısını ve varsa `#DoğrulanmışHaber` etiketini üretir.
FR-16: Sistem `MEMOS_API_URL` ve `MEMOS_TOKEN` ile POST/PATCH/DELETE yapar; token yoksa açık `RuntimeError` verir; tüm istekler timeout'ludur; başarılı POST sonrası memo kimliği döner.
FR-17: `auto_publish` haberleri çeker, kümeleri doğrular, `level*1000 + source_count` önceliğiyle ilk N kümeyi işler; var olan run'ları atlar; Brief, Taslak, Slop taraması ve rubrik öz-değerlendirmesi yazıp durumu `published` yapar ve Memos'a gönderir.
FR-18: Metin 4 kademeli regex listesiyle taranır; REJECT / REVISE / PASS skoru ve kademe bazlı bulgular döner.
FR-19: Taslakta atıfsız sayı/istatistik, spekülatif dil, atıfsız alıntı ve belirsiz atıf kalıpları bulunur; yüksek önemli bulgu yoksa PASS'tir.
FR-20: 12 puanlık rubrik (eşik 8/12) LLM ile değerlendirilir; postmortem `feedback.md` yazar ve durumu değiştirmez; üslup profili güncellenebilir pattern listesi üretir.
FR-21: `register(ctx)` `haber_kurator_manager`, `haber_kurator_retriever` ve `memos_publisher` araçlarını, `/haber` slash komutunu, `hermes haber` CLI'sını, hook'ları ve skill kaydını yapar; araç yanıtları JSON string'dir ve hatalar `{"error": ...}` döner.
FR-22: Retriever `sources`, `source_summary`, `strategy`, `voice`, `run`, `stores`, `learnings` kategorilerinden içerik döndürür; `run` kategorisinde slug yoksa hata döner.
FR-23: `setup`, `audit`, `list`, `get_next_actions`, `scan_slop`, `search_runs`, `get_all_runs`, `archive_run`, `sync_state` aksiyonları; `on_session_start` sürüm loglar; `post_tool_call` `fact-check-report.md` → `verified`, `correction.md` → `corrected` yapar.

Total FRs (PRD): 23. Course correction ile eklenen FR-24–FR-27 epics.md envanterinde ayrıca izlenir.

### Non-Functional Requirements

NFR-01 (Güvenlik): `MEMOS_TOKEN` yalnızca ortamdan okunur, log/çıktıya yazılmaz ve yalnızca `MEMOS_API_URL` hedefine gider; tüm dış HTTP çağrıları timeout'ludur.
NFR-02 (Güvenlik — güvenilmeyen içerik): RSS/HTML içeriği güvenilmeyen veri olarak işlenir; ham şüpheli HTML veya prompt'a enjekte edilebilecek etiketler LLM'e aktarılmaz.
NFR-03 (Güvenilirlik): Durum için dosya sistemi kaynak doğru, SQLite türetilmiş önbellektir; önbellek kaybında `sync_state(force=True)` kurtarır; bozuk/izin kilitli/0 bayt veri çökme yerine güvenli varsayılana düşer.
NFR-04 (Kodlama/UTF-8): Tüm dosya okuma/yazmada `encoding="utf-8"`, JSON çıktılarında `ensure_ascii=False`; Türkçe karakterler literal yazılır.
NFR-05 (Bağımlılık sınırı): Ağır ve opsiyonel bağımlılıklar (`torch`, `sentence-transformers`, `dotenv`) top-level zorunlu import edilmez; minimum kurulumda ürün fallback ile çalışır; CI testleri model indirmeden geçer.
NFR-06 (Test/CI): Birim testleri ağ çağrısı ve gerçek `time.sleep` beklemesi yapmaz; CI her push/PR'da `uv run pytest` çalıştırır ve yeşil olmadan merge yapılmaz.
NFR-07 (Performans): RSS çekimi `ThreadPoolExecutor` ile paraleldir; SQLite durum önbelleği dosya taramasına tercih edilir; yeni ağ/LLM döngüleri seri ve retry'siz yazılmaz.
NFR-08 (Bakım/Tutarlılık): Sürüm `pyproject.toml`, `plugin.yaml` ve `models.VERSION` arasında senkron tutulur; yeni zorunlu bağımlılık iki manifeste de eklenir ve `uv.lock` güncellenir.

### Additional Requirements

- Mimari kararlar AD-1–AD-10 (ARCHITECTURE-SPINE.md): yayın doğrulama kapısı, 5 durumlu yaşam döngüsü, dosya sistemi kaynak doğru + SQLite önbellek, UTF-8, slug güvenliği, lazy bağımlılık sınırı, stdlib ağ katmanı, env öncelikli import-anı yapılandırma, modül yerleşimi, sürüm/manifest senkronu.
- Stack: Python >=3.12, pytest >=9.0, uv; `plugin.yaml` yalnızca `rich>=13.0.0`; `pyproject.toml` ağır bağımlılıkları sadeleştirilmeli (S-005).
- Test/CI: `uv sync --extra dev && uv run pytest`; `.github/workflows/ci.yml` Python 3.12; mevcut durumda test koleksiyonu kırık (S-001).
- Onaylı course correction: `docs/planning/sprint-change-proposal-2026-12-21.md` (Moderate scope; P0 S-001/S-002 öncelikli; S-003–S-008).
- E-001: Memos retry sözleşmesi APPROVED; retry_coverage=1.0, n=7; 4xx ve POST timeout tekrar edilmez.

### PRD Completeness Assessment

PRD tam ve tutarlı; FR-01–FR-23 test edilebilir sonuçlar içeriyor. İki açık nokta: (1) Open Question 2'deki backoff metni ("1s, 2s, 4s") kod/E-001 davranışıyla (3 deneme, 1s/2s bekleme) uyuşmuyor — S-007 kapsamında düzeltilecek; (2) otomatik yayında kalite kapılarının zorunluluğu PRD'de açık bir FR değildi, course correction FR-25 olarak eklendi. Non-functional hedefler PRD'de açıkça listelenmemiş, architecture ve project-context'ten türetildi; bu bir instrumentation/ilerleme izleme boşluğu olarak kaydedilmeli.

## Epic Coverage Validation

### Coverage Matrix

| FR Number | PRD Requirement | Epic Coverage | Status |
| --- | --- | --- | --- |
| FR-01 | Kaynak kataloğunu JSON'dan yükleme | Epic 2 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-02 | Kategori/ülke filtreleri | Epic 2 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-03 | Paralel RSS çekme ve hata toleransı | Epic 2 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-04 | Tekilleştirme ve tazelik filtresi | Epic 2 → Story 2.1 (S-006) | ✓ Covered |
| FR-05 | Tarih/saat normalizasyonu | Epic 2 → Story 2.1 (S-006) | ✓ Covered |
| FR-06 | Story kümeleme ve eşik/fallback | Epic 2 → Story 2.3 (S-005), Epic 3 → Story 3.1 (S-007) | ✓ Covered |
| FR-07 | Çapraz doğrulama ve iddia eşleştirme | Epic 1 (mevcut davranış + Story 1.2 kapı entegrasyonu) | ✓ Covered |
| FR-08 | Doğrulama seviyesi ve yayın eşiği | Epic 1 → Story 1.2 (S-003) | ✓ Covered |
| FR-09 | Konu arama | Epic 2 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-10 | Run oluşturma ve slug koruması | Epic 1 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-11 | Durum makinesi geçişleri | Epic 3 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-12 | SQLite durum önbelleği ve kurtarma | Epic 3 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-13 | Düzeltme ve geri çekme | Epic 3 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-14 | Brief üretimi | Epic 1 → Story 1.2 (S-003), Story 2.2 (S-004) | ✓ Covered |
| FR-15 | Taslak üretimi | Epic 1 (mevcut davranış + regresyon testi), Story 2.2 (S-004) | ✓ Covered |
| FR-16 | Memos yayını | Epic 1 → Story 1.1 (S-002), Story 1.2 (S-003) | ✓ Covered |
| FR-17 | Otomatik yayın | Epic 1 → Story 1.1 (S-002), Story 1.2 (S-003) | ✓ Covered |
| FR-18 | Kademeli slop taraması | Epic 1 → Story 1.2 (S-003) | ✓ Covered |
| FR-19 | Halüsinasyon kontrolü | Epic 1 → Story 1.2 (S-003) | ✓ Covered |
| FR-20 | Rubrik, postmortem ve üslup | Epic 3 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-21 | Hermes kayıt ve araç şemaları | Epic 3 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-22 | Retriever ve bilgi erişimi | Epic 3 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-23 | Sistem araçları ve hook'lar | Epic 3 (mevcut davranış + regresyon testi) | ✓ Covered |
| FR-24 | Memos yayın köprüsü düzeltmesi | Epic 1 → Story 1.1 (S-002) | ✓ Covered |
| FR-25 | Otomatik yayında doğrulama ve kalite kapıları | Epic 1 → Story 1.2 (S-003) | ✓ Covered |
| FR-26 | LLM timeout ve prompt güvenliği | Epic 2 → Story 2.2 (S-004) | ✓ Covered |
| FR-27 | Test ve CI doğrulanabilirliği | Epic 4 → Story 4.1 (S-001), Story 4.2 (S-008) | ✓ Covered |

### Missing Requirements

Kritik veya yüksek öncelikli kapsam dışı FR yok. Not: Mevcut PRD FR'lerinin bir kısmı zaten kodlanmıştır; bunlar için yeni geliştirme story'si yerine Story 4.1 ile onarılacak regresyon test paketi güvence olarak kullanılır. Test paketi şu an kırık olduğundan bu güvence S-001 tamamlanana kadar ölçülemez (instrumentation gap).

### Coverage Statistics

- Total PRD FRs: 23 (+ course correction FR-24–FR-27 = 27)
- FRs covered in epics: 23/23 (27/27 with course correction FRs)
- Coverage percentage: 100%

## UX Alignment Assessment

### UX Document Status

Not Found — `docs/design/ux-designs/` yalnızca `.gitkeep` içeriyor; ürün Hermes ajanı, slash komutları ve CLI yüzeyli (PRD Non-Users: web/mobil arayüz bekleyen ekipler kapsam dışı). UX tasarım sözleşmesi bu ürün için uygulanabilir değil.

### Alignment Issues

Yok — PRD'de web/mobil arayüz veya görsel tasarım gereksinimi yok; mimari de CLI/plugin yüzeyleriyle uyumlu.

### Warnings

UX tasarımı bilinçli olarak atlandı; CLI çıktılarının erişilebilirliği/tutarlılığı ayrı bir UX artefaktı olmadan test edilmiyor. Gelecekte bir TUI/web yüzeyi eklenirse UX sözleşmesi gerekir.

## Epic Quality Review

### Epic Structure Validation

- **Epic 1 (Güvenilir Doğrulanmış Yayın Akışı):** Kullanıcı değeri güçlü (doğrulanmış haberin Memos'a güvenle yayınlanması). Standalone çalışır.
- **Epic 2 (Doğru ve Güvenli Haber Akışı):** Kullanıcı değeri güçlü (doğru/güncel/güvenli haber akışı). Epic 1'e işlevsel bağımlılığı yok.
- **Epic 3 (Güvenilir Run Geçmişi ve Ajan Yüzeyleri):** Kullanıcı/operatör değeri var; mevcut davranışın sözleşme/doküman tutarlılığına odaklı. Standalone çalışır.
- **Epic 4 (Sürdürülebilir Geliştirme ve Metodoloji):** Kısmen teknik milestone karakterli (test/CI + metodoloji kayıtları). Geliştirici/operatör kullanıcı için dolaylı değer üretir; doğrudan ürün kullanıcısına görünür sonuç vermez.

### Story Quality Assessment

- **Story 1.1 (S-002):** Given/When/Then AC'ler test edilebilir; hata senaryosu (token yok, env önceliği) kapsanmış. ✔
- **Story 1.2 (S-003):** Doğrulama kapısı ve Memos hata senaryoları kapsanmış; tek başına tamamlanabilir. ✔
- **Story 2.1 (S-006):** Tarih/saat dilimi ve Türkçe tarih senaryoları net; küçük ve test edilebilir. ✔
- **Story 2.2 (S-004):** Timeout, prompt sabiti ve sanitizasyon AC'leri somut. ✔
- **Story 2.3 (S-005):** Bağımlılık sadeleştirme ve model indirmeden test AC'leri net. ✔
- **Story 3.1 (S-007):** Doküman/sözleşme tutarlılığı AC'leri doğrulanabilir. ✔
- **Story 4.1 (S-001):** Test/CI toparlama AC'leri somut; kök paket import mekanizmasının nasıl düzeltileceği hipotez düzeyinde olduğu belirtilmeli. ◐
- **Story 4.2 (S-008):** Metodoloji kayıtları ve tech-debt defteri AC'leri doğrulanabilir, ancak çoğunlukla yönetişim dokümanı güncellemesi. ◐

### Dependency Analysis

- **Within-epic:** Story 1.1 → Story 1.2 sırası uygun (önce Memos köprüsü, sonra kapılar). Epic 2 story'leri birbirinden bağımsız. Epic 3 tek story. Epic 4 story'leri bağımsız.
- **Cross-epic risk:** Story 1.1 ve 1.2'nin doğrulanması çalışan bir test paketine bağlıdır; test paketi Story 4.1 (S-001) kapsamındadır. Bu, Epic 4'ün Epic 1'den önce yürütülmesi gerektiği anlamına gelir (öncelik sıralaması açıkça belirtilmemiş).
- **Forward dependency:** Story 1.1/1.2, Story 4.1 tamamlanmadan da kodlanabilir ancak testlerle doğrulanamaz; sprint planında S-001'in ilk story olarak alınması zorunludur.

### Best Practices Compliance Checklist

- [x] Epic 1 delivers user value
- [x] Epic 2 delivers user value
- [x] Epic 3 delivers user value
- [~] Epic 4 delivers indirect value (developer/operator; teknik milestone riski)
- [x] Epics can function independently (ürün davranışı açısından)
- [x] Stories appropriately sized
- [~] No forward dependencies (test doğrulaması S-001'e bağlı)
- [x] Database tables created when needed
- [x] Clear acceptance criteria
- [x] Traceability to FRs maintained

### Findings by Severity

#### 🔴 Critical Violations
- Yok.

#### 🟠 Major Issues
- **Epic 4 kısmen teknik milestone:** S-001 test/CI ve S-008 metodoloji kayıtları son kullanıcıya doğrudan değer vermez. Ancak S-001 bu projede P0 doğrulama zeminidir; sprint 1'de öncelikli alınması ve Epic 4 gerekçesinin sprint planında açıkça yazılması önerilir.
- **Öncelik sırası:** S-001 (Epic 4) P0 olsa da Epic 1'den sonra numaralanmıştır. Sprint planında S-001'in ilk story olarak seçilmesi veya Epic 4'ün Epic 1'in önüne alınması önerilir.

#### 🟡 Minor Concerns
- Story 2.3 (S-005) bağımlılık sadeleştirmesinin doğrulanması test paketinin çalışmasına bağlıdır.
- Story 4.2 (S-008) kapsamı ndaki `Reviewed-By` alanı bu çalıştırmada doldurulamaz; QR sonrası kapatılmalıdır.

### Quality Recommendation
Epic/story yapısı geliştirilebilir kalitededir; sprint 1 kesiminde S-001 (test/CI) + S-002 (Memos köprüsü) + S-003 (yayın kapıları) önceliklendirilmeli, Epic 4 gerekçesi sprint planında belgelenmelidir.

## Summary and Recommendations

### Overall Readiness Status

**READY (koşullu)** — Planlama artefaktları (PRD, ARCHITECTURE-SPINE, onaylı course correction, epics.md) tam ve FR-01–FR-27 %100 kapsanmıştır. Uygulama Sprint 1'in S-001 (test/CI) story'siyle başlamalıdır; test paketi bu story tamamlanana kadar doğrulama güvencesi vermez.

### Critical Issues Requiring Immediate Action

1. **Test/CI hattı kırık (S-001):** 110 testin tamamı koleksiyon/setup hatası veriyor; CI aynı nedenle kırmızı. Sprint 1'in ilk story'si bu olmadan S-002/S-003/S-004 değişiklikleri güvenilir doğrulanamaz.
2. **Memos yayın köprüsü kırık (S-002):** `WriterMixin.post_to_memos` var olmayan `create_memo` sembolünü çağırıyor; otomatik yayın her haberi `failed` sayıyor.
3. **Yayın kapıları ve durum tutarlılığı (S-003):** `auto_publish` doğrulama eşiğini ve slop/halüsinasyon kapılarını atlıyor; `published` durumu Memos yanıtından önce yazılıyor.

### Recommended Next Steps

1. **Sprint 1 kapsamı:** S-001 (test/CI) → S-002 (Memos köprüsü) → S-003 (yayın kapıları); S-004 (LLM timeout/prompt güvenliği) yedek sırada. Sprint-planning bu sırayı SP kaydında açıkça yazmalıdır.
2. **S-001 öncesi:** Pytest toparlama için kök `__init__.py` + `tests/__init__.py` etkileşimi uygulamada doğrulanmalı; `test_turkish.py` koleksiyondan çıkarılmalı; Python 3.12 pinlenmeli.
3. **Davranışsal story'ler:** S-003 ve S-004 için uygulama öncesi E veya STRUCT/Test kanıt sözleşmesi netleştirilmeli; S-002 gibi hata düzeltmeleri `Test:` referanslarıyla desteklenmeli.
4. **Kayıt hijyeni:** `docs/development/tech-debt.md` şablon yer tutucularından arındırılmalı (S-008); `project-context.md` bayat test/CI ifadeleri güncellenmeli.
5. **Epic 4 gerekçesi:** Sürdürülebilir Geliştirme ve Metodoloji epic'inin operatör/geliştirici değeriyle sprint planında indirgenmesi; S-001'in P0 olarak ilk sıraya alınması.

### External Dependency Readiness

`find-external-contexts.py` sorgusu eşleşen kayıtlı harici bağlam bulamadı (`results: []`). Bağımlılık tablosundaki kanıtlar proje dokümanlarından (PRD, ARCHITECTURE-SPINE, E-001, `.env.example`, `plugin.yaml`, `pyproject.toml`) alınmıştır. Hermes Agent Plugin API v3.1.0 ve Memos REST API v1 için canlı entegrasyon doğrulaması yoktur; Memos retry sözleşmesi E-001 ile APPROVED'dır. Canlı Hermes/Memos doğrulaması S-001 sonrası duman testi olarak planlanmalıdır.

### Final Note

Bu değerlendirme 4 kategoride toplam 8 bulgu tanımladı (3 kritik/öncelikli, 2 önemli kalite bulgusu, 3 küçük not). Planlama açısından READY; uygulama açısından ilk iş S-001 test/CI toparlamadır.

**Methodology record:** docs/development/IR-001.md
