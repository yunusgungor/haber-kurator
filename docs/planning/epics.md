---
stepsCompleted: ["step-01", "step-02", "step-03", "step-04"]
inputDocuments:
  - docs/design/prds/prd-haber-kurator-2026-12-21/prd.md
  - docs/design/architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md
  - docs/planning/sprint-change-proposal-2026-12-21.md
---

# haber-kurator - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for haber-kurator, decomposing the requirements from the PRD, UX Design if it exists, and Architecture requirements into implementable stories. Onaylı course correction (Moderate) kapsamındaki eksikler (FR-24–FR-27) bu kırılıma girdi olarak alınmıştır; mevcut PRD gereksinimleri ilgili epic'lere kapsama haritasıyla bağlanmıştır.

## Requirements Inventory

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

FR-24 (onaylı course correction): `WriterMixin.post_to_memos` gerçek `memos_cli.post_memo` API'sini kullanır ve başarılı yayında memo kimliği döndürür; `.env` yükleyicileri mevcut ortam değişkenlerini ezmez ve tek yerde toplanır.

FR-25 (onaylı course correction): `auto_publish` yalnızca `auto_publish_min_level` ve üstü doğrulamalı kümeleri yayınlar; slop REJECT ve halüsinasyon FAIL yayını engeller; `published` durumu ancak Memos POST başarılıysa yazılır; düşük doğrulamalı küme Memos'a gönderilmez.

FR-26 (onaylı course correction): LLM çağrıları timeout ile sınırlanır; haber üretim prompt'unda dış tarih/siyasi iddia sabiti bulunmaz; RSS başlık ve Atom özetleri sanitize ve sınırlandırılarak prompt'a girer.

FR-27 (onaylı course correction): Test paketi `uv sync --extra dev && uv run pytest` ile kök dizinden temiz çalışır; CI aynı komutla Python 3.12'de yeşildir; pytest koleksiyonuna girdi dosyası veya sabit ortam yolu içeren script girmez.

### NonFunctional Requirements

NFR-01 (Güvenlik): `MEMOS_TOKEN` yalnızca ortamdan okunur, log/çıktıya yazılmaz ve yalnızca `MEMOS_API_URL` hedefine gider; tüm dış HTTP çağrıları timeout'ludur.

NFR-02 (Güvenlik — güvenilmeyen içerik): RSS/HTML içeriği güvenilmeyen veri olarak işlenir; ham şüpheli HTML veya prompt'a enjekte edilebilecek etiketler LLM'e aktarılmaz.

NFR-03 (Güvenilirlik): Durum için dosya sistemi kaynak doğru, SQLite türetilmiş önbellektir; önbellek kaybında `sync_state(force=True)` kurtarır; bozuk/izin kilitli/0 bayt veri çökme yerine güvenli varsayılana düşer.

NFR-04 (Kodlama/UTF-8): Tüm dosya okuma/yazmada `encoding="utf-8"`, JSON çıktılarında `ensure_ascii=False`; Türkçe karakterler literal yazılır.

NFR-05 (Bağımlılık sınırı): Ağır ve opsiyonel bağımlılıklar (`torch`, `sentence-transformers`, `dotenv`) top-level zorunlu import edilmez; minimum kurulumda ürün fallback ile çalışır; CI testleri model indirmeden geçer.

NFR-06 (Test/CI): Birim testleri ağ çağrısı ve gerçek `time.sleep` beklemesi yapmaz; CI her push/PR'da `uv run pytest` çalıştırır ve yeşil olmadan merge yapılmaz.

NFR-07 (Performans): RSS çekimi `ThreadPoolExecutor` ile paraleldir; SQLite durum önbelleği dosya taramasına tercih edilir; yeni ağ/LLM döngüleri seri ve retry'siz yazılmaz.

NFR-08 (Bakım/Tutarlılık): Sürüm `pyproject.toml`, `plugin.yaml` ve `models.VERSION` arasında senkron tutulur; yeni zorunlu bağımlılık iki manifeste de eklenir ve `uv.lock` güncellenir.

### Additional Requirements

