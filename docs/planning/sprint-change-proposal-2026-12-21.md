# Sprint Change Proposal — Haber Kuratör

- **Date:** 2026-12-21
- **Author:** Developer (correct-course)
- **Status:** approved (2026-12-21)
- **Change Trigger:** Kullanıcı talebi — "projeyi iyileştirmek için eksik ve geliştirilmesi gereken yönleri analiz et"
- **Scope Classification:** Moderate (backlog henüz oluşturulmamış; önce epic/story kesimi ve sprint-planning gerekiyor)
- **Uncertainty:** Canlı Hermes/Memos ortamı ve gerçek RSS/ağ erişimi test edilmedi. Test toparlama çözümü (kök `__init__.py` + `tests/__init__.py` paket etkilesimi) hipotez düzeyindedir; uygulamada doğrulanmalıdır. Depoda epic/SP/IR kaydı olmadığı için aşağıdaki S-id'ler öneri niteliğindedir. E-001 kapsamı ve son commit'lerin kayıt eşleşmesi tam denetlenmedi.
- **Approval & Handoff:** Kullanıcı onayı alındı (2026-12-21). Kapsam Moderate; epic/story/IR/SP kayıtlarının kesimi ve backlog oluşturma `sprint-planning`e devredildi (blackboard mirror: `change.2026-12-21`). Bu onay kod yazma izni değildir; uygulama story zinciri (E → IR → SP → S → QR) üzerinden ilerler.

---

## 1. Issue Summary

Proje v3.1.0 kodu, PRD (FR-01–FR-23) ve mimari omurga (AD-1–AD-10) mevcut olmasına rağmen **çalışma hattı doğrulanabilir durumda değil** ve **yayın zincirinde kritik kopukluklar** var. Analiz sırasında doğrulanan tetikleyiciler:

1. **Test paketi çalışmıyor:** `uv run pytest -q` koleksiyonda `test_turkish.py` nedeniyle (`os.chdir('/usr/local/lib/hermes-agent/plugins/haber-kurator')` sabit yolu yok) hata veriyor; `tests/` altında `--import-mode=importlib` ile bile 110 testin tamamı setup aşamasında kırılıyor (`__init__.py:20: ImportError: attempted relative import with no known parent package`). CI (`.github/workflows/ci.yml`) aynı komutu kullandığı için her push'ta kırmızıdır ve SM-2 ("uv run pytest testlerinin tamamı geçer") karşılanmıyor.
2. **Otomatik yayın Memos'a hiçbir zaman ulaşamıyor:** `haber_kurator/modules/writer.py:248-249` `from memos_cli import create_memo` çağırıyor; `memos_cli.py` içinde `create_memo` yok (`post_memo` var). Geniş `except Exception` bunu yutuyor, `post_to_memos` her seferinde `None` dönüyor, `auto_publish` her haberi `failed` sayıyor. Mevcut testler `post_to_memos`'u mock'ladığı ya da eksik token senaryosunda `None` beklediği için hatayı yakalamıyor.
3. **Doğrulama/ kalite kapıları otomatik yayında atlanıyor:** `WriterMixin.auto_publish` doğrulama seviyesinden bağımsız tüm kümeleri işliyor; düşük seviyeli küme `publish_verified_news(human_review=False)` içinde `captured` durumunda kalsa bile akış devam edip `update_state(slug, "published")` çağrılıyor (geçersiz geçiş) ve ardından Memos'a gönderim deneniyor. Ayrıca durum, Memos yanıtından **önce** `published` yapılıyor; Memos başarısız olsa bile run `published` kalıyor. Slop taraması hesaplanıyor ama yayını durdurmuyor; `hallucination_check` otomatik akışta hiç çağrılmıyor (PRD §4.4 ve project-context "kapılar atlanmaz" kuralıyla çelişki, AD-1 ihlali).
4. **Metodoloji zinciri ve kayıtlar yarım:** PRD ve mimari omurga var; ancak epic, story, IR, SP, QR kaydı yok. `docs/development/tech-debt.md` hâlâ `[YYYY-MM-DD]`, `[X items]`, `TD-XXX` gibi şablon yer tutucularıyla dolu; `deferred-work.md` boş. Pending handoff'lar (check-implementation-readiness ← E-001, spec ← architecture) bekliyor. `STRUCT-001`/`STRUCT-002` `declared` durumunda, `Reviewed-By` boş. `docs/project-context.md` bayat: kaldırılmış `scripts/stress_test.sh`'e atıf, "CI yok" ifadesi (oysa `.github/workflows/ci.yml` var), 103 test sayısı (güncel 110), yeni davranış kuralları eksik.