- Architecture paradigm: katmanlı Hermes plugin + mixin kompozisyonu (`HaberKuratorCore`; `FetcherMixin`, `ScannerMixin`, `WriterMixin`, `StateMachineMixin`); `plugin_registry.py`, `cli.py`, `writer_agent.py` yalnızca core cephesini çağırır (AD-9).
- AD-1: Yayın doğrulama kapısı — doğrulama eşiği altındaki veya tek kaynaklı küme otomatik yayınlanmaz; `auto_publish` dahil tüm yayın yolları bu kurala uyar.
- AD-2: Beş durumlu yaşam döngüsü — durum değişiklikleri yalnızca `update_state` üzerinden; `published` ancak Memos başarısından sonra yazılır.
- AD-3: Dosya sistemi kaynak doğru, SQLite türetilmiş önbellek.
- AD-4: UTF-8 ve Türkçe karakter zorunluluğu.
- AD-5: Slug dosya sistemi güvenliği — mevcut run ezilmez, `status: "exists"` döner.
- AD-6: Opsiyonel ve lazy dış bağımlılık sınırı — model yoksa anahtar-kelime, LLM yoksa şablon fallback.
- AD-7: Dış ağ katmanı stdlib `urllib.request` + `ThreadPoolExecutor`; timeout ve hata yakalama zorunlu.
- AD-8: Yapılandırma import anında okunur, env önceliklidir; `load_dotenv()` ve özel `.env` yükleyicileri mevcut ortamı ezmez.
- AD-9: Modül yerleşimi ve import yönü — yeni yetenek `haber_kurator/modules/` altında; veri modelleri `models.py`'de.
- AD-10: Sürüm ve manifest senkronu — `pyproject.toml`, `plugin.yaml`, `models.VERSION`; iki manifest bağımlılık kuralı.
- Stack: Python `>=3.12`, pytest `>=9.0`, `uv` paket yöneticisi; `pyproject.toml` opsiyonel `embeddings` extra'sı önerilir; `plugin.yaml` zorunlu bağımlılık listesi `rich>=13.0.0`.
- Arayüz yüzeyleri: Hermes `ctx.register_tool` (manager/retriever/memos_publisher), `ctx.register_command` (`/haber`), `ctx.register_cli_command` (`hermes haber`), `ctx.register_hook` (`on_session_start`, `post_tool_call`), `ctx.register_skill` (`SKILL.md`).
- Test komutu: `uv sync --extra dev && uv run pytest`; CI `.github/workflows/ci.yml` Python 3.12.
- Onaylı course correction P0 sırası: S-001 test/CI toparlama → S-002 Memos yayın köprüsü; ardından P1 yayın kapıları (S-003) ve timeout/prompt güvenliği (S-004); P2/P3 bağımlılık (S-005), tarih (S-006), temizlik (S-007), metodoloji kayıtları (S-008).
- Bilinen eksikler (course correction bulguları): `tests/` koleksiyonu kırık; `create_memo` çağrısı; yayın kapısı atlama; LLM timeout kullanılmıyor; prompt'ta sabit siyasi iddia ve sanitize edilmeyen başlıklar; kullanılmayan ağır bağımlılıklar; tarih/saat dilimi hataları; `tech-debt.md` şablon; `project-context.md` bayat.

### UX Design Requirements

Uygulanabilir değil — ürün CLI/plugin yüzeylidir; `docs/design/ux-designs/` altında UX tasarım sözleşmesi yoktur (planlama zincirinde atlandı).

### FR Coverage Map

FR-01: Epic 2 - Kaynak kataloğunu JSON'dan yükleme (mevcut davranış + test güvencesi)
FR-02: Epic 2 - Kategori/ülke filtreleri
FR-03: Epic 2 - Paralel RSS çekme ve hata toleransı
FR-04: Epic 2 - Tekilleştirme ve tazelik filtresi (S-006 ile düzeltme)
FR-05: Epic 2 - Tarih/saat normalizasyonu (S-006 ile düzeltme)
FR-06: Epic 2 - Story kümeleme ve eşik/fallback davranışı (S-005/S-007 ile sadeleştirme)
FR-07: Epic 1 - Çapraz doğrulama ve iddia eşleştirme
FR-08: Epic 1 - Doğrulama seviyesi ve yayın eşiği
FR-09: Epic 2 - Konu arama
FR-10: Epic 1 - Run oluşturma ve mevcut slug koruması
FR-11: Epic 3 - Durum makinesi geçişleri
FR-12: Epic 3 - SQLite durum önbelleği ve kurtarma
FR-13: Epic 3 - Düzeltme ve geri çekme
FR-14: Epic 1 - Brief üretimi
FR-15: Epic 1 - Taslak üretimi
FR-16: Epic 1 - Memos yayını (S-002 ile düzeltme)
FR-17: Epic 1 - Otomatik yayın (S-002/S-003 ile düzeltme)
FR-18: Epic 1 - Kademeli slop taraması (S-003 kapı entegrasyonu)
FR-19: Epic 1 - Halüsinasyon kontrolü (S-003 kapı entegrasyonu)
FR-20: Epic 3 - Rubrik, postmortem ve üslup
FR-21: Epic 3 - Hermes kayıt ve araç şemaları
FR-22: Epic 3 - Retriever ve bilgi erişimi
FR-23: Epic 3 - Sistem araçları ve hook'lar
FR-24: Epic 1 - Memos yayın köprüsü düzeltmesi (S-002)
FR-25: Epic 1 - Otomatik yayında doğrulama ve kalite kapıları (S-003)
FR-26: Epic 2 - LLM timeout ve prompt güvenliği (S-004)
FR-27: Epic 4 - Test ve CI doğrulanabilirliği (S-001)