Ek orta/düşük öncelikli bulgular Bölüm 4'te.

---

## 2. Impact Analysis

### 2.1 Epic Impact

- **Mevcut epic:** Yok — sprint-planning hiç çalıştırılmamış. PRD §4 özellikleri (FR-01–FR-23) backlog'un tek kaynağı olarak kullanıldı.
- **Gerekli değişiklik:** PRD'den Epic 1–4 (aşağıda) kesilmeli; Test/CI toparlama, Yayın zinciri güvenliği, Veri/prompt güvenliği ve Metodoloji hijyeni story'leri backlog'a alınmalı. Mevcut PRD hedefleri geçerli, yeni ürün kapsamı önerilmiyor.

### 2.2 Story Impact

Önerilen backlog (öncelik sırasıyla):

| Öneri ID | Öncelik | Başlık | İlgili FR/AD | Tahmin |
|---|---|---|---|---|
| S-001 | P0 | Test ve CI toparlama (pytest yapılandırması, kök test script'i, Python sürüm pin'i) | SM-2, AD-10 | 3 pt |
| S-002 | P0 | Memos yayın köprüsü: `post_memo` entegrasyonu, tek `.env` yükleyici, gerçek başarı yolu testi | FR-16, FR-17, AD-7, AD-8 | 3 pt |
| S-003 | P1 | `auto_publish` doğrulama + slop/halüsinasyon kapısı; durum geçişini Memos başarısından sonra yapma | FR-08, FR-17, FR-18, FR-19, AD-1, AD-2 | 5 pt |
| S-004 | P1 | LLM timeout'u ve prompt güvenliği: zaman aşımı, sabit siyasi iddianın kaldırılması, başlık/Atom sanitizasyonu | FR-14, FR-15, FR-19, AD-6, AD-7 | 3 pt |
| S-005 | P2 | Bağımlılık sınırı: ağır embedding paketlerini opsiyonel extra'ya taşıma, kullanılmayan bağımlılıkları kaldırma, testlerde model indirmeyi engelleme | AD-6, AD-10 | 3 pt |
| S-006 | P2 | Tarih/tazelik normalizasyonu: RFC 2822 saat dilimi, yerel takvim günü, Türkçe tarih ayrıştırma | FR-04, FR-05 | 3 pt |
| S-007 | P3 | Kümeleme sabitleri/sentinel tutarlılığı, Memos retry metni ile PRD uyumu, kırık `export_sources_to_json.py` ve doküman senkronu | FR-06, FR-16, AD-8 | 2 pt |
| S-008 | P1 | Metodoloji kayıtları: Epic'ler, IR, SP, story kayıtları, tech-debt doldurma, STRUCT kapanışı, bekleyen handoff'ların tüketilmesi | Tümü | 3 pt |

### 2.3 Artifact Conflicts

- **PRD:** Open Question 2'de "en fazla 3 deneme, üstel backoff (1s, 2s, 4s)" yazıyor; kod `RETRY_DELAYS = (1.0, 2.0)` ve 3 deneme (2 bekleme) uyguluyor. Ayrıca otomatik yayında kalite kapılarının zorunluluğu test edilebilir FR olarak açık değil. PRD güncellenmeli.
- **Architecture Spine:** AD-1 yalnızca `publish_verified_news` kapısını tarif ediyor; otomatik yayın yolunu da kapsayacak şekilde netleştirilmeli. AD-6/Stack, `torch`/`sentence-transformers`'ı zorunlu bağımlılık gibi listeliyor (pyproject de öyle); opsiyonel sınıra çekilmeli. AD-8'deki "env öncelikli" kural `memos_cli.load_env()` ve `writer._load_env()` tarafından ihlal ediliyor. AD-9 import yönü notu `memos_cli` için tutarsız (göreli/absolute karışık).
- **UI/UX:** Uygulanabilir değil (CLI/plugin; `docs/design/ux-designs` boş).
- **Test/CI/Docs:** CI komutu düzeltilmeli; `docs/project-context.md`, `AGENTS.md`, `SKILL.md` test çalıştırma ve depo durumu açısından güncellenmeli; `tech-debt.md` canlı deftere dönüştürülmeli.

### 2.4 Technical Impact

- Kod: `writer.py`, `fetcher.py`, `llm.py`, `memos_cli.py`, `plugin_registry.py`, `scripts/export_sources_to_json.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tests/`.
- Yapılandırma: `[tool.pytest.ini_options]`, `.python-version` (3.12), `pyproject.toml` opsiyonel `embeddings` extra'sı, `uv.lock` yenileme.
- Operasyon: Yayın akışı davranışı değişiyor (S-002, S-003, S-004) — ilgili E/STRUCT kayıtları ve QR kapıları gerekir; canlı Memos yoklaması test ortamında mock'lanarak doğrulanmalı.

---

## 3. Recommended Approach

**Seçilen yol: Hibrit — Option 1 (Direct Adjustment) ağırlıklı, Option 3 (MVP Review) ölçüsünde küçük kapsam netleştirmesi.** Rollback (Option 2) önerilmez: son commit'lerdeki CI/Memos retry ve metodoloji iskeleti değerli; kırık olanlar geri alınarak değil düzeltilerek ilerlenir.

**Gerekçe:**
- P0 iki hata (test/CI, Memos köprüsü) değer teslimini ve doğrulanabilirliği doğrudan blokluyor; hemen alınmalı.
- P1 kapı/tutarlılık ve prompt/timeout düzeltmeleri AD-1 ve ürünün temel vaadiyle (tek kaynaklı/doğrulanmamış haber yayınlamama) doğrudan ilgili; MVP kapsamı içinde kalmalı.
- P2 bağımlılık/tarih düzeltmeleri kullanıcı değerini bozmadan maliyeti düşürür; mevcut sprint sonrasına bırakılabilir.
- Ürün hedefleri ve MVP sınırı değişmiyor; yeni epic/story kesimiyle sprint-planning'e devredilmesi yeterli (Moderate scope).

**Tahmin:** Toplam ≈ 25 puan (P0+P1 ≈ 19, P2/P3 ≈ 8; S-008 metodoloji işi ile ~27). Önerilen sıra: S-001 → S-002 → S-008 (kayıtların açılması) → S-003 → S-004 → P2/P3. Risk: **Orta** — test altyapısı şu an kırmızı olduğu için düzeltmelerin doğrulanması önce S-001'e bağlı; S-003 davranışsal değişiklik olduğundan E kaydı/ölçüm gerektirir.

---

## 4. Detailed Change Proposals

### 4.1 Stories (backlog'a önerilen kayıtlar)

**S-001 — Test ve CI toparlama**
- OLD: `uv run pytest` 110/110 koleksiyon/setup hatası; CI aynı komutla kırmızı; dokümanlarda `uv run pytest` geçiyor.
- NEW:
  - `pyproject.toml`: `[tool.pytest.ini_options]` ile `testpaths = ["tests"]`, `addopts = "--import-mode=importlib"`; kök `test_turkish.py` silinir veya `scripts/` altına taşınır (pytest koleksiyonundan çıkar); `tests/__init__.py` kaldırılır veya kök paket importu güvenli hale getirilir (uygulamada doğrulanır).
  - `.python-version` = `3.12` eklenir; README/AGENTS/project-context `uv sync --extra dev && uv run pytest` olarak güncellenir.
  - CI aynı komutu çalıştırır; tüm testler yeşil.
- Gerekçe: SM-2 doğrulama yolu şu an çalışmıyor; sonraki tüm story'lerin doğrulama zemini.
- AC: Temiz clone'da `uv sync --extra dev && uv run pytest -q` 0 hata; CI yeşil; `test_turkish.py` koleksiyona girmiyor.