## Epic List

### Epic 1: Güvenilir Doğrulanmış Yayın Akışı
Kullanıcılar yalnızca doğrulama ve kalite kapılarından geçen haberlerin güvenli biçimde üretilip Memos'a yayınlandığından emin olabilir.
**FRs covered:** FR-07, FR-08, FR-10, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-24, FR-25

### Epic 2: Doğru ve Güvenli Haber Akışı
Kullanıcı doğru, güncel ve güvenli biçimde işlenmiş haber akışından kümeleme ve arama sonuçları alabilir.
**FRs covered:** FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-09, FR-26

### Epic 3: Güvenilir Run Geçmişi ve Ajan Yüzeyleri
Kullanıcı ve operatör run durumlarını, düzeltmeleri, arşivi ve ajan/CLI yüzeylerini tutarlı biçimde kullanabilir.
**FRs covered:** FR-11, FR-12, FR-13, FR-20, FR-21, FR-22, FR-23

### Epic 4: Sürdürülebilir Geliştirme ve Metodoloji
Geliştirici her değişikliği güvenilir test/CI ve izlenebilir metodoloji kayıtlarıyla doğrulayabilir; proje borcu görünür kalır.
**FRs covered:** FR-27

---

## Epic 1: Güvenilir Doğrulanmış Yayın Akışı

Kullanıcılar yalnızca doğrulama ve kalite kapılarından geçen haberlerin güvenli biçimde üretilip Memos'a yayınlandığından emin olabilir.

### Story 1.1: Memos yayın köprüsünü onar (S-002)

**FRs:** FR-16, FR-17, FR-24

As a bot operatörü,
I want Writer ve otomatik yayın akışının Memos'un gerçek `post_memo` API'sini kullanmasını ve yapılandırmayı tek yerden tutarlı okumasını,
So that doğrulanmış haberlerin Memos'a gerçekten ulaşması ve yayın başarısının doğru raporlanması.

**Acceptance Criteria:**

**Given** `memos_cli.py` içinde `post_memo` tanımlı ve ortamda geçerli `MEMOS_TOKEN`/`MEMOS_API_URL` var,
**When** `WriterMixin.post_to_memos(article)` çağrılır,
**Then** `memos_cli.post_memo` kullanılır ve memo kimliği döndürülür; var olmayan `create_memo` importu bulunmaz.

**Given** `MEMOS_TOKEN` ortam değişkeni tanımlı değil,
**When** yayın denenir,
**Then** açık bir hata/log üretilir ve sessiz başarı dönülmez.

**Given** ortamda `MEMOS_TOKEN` ve `.env` içinde farklı bir değer var,
**When** yapılandırma yüklenir,
**Then** mevcut ortam değişkeni korunur (AD-8) ve `.env` yükleme tek yerde toplanmıştır.

**Given** `urlopen` mock'lu bir başarılı POST yanıtı döndürüyor,
**When** `test_post_to_memos_success_path` çalışır,
**Then** test gerçek `post_to_memos` yolunu kullanarak memo kimliğini doğrular.

### Story 1.2: Otomatik yayında doğrulama ve kalite kapılarını zorunlu kıl (S-003)

**FRs:** FR-08, FR-17, FR-18, FR-19, FR-25

As a haber editörü,
I want `auto_publish`'in doğrulama eşiği altındaki veya kalite kapılarından geçmeyen taslakları Memos'a göndermemesini ve durumu yalnızca başarılı yayından sonra `published` yapmasını,
So that tek kaynaklı veya düşük kaliteli haberin yanlışlıkla yayınlanmasını önlemek.

**Acceptance Criteria:**

**Given** bir kümenin `verification_level` değeri `CONFIG["auto_publish_min_level"]` altında,
**When** `auto_publish` çalışır,
**Then** küme taslak/yayın aşamasına alınmaz, `blocked`/`skipped` sayılır ve Memos'a POST yapılmaz.