**S-002 — Memos yayın köprüsü**
- OLD: `writer.py` `from memos_cli import create_memo`; `memos_cli.load_env` ve `writer._load_env` `os.environ`'u eziyor; yayın başarı yolu testi yok.
- NEW: `memos_cli.post_memo` (mevcut public API) çağrılır; `.env` yükleme tek yerde toplanır ve mevcut ortam değişkenlerini **ezmez** (AD-8); `post_to_memos` başarı yolunda memo id döndürür; mocked `urlopen` ile POST başarı + hata testleri eklenir.
- Gerekçe: `auto_publish` ve tool yüzeyinden yayın akışı şu an fiilen çalışmıyor; sessiz `except` hatayı gizliyor.
- AC: Mock'lu Memos POST'unda `post_to_memos` memo id döner; token yoksa açık hata/log; env önceliği korunur.

**S-003 — Otomatik yayında doğrulama ve kalite kapıları**
- OLD: `auto_publish` tüm kümeleri işliyor; `update_state(published)` Memos'tan önce; slop/hallucination engellemiyor.
- NEW:
  - Yalnızca `verification_level.value >= CONFIG["auto_publish_min_level"]` olan kümeler taslak/yayın aşamasına girer; altındakiler `skipped`/`blocked` sayılır ve Memos'a gönderilmez.
  - Taslakta `scan_slop` REJECT ve `hallucination_check` FAIL yayını engeller; bulgular run klasörüne yazılır.
  - Durum `published` yalnızca Memos POST başarılıysa yapılır; başarısızlıkta run `verified` kalır ve `failed` sayılır.
  - Testler: düşük seviye kümeler yayınlanmaz; slop/hallucination FAIL durumunda Memos çağrılmaz; Memos hatası durumda durum `published` olmaz.
- Gerekçe: AD-1/AD-2 ihlali; PRD'nin temel doğrulama vaadi.
- AC: Yukarıdaki üç negatif senaryo test edilir; `state` ve dosya durumu tutarlıdır.

**S-004 — LLM timeout ve prompt güvenliği**
- OLD: `call_llm_sync` `timeout` parametresini kullanmıyor; `_call_llm_async` süresiz; `writer._generate_turkish_summary` içinde "As of May 2026, Donald Trump is the current/incumbent US President..." sabit iddiası ve İngilizce ay adı var; RSS başlıkları ve Atom özetleri sanitize edilmeden prompt'a giriyor.
- NEW: LLM çağrıları `asyncio.wait_for` ile sınırlanır; çalışan event loop içinde `call_llm_sync` çağrısı güvenli hata döndürür; sabit siyasi/tarihsel iddia prompt'tan çıkarılır, tarih formatı Türkçeye uygun hale getirilir; başlık ve Atom özetleri `_clean_html` + uzunluk sınırıyla temizlenir.
- Gerekçe: Dış çağrı timeout'u güvenlik/güvenilirlik kuralı; tarafsızlık ve prompt enjeksiyonu riski.
- AC: Timeout testi; prompt'ta sabit siyasi iddia yok; HTML/etiket içeren başlık temizlenir.

**S-005 — Bağımlılık sınırı**
- OLD: `pyproject.toml` zorunlu bağımlılıkları `numpy`, `python-dotenv`, `requests`, `requests-oauthlib`, `scikit-learn`, `scipy`, `sentence-transformers`, `torch`; kodda yalnızca `python-dotenv` (lazy) kullanılıyor; `torch`/`sentence-transformers` lazy import edilse de kurulumda zorunlu ve CI'da indiriliyor.
- NEW: Kullanılmayan paketler kaldırılır; `sentence-transformers`/`torch` `[project.optional-dependencies] embeddings` altına alınır; testlerde `_EMBEDDING_MODEL` sentinel'i ile model indirme kapatılır; CI minimum kurulumla koşar.
- Gerekçe: AD-6 opsiyonel/lazy sınırı; kurulum süresi/boyutu ve CI ağ bağımlılığı.
- AC: `uv sync --extra dev` sonrası testler model indirmeden geçer; `--extra embeddings` yolu belgelenir.

**S-006 — Tarih/tazelik**
- OLD: `_is_fresh` RFC 2822'de `published[:25]` ile saat dilimini atıp UTC varsayıyor; `_is_today` UTC gün kullanıyor (yorum "local timezone" diyor); Türkçe tarih dalı yalnızca `year-2`/`year-1` yıl string'ini arıyor, daha eski/diğer tarihleri kaçırıyor.
- NEW: `email.utils.parsedate_to_datetime` ile saat dilimi korunur; gün filtresi tanımlı yerel saat dilimine göre ya da açıkça UTC dokümantasyonuyla yapılır; Türkçe tarih formatı ayrıştırılır veya "unparseable → keep" davranışı bilinçli belgelenir.
- AC: `+03:00` farkı, gece yarısı sınırı ve eski Türkçe tarih testleri.

**S-007 — Küçük tutarlılık ve temizlik**
- `cluster_stories` 0.18/0.05 sabitleri adlı sabitlere bağlanır; `_ensure_embedding_model` başarısızken `False` yerine `None` döner; PRD Open Q #2 backoff metni kodla (3 deneme, 1s/2s) hizalanır; kırık `scripts/export_sources_to_json.py` (sabit `/root/PROJECTS/...` yolları, boş `NEWS_SOURCES`) kaldırılır veya repo-göreli çalışacak şekilde düzeltilir; `README/AGENTS/SKILL/USER_GUIDE` test ve depo durumu ile senkronlanır.

### 4.2 PRD değişiklikleri