**Given** doğrulamalı kümenin taslağı `scan_slop` REJECT veya `hallucination_check` FAIL döndürüyor,
**When** `auto_publish` çalışır,
**Then** yayın engellenir, bulgular run klasörüne yazılır ve Memos çağrılmaz.

**Given** Memos POST başarısız oluyor,
**When** `auto_publish` tamamlanır,
**Then** run `published` durumuna geçmez, `failed` sayacı artar ve Memos çağrısı tek kez denenir.

**Given** Memos POST başarılı ve bir memo kimliği dönüyor,
**When** `auto_publish` tamamlanır,
**Then** run durumu `published` olur ve `articles` listesine memo kimliğiyle kaydedilir.

---

## Epic 2: Doğru ve Güvenli Haber Akışı

Kullanıcı doğru, güncel ve güvenli biçimde işlenmiş haber akışından kümeleme ve arama sonuçları alabilir.

### Story 2.1: Tarih ve tazelik filtrelerini düzelt (S-006)

**FRs:** FR-04, FR-05

As a haber kullanıcısı,
I want RSS tarih dizgilerinin saat dilimini koruyarak ayrıştırılmasını ve "bugün" filtresinin doğru takvim gününü kullanmasını,
So that yanlış gün/saat sınırında haberler dışarıda kalmaz veya eski haberler içeride kalmaz.

**Acceptance Criteria:**

**Given** `published` RFC 2822 biçiminde `+0300` saat dilimi içeriyor,
**When** `_is_fresh` çağrılır,
**Then** saat dilimi korunur ve UTC karşılaştırması doğru yapılır.

**Given** `_is_today` çağrılıyor,
**When** gün sınırı UTC takvim gününe göre değerlendirilir,
**Then** fonksiyonun dokümantasyonu ile kod aynı UTC kuralını uygular; aware saat dilimleri UTC'ye çevrilir ve sınır senaryosu test edilir.

**Given** `published` Türkçe bir tarih metni (örn. "25 Eylül 2026") içeriyor,
**When** tazelik kontrolü yapılır,
**Then** Türkçe ay adı ayrıştırılır; eski Türkçe tarih stale, son 48 saat içindeki Türkçe tarih fresh döner; ayrıştırılamayan biçimler belgelenmiş "unparseable → keep" kuralıyla korunur.

### Story 2.2: LLM timeout ve prompt güvenliğini uygula (S-004)

**FRs:** FR-14, FR-15, FR-26

As a güvenlik ve kalite sorumlusu,
I want LLM çağrılarının zaman aşımına uğramasını ve haber prompt'larına yalnızca sanitize edilmiş kaynak verisinin girmesini,
So that pipeline'ın kilitlenmesini, sabit siyasi iddiaları ve prompt enjeksiyonu riskini önlemek.

**Acceptance Criteria:**

**Given** LLM çağrısı `timeout` süresini aşıyor,
**When** `call_llm_sync` veya async yol çalıştırılır,
**Then** çağrı kesilir, `None`/güvenli hata dönülür ve pipeline devam eder.

**Given** `_generate_turkish_summary` prompt'u oluşturulur,
**When** prompt incelenir,
**Then** sabit "As of May 2026, Donald Trump..." benzeri siyasi/tarihsel iddia bulunmaz ve tarih Türkçe/yerel biçimde verilir.

**Given** RSS başlığı veya Atom özeti `<script>`/HTML etiketi içeriyor,
**When** haber nesnesi oluşturulur veya prompt'a eklenir,
**Then** `_clean_html` ve uzunluk sınırıyla temizlenmiş metin kullanılır; ham HTML prompt'a girmez.

### Story 2.3: Bağımlılık sınırını sadeleştir (S-005)

**FRs:** FR-06

As a geliştirici,
I want ağır embedding bağımlılıklarının opsiyonel extra'ya taşınmasını ve kullanılmayan bağımlılıkların kaldırılmasını,
So that minimum kurulumun hızlı, hafif ve ağdan bağımsız test edilebilir olması.

**Acceptance Criteria:**

**Given** `pyproject.toml` bağımlılıkları incelenir,
**When** kod tabanında doğrudan kullanılmayan `requests`, `requests-oauthlib`, `scikit-learn`, `scipy`, `numpy` aranır,
**Then** kullanılmayanlar bağımlılık listesinden çıkarılır; `sentence-transformers` ve `torch` `[project.optional-dependencies] embeddings` altına taşınır.

**Given** minimum kurulum yapılmış (`uv sync --extra dev`),
**When** testler çalışır,
**Then** embedding modeli indirilmeden anahtar-kelime fallback'i ile testler geçer.