- **§8 Open Question 2:** `üstel backoff (1s, 2s, 4s)` → `en fazla 3 deneme; iki bekleme (1s, 2s); 4xx tekrar edilmez; POST timeout tekrar edilmez` (E-001 sözleşmesiyle aynı).
- **§4.4 (Kalite Kapıları):** Yeni test edilebilir aksiyon: "Otomatik yayın akışında (`auto_publish`) doğrulama eşiği, slop ve halüsinasyon kapıları atlanmaz; yayın durumu yalnızca Memos yanıtı başarılıysa `published` olur." (FR-17/FR-18/FR-19 altında Consequences'a eklenir).
- **§4.3/FR-16:** `post_to_memos` başarı sözleşmesi (memo id) ve hata loglama davranışı netleştirilir.

### 4.3 Architecture Spine değişiklikleri

- **AD-1:** "Bir Story Kümesi ... yayınlanabilir" kuralına `auto_publish` dahil tüm yayın yolları ve Memos başarısından sonra durum geçişi eklenir.
- **AD-6 + Stack:** `torch` ve `sentence-transformers` opsiyonel `embeddings` extra'sı olarak işaretlenir; kullanılmayan `requests`, `requests-oauthlib`, `scikit-learn`, `scipy`, `numpy` Stack'ten çıkarılır.
- **AD-8:** `.env` yükleyen tüm kod (dotenv, `memos_cli.load_env`, `writer._load_env`) mevcut ortamı ezmez kuralına bağlanır.
- **AD-9:** `memos_cli` erişimi tek import desenine (plugin paketi içinde göreli/`from . import memos_cli`) hizalanır.

### 4.4 Doküman ve kayıt değişiklikleri

- `docs/project-context.md`: `scripts/stress_test.sh` referansları kaldırılır; "CI yok" → "CI `.github/workflows/ci.yml` (Python 3.12, `uv sync --extra dev && uv run pytest`)" olarak düzeltilir; 103 → güncel test sayısı; test komutu ve yeni kurallar işlenir.
- `docs/development/tech-debt.md`: şablon yer tutucuları gerçek kayıtlarla değiştirilir; Bölüm 2.2'deki bulgular uygun P seviyeleriyle (TD-001 …) girilir. Önerilen başlangıç: TD-001 (test/CI kırık, P0), TD-002 (Memos `create_memo` kırığı, P0), TD-003 (auto_publish kapı/durum tutarsızlığı, P1), TD-004 (LLM timeout + prompt güvenliği, P1), TD-005 (bağımlılık şişkinliği, P2), TD-006 (tarih/tazelik, P2), TD-007 (kırık export scripti, P3), TD-008 (doküman/şablon senkronu, P3).
- `docs/planning/`: Epic 1–4 ve yukarıdaki story kayıtları oluşturulur; `docs/development/` altına IR/SP/S/QR açılır; `STRUCT-001`/`STRUCT-002` kapsam doğrulaması ≥ QR sonrası `Reviewed-By` ile kapatılır.
- Bekleyen handoff'lar (`check-implementation-readiness` ← E-001, `spec` ← architecture) ilgili sahiplerince tüketilir.

---

## 5. Implementation Handoff

- **Değişiklik kapsamı:** Moderate — backlog henüz yok; önce epic/story kayıtları ve sprint-planning gerekir.
- **İlk alıcı:** `sprint-planning` (backlog/epic kesimi ve SP kaydı); ardından `dev-story`/Developer ajanı story'leri uygular.
- **Sorumluluklar:**
  - **PO / sprint-planning:** PRD FR-01–FR-23'ten Epic 1–4'ü ve S-001…S-008 story kayıtlarını üretmek; IR ve SP kaydını açmak.
  - **Developer:** S-001 → S-002 → S-003 → S-004 → P2/P3 sırasıyla uygulama; davranış değiştiren story'ler için E kaydı/ölçüm, test ve doküman senkronu.
  - **QA / QR:** test sonuçları, kapı senaryoları ve doküman tutarlılığını doğrulamak; tech-debt kayıtlarını kapatmak.
- **Başarı kriterleri:**
  1. `uv sync --extra dev && uv run pytest -q` tüm testler yeşil; CI yeşil.
  2. Mock'lu Memos POST ile `auto_publish` yayını başarılı; düşük doğrulamalı küme ve kalite kapısı FAIL olan taslak Memos'a gitmiyor; Memos hatası `published` bırakmıyor.
  3. LLM çağrısı timeout'lu; prompt'ta sabit siyasi iddia yok; RSS başlık/özetleri sanitize.
  4. Minimum kurulumda embedding modeli indirilmeden testler geçiyor; opsiyonel extra belgeli.
  5. Tarih/tazelik testleri saat dilimi ve gün sınırı senaryolarını kapsıyor.
  6. Epic/story/IR/SP kayıtları mevcut, tech-debt canlı defteri güncel, project-context senkron, STRUCT kayıtları kapatılmış, handoff'lar tüketilmiş.

---

## Change Navigation Checklist — Özet Durum

| # | Öğe | Durum | Not |
|---|---|---|---|
| 1.1 | Tetikleyici story | [!] Action-needed | Story yok; tetikleyici kullanıcı analiz talebi + kod doğrulaması |
| 1.2 | Çekirdek problem | [x] Done | Test/CI kırık, Memos köprüsü kırık, yayın kapıları atlanıyor, kayıtlar eksik |
| 1.3 | Kanıt | [x] Done | Komut çıktıları ve dosya satırları (Bölüm 1) |
| 2.1–2.5 | Epic etkisi | [!] Action-needed | Epic/SP yok; önerilen backlog S-001…S-008 |
| 3.1 | PRD çatışması | [!] Action-needed | Retry metni + otomatik yayın kapı tasarımı |
| 3.2 | Mimari çatışması | [!] Action-needed | AD-1, AD-6, AD-8, AD-9 güncellemeleri |
| 3.3 | UI/UX | [N/A] Skip | CLI/plugin; UX artefaktı yok |
| 3.4 | Diğer artefaktlar | [!] Action-needed | CI, project-context, tech-debt, export scripti |
| 4.1 | Direct Adjustment | Viable | Önerilen ana yol (Hibrit) |
| 4.2 | Rollback | Not viable | Geri alınacak kırık teslim yok; değerli işi kaybettirir |
| 4.3 | MVP Review | Viable (sınırlı) | Kapsam küçültme değil, kapı/netleştirme |
| 4.4 | Öneri | [x] Done | Hibrit, ≈25 puan, Orta risk |
| 5.1–5.5 | Proposal bileşenleri | [x] Done | Bu doküman |
| 6.1–6.2 | Gözden geçirme | [x] Done | — |
| 6.3 | Kullanıcı onayı | [x] Done | Kullanıcı onayladı (2026-12-21); kapsam Moderate, `sprint-planning`e devredildi |
| 6.4 | sprint-status güncellemesi | [N/A] Skip | sprint-status.yaml / SP kaydı henüz yok |
| 6.5 | Sonraki adımlar | [x] Done | Bölüm 5 |