**Given** `embeddings` extra'sı kurulmuş,
**When** `cluster_stories` çalışır,
**Then** embedding yolu çalışır ve eşik adlı sabitten okunur; `_ensure_embedding_model` başarısızlıkta `None` döner.

---

## Epic 3: Güvenilir Run Geçmişi ve Ajan Yüzeyleri

Kullanıcı ve operatör run durumlarını, düzeltmeleri, arşivi ve ajan/CLI yüzeylerini tutarlı biçimde kullanabilir.

### Story 3.1: Sözleşme ve doküman tutarlılığını sağla (S-007)

**FRs:** FR-06, FR-16, FR-21

As a operatör,
I want Memos retry metni, kümeleme sabitleri, kırık export scripti ve kullanıcı/ajan dokümanlarının gerçek davranışla aynı olmasını,
So that dokümana güvenerek yapılan işlemlerin yanlış sonuç üretmemesi.

**Acceptance Criteria:**

**Given** PRD Open Question 2 ve `memos_cli.RETRY_DELAYS`/`MAX_ATTEMPTS` karşılaştırılır,
**When** doküman güncellenir,
**Then** 3 deneme ve 1s/2s bekleme davranışı tek metinde tutarlı anlatılır.

**Given** `scripts/export_sources_to_json.py` incelenir,
**When** script'in sabit `/root/PROJECTS/...` yolları ve boş `NEWS_SOURCES` kullanımı doğrulanır,
**Then** script kaldırılır veya repo-göreli, gerçek JSON girdisiyle çalışacak şekilde düzeltilir.

**Given** `README.md`, `SKILL.md`, `AGENTS.md`, `docs/project-context.md` taranır,
**When** güncel test komutu, CI durumu ve kaldırılmış stress scripti referansları kontrol edilir,
**Then** bayat iddialar güncel gerçekle değiştirilir.

---

## Epic 4: Sürdürülebilir Geliştirme ve Metodoloji

Geliştirici her değişikliği güvenilir test/CI ve izlenebilir metodoloji kayıtlarıyla doğrulayabilir; proje borcu görünür kalır.

### Story 4.1: Test ve CI hattını çalışır hale getir (S-001)

**FRs:** FR-27

As a geliştirici,
I want `uv sync --extra dev && uv run pytest` komutunun temiz checkout'ta tüm testleri toplayıp çalıştırmasını ve CI'nın aynı komutla yeşil olmasını,
So that her değişikliğin doğrulanabilir bir zemine dayanması.

**Acceptance Criteria:**

**Given** temiz bir checkout ve Python 3.12 ortamı,
**When** `uv sync --extra dev && uv run pytest -q` çalıştırılır,
**Then** kök `test_turkish.py` veya kök paket yapısı nedeniyle koleksiyon hatası oluşmaz ve tüm testler toplanır/geçer.

**Given** `pyproject.toml` pytest yapılandırması incelenir,
**When** `testpaths` ve import modu ayarları kontrol edilir,
**Then** `tests/` dışındaki dosyalar koleksiyona girmez ve `tests/__init__.py`/kök paket import etkileşimi giderilmiş olur.

**Given** `.github/workflows/ci.yml` çalışır,
**When** Python 3.12 matrisi ile CI koşar,
**Then** aynı test komutu yeşil tamamlanır; `.python-version` 3.12 olarak sabitlenmiştir.

### Story 4.2: Metodoloji kayıtlarını ve borç defterini tamamla (S-008)

**FRs:** FR-27

As a proje sahibi,
I want tech-debt defterinin, IR/SP/story kayıtlarının ve `project-context.md` senkronunun gerçek durumu yansıtmasını,
So that yapılan işin ve kalan borcun izlenebilir olması.

**Acceptance Criteria:**

**Given** `docs/development/tech-debt.md` açılır,
**When** dosya taranır,
**Then** `[YYYY-MM-DD]`, `[X items]`, `TD-XXX` gibi şablon yer tutucuları kalmamıştır ve course correction bulguları uygun P seviyeleriyle kayıtlıdır.

**Given** `docs/project-context.md` incelenir,
**When** kaldırılmış `scripts/stress_test.sh` ve "CI yok" ifadeleri aranır,
**Then** güncel CI/test komutuyla değiştirilmiştir ve test sayısı günceldir.

**Given** metodoloji kayıt zinciri kontrol edilir,
**When** `docs/development/IR-001.md` ve `docs/development/SP-001.md` incelenir,
**Then** SP kaydı IR kaydına atıf yapar, story'lerin `Sprint: SP-001` eşleşmesi ve `Reviewed-By` kapanışları tutarlıdır.
