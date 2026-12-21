---
title: Haber Kuratör
status: final
created: '2026-12-21'
updated: '2026-12-21'
---

# PRD: Haber Kuratör

*Çalışma başlığı: Haber Kuratör — Hermes Agent Haber Doğrulama Eklentisi*

## 0. Document Purpose

Bu PRD, Haber Kuratör v3.1.0'ın mevcut kod tabanından çıkarılan ürün gereksinimlerini PM, geliştiriciler ve sonraki tasarım/mimari iş akışları için tek referansta toplar. Özellikler gruplanmış, gereksinimler FR kimlikleriyle numaralandırılmış, kavramlar Sözlük'te sabitlenmiştir. Mimari kararlar `../architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md` dosyasındadır; kullanım bağlamı `docs/project-context.md` içindedir.

## 1. Vision

Haber Kuratör, Hermes Agent içinde çalışan bir Haber Doğrulama Motoru'dur: çok kaynaklı RSS akışlarını çeker, aynı olayı bildiren haberleri Story Kümesi'ne toplar, olguları kaynaklar arasında çapraz doğrular ve yalnızca yeterli doğrulama düzeyine ulaşan kümelerden tarafsız Türkçe haber metni üretir.

Ürünün değeri, otomatik içerik üretiminde en büyük riski — tek kaynaklı, atıfsız veya uydurma iddiaların yayınlanması — süreç düzeyinde engellemesidir: her olgu en az iki bağımsız kaynağa dayandırılmadan yayınlanmaz; yayın öncesi slop ve halüsinasyon kapıları çalışır; yayın sonrası düzeltme/geri çekme izlenebilir bir kayıt bırakır.

Ürün, Hermes kullanıcısına araç ve slash komutlarıyla, operatöre ise `hermes haber` CLI'sı ve toplu otomatik yayın akışıyla seslenir; içerikler Memos Platformu'na yayınlanır.

## 2. Target User

### 2.1 Jobs To Be Done

- Haber akışını tek komutla taramak ve en çok kaynakta yer alan doğrulanabilir gelişmeleri görmek.
- Bir konuyu haber kaynaklarında aramak ve sonuçların doğrulama seviyesini anlamak.
- Doğrulanmış gelişmeleri insan onayı olmadan veya kontrollü biçimde Memos'a yayınlamak.
- Yayınlanmış bir haberi düzeltmek veya geri çekmek; tüm run geçmişini ve durumunu izlemek.

### 2.2 Non-Users (v1)

- Kendi haber kaynağını barındıran, çok dilli (Türkçe dışı) yayın yapan veya web/mobil arayüz bekleyen ekipler.

### 2.3 Key User Journeys

- **UJ-1. Yunus sabah brifingi için güncel haberleri tarar.**
  Yunus Hermes oturumunda `/haber fetch` yazar. Sistem kaynak RSS'lerini paralel çeker, promo ve eski haberleri ayıklar, benzer başlıkları tek Story Kümesi'nde toplar ve en çok kaynağa sahip 10 gelişmeyi kaynak kademeleriyle listeler. Alt tarafta doğrulanmış olanlar ✅, doğrulama eşiğinin altında kalanlar ⛔ rozetiyle görünür.
- **UJ-2. Editör doğrulanmış haberi yayına alır.**
  `/haber publish --auto` ile en yüksek öncelikli Story Kümeleri için Run oluşturulur; `fact-check-report.md` ve diğer dosyalar yazılır; Doğrulama Seviyesi ≥ HIGH olan run'lar `published` durumuna geçer.
- **UJ-3. Otomatik yayın Writer Agent ile çalışır.**
  `hermes haber auto-publish --today --limit 3` → haberler çekilir, doğrulanır, önceliklendirilir; her küme için Brief ve Taslak üretilir, Slop taraması ve rubrik öz-değerlendirmesi eklenir, run `published` olur ve içerik Memos'a gönderilir. Memos token'ı yoksa komut açık hata verir.
- **UJ-4. Muhabir bir iddiayı düzeltir.**
  Yayınlanmış bir run için `/haber correct <slug> "tarih hatalıydı" --info "Doğru tarih 12 Mart"` çalıştırılır; `correction.md` oluşur, durum `corrected` olur. Gerekirse Memos güncellemesi ayrı çağrıyla yapılır.
- **UJ-5. Yönetici sistem sağlığını denetler.**
  `hermes haber status`, `runs`, `audit` ve `/haber sources` komutlarıyla aktif run durumları, kaynak dağılımı ve sistem bütünlüğü incelenir.

## 3. Glossary

- **Story Kümesi** — Aynı olayı bildiren haber maddelerinin benzerlik eşiğiyle gruplanmış hali; kaynak sayısı ve kaynak kademesi dağılımı taşır.
- **Kaynak Kademesi (Tier)** — Kaynağın güvenilirlik sınıfı: PRIMARY (ağırlık 3), MAJOR (2), SPECIALIZED (1), SUPPLEMENTARY (1).
- **Doğrulama Seviyesi** — Çapraz doğrulama sonucu: CONFIRMED, HIGH_CONFIDENCE, MEDIUM_CONFIDENCE, LOW_CONFIDENCE, UNVERIFIED.
- **Run** — Bir haber öğesinin `runs/active/<slug>/` altındaki klasörü ve durum kaydı.
- **Durum (State)** — Run'ın 5 aşamalı yaşam döngüsü: captured, verified, published, corrected, archived.
- **Rota (Route)** — Run'ın yayın yolu sınıfı: VERIFIED, HIGH_SLOP, ESCALATED (eski adlar `STATE_ALIAS_MAP` ile eşlenir).
- **Slop** — Düşük kaliteli, tıklama tuzağı içeren kalıpların 4 kademeli regex taraması.
- **Halüsinasyon** — Taslakta kaynaksız istatistik, atıfsız alıntı, spekülatif dil veya belirsiz atıf.
- **Brief** — Writer'a verilen Writer Context Packet (`brief.md`).
- **Taslak** — `draft-package.md`: `[Özet]`, `[Detaylar]`, `[Kaynak]` bölümlü haber metni ve öz-değerlendirme.
- **Memos** — Harici yayın platformu; REST API üzerinden POST/PATCH/DELETE.

## 4. Features

### 4.1 Kaynak Yönetimi ve Haber Çekme

**Description:** Kaynak kataloğu JSON dosyasından yüklenir; kullanıcı kategori/ülke/trending/bugün filtreleriyle RSS akışlarını paralel çeker. Realizes UJ-1.

#### FR-01: Kaynak listesini yükleme

Sistem JSON kaynak kataloğunu `sources/news_sources.json` yolundan yükler; aday yollar plugin root, `~/.hermes/plugins/haber-kurator/` ve CWD sırasıyla denenir. `HABER_SOURCES_JSON` env değişkeni yolu ezer; dosya yoksa boş sözlük döner.

**Consequences (testable):**
- Kaynak dosyası varlığında `sources` sözlüğü dolu döner.
- `HABER_SOURCES_JSON` geçerli bir dosyaya işaret ettiğinde bu dosya kullanılır.
- Dosya yokluğunda çökme olmaz, boş sözlük döner.

#### FR-02: Kademeli kaynak filtresi

Kullanıcı kategori (`news`, `technology`, `business`, `science`) ve ülke (`turkey`, `global`) filtreleriyle kaynak alt kümesi seçebilir; her kaynak Tier, ağırlık, dil ve aktiflik bilgisini taşır.

**Consequences (testable):**
- Kategori+ülke birlikte verildiğinde yalnızca her iki koşulu da sağlayan kaynaklar çekilir.
- Tier ağırlıkları PRIMARY=3, MAJOR=2, SPECIALIZED=1, SUPPLEMENTARY=1'dir.

#### FR-03: Paralel RSS çekme ve hata toleransı

Sistem tüm beslemeleri `ThreadPoolExecutor` ile paralel çeker; her istekte retry/backoff ve timeout uygular; başarısız kaynak akışı durdurmaz.

**Consequences (testable):**
- Bir kaynak hata verdiğinde diğer kaynakların maddeleri sonuçta bulunur.
- Hata sayısı ve başarısızlık nedeni loglanır.

#### FR-04: Tekilleştirme ve tazelik filtresi

Başlık benzerliğine göre tekilleştirme; promo/reklam regex eleme; varsayılan 48 saat (trending modda 24 saat) tazelik; `today_only` ile takvim günü filtresi uygulanır.

**Consequences (testable):**
- Aynı başlığı taşıyan iki madde tek sonuç olur.
- 48 saatten eski haberler varsayılan akıştan çıkar.
- `today_only` yalnızca bugünkü tarihli maddeleri döndürür.

#### FR-05: Tarih/saat normalizasyonu

Tüm tarih karşılaştırmaları öncesinde iki taraf UTC'ye normalize edilir; naive/aware karışımı hata vermez.

**Consequences (testable):**
- Timezone içeren ve içermeyen yayın tarihleri aynı sonucu üretir.

#### FR-06: Story kümeleme

Sistem maddeleri başlık benzerliğiyle kümelere böler. Embedding modeli varsa `all-MiniLM-L6-v2` kosinüs benzerliği eşiği 0.18, yoksa Türkçe karakter normalize eden anahtar-kelime benzerliği eşiği 0.05 kullanılır; kümeler kaynak sayısına göre sıralanır.

**Consequences (testable):**
- Aynı olayı bildiren iki Türkçe/İngilizce başlık model yokken bile eşik altında kalmadığında tek kümede toplanır.
- Kümelerde `source_count` ve `tier_count` alanları bulunur.

#### FR-07: Çapraz doğrulama ve iddia eşleştirme

Sistem her kaynağın başlık+özetinden özel ad, sayı, yıl ve eylem kalıplarıyla iddialar çıkarır; 2+ bağımsız kaynakta geçen iddia `confirmed` sayılır. Sayısal çelişkiler doğrulama seviyesini bir kademe düşürür; rapor kaynak listesi, tier dağılımı, iddia bulguları ve karar satırıyla `fact-check-report.md`'ye yazılır.

**Consequences (testable):**
- İki bağımsız kaynakta aynı iddia geçiyorsa `verified_claims` artar.
- Çelişen sayısal iddia varken seviye en az LOW'a düşürülür ve `discrepancies` listesi doludur.

#### FR-08: Doğrulama seviyesi ve yayın eşiği

Seviye, kaynak kademelerinden hesaplanır: 2+ PRIMARY → CONFIRMED; 1 PRIMARY + 1 MAJOR → HIGH_CONFIDENCE; 2+ MAJOR → MEDIUM_CONFIDENCE; tek kaynak → LOW_CONFIDENCE; aksi UNVERIFIED. `CONFIG["min_verification_level"]` üstü `is_safe_to_publish` döndürür.

**Consequences (testable):**
- `is_safe_to_publish`, seviye eşik altındayken False döner.
- Rapor sertifika/karar satırı PASS veya BLOCKED içerir.

#### FR-09: Konu arama

`search_news` verilen sorguyu Google News RSS üzerinden arar, tekilleştirir, kümelendirir ve her kümeyi çapraz doğrular; sonuçlar doğrulanmış kümeler üstte olacak şekilde kaynak sayısına göre sıralanır.

**Consequences (testable):**
- Sonuç sözlüğü `total_results`, `clusters`, `verified_count` ve `results` alanlarını içerir.
- Sonuç yoksa açıklayıcı `note` döner.

### 4.2 Run Yaşam Döngüsü, Durum ve Düzeltme

**Description:** Doğrulanan her haber bir Run klasörüne dönüşür; durumu 5 aşamalı makine ve SQLite önbelleğiyle izlenir. Realizes UJ-2, UJ-4, UJ-5.

#### FR-10: Run oluşturma

`create_news_run` mevcut slug'ı ezmez; yeni run için `haber-object.md`, `idea.md`, `fact-check-report.md`, `context.md` dosyaları oluşturur; eşik üstü için route VERIFIED ve durum `verified`, altı için route REWRITE ve durum `captured` seçilir.

**Consequences (testable):**
- Aynı slug ikinci kez çağrıldığında `status: "exists"` döner ve dosyalar değişmez.
- Doğrulama eşiği üstündeki küme `verified` başlar.

#### FR-11: Durum makinesi geçişleri

Durumlar `captured → verified → published → corrected → archived` sırasında ve `STATE_TRANSITIONS` tablosundaki izinli geçişlerle değişir; eski adlar `STATE_ALIAS_MAP` ile normalize edilir; `update_state` aynı duruma yazımda dosyayı değiştirmez (idempotent) ve `force=True` yalnızca dosya sistemi kurtarmada kullanılır.

**Consequences (testable):**
- `published` durumundan `captured`'a geçiş reddedilir.
- Aynı duruma tekrar güncelleme `unchanged` döndürür ve `haber-object.md` değişmez.
- Geçersiz durum adı hata mesajı döndürür.

#### FR-12: SQLite durum önbelleği ve kurtarma

Durum önbelleği `.state_cache/state.db` SQLite veritabanında tutulur; legacy JSON önbellek otomatik taşınır; `sync_state` run klasörü dosyalarından durumu yeniden türetir.

**Consequences (testable):**
- Yeni run oluşturma sonrası SQLite'ta ilgili satır bulunur.
- Önbellek silindiğinde `sync_state` run dosyalarından durumu geri kazanır.

#### FR-13: Düzeltme ve geri çekme

Yalnızca `published` veya `corrected` durumundaki run için `correction.md` yazılır; durum `corrected` olur; retraction ve correction ayrı içerik blokları taşır.

**Consequences (testable):**
- `verified` durumdaki run'a düzeltme reddedilir.
- Başarılı düzeltmede `correction.md` ve corrected durumu oluşur.

### 4.3 İçerik Üretimi ve Yayın

**Description:** Doğrulanmış run için Writer Context Packet ve taslak üretilir; içerik LLM veya deterministik Türkçe şablonla oluşturulur ve Memos'a gönderilir. Realizes UJ-2, UJ-3.

#### FR-14: Brief üretimi

VERIFIED run için `generate_brief` kaynak atıf zorunluluğu ve fact-check raporunu içeren prompt ile `brief.md` üretir; LLM erişilemezse açıklayıcı hata döner.

**Consequences (testable):**
- `brief.md` oluşur ve en az Route, Key Facts, Source List bölümlerini taşır.
- LLM yokken hata sözlüğü döner, dosya yazılmaz.

#### FR-15: Taslak üretimi

`generate_news` LLM varsa Türkçe özet üretir, yoksa şablon yolundan geçer; her iki yol da `[Özet]`, `[Detaylar]`, `[Kaynak]` yapısını ve varsa `#DoğrulanmışHaber` etiketini üretir.

**Consequences (testable):**
- Çıktı her zaman `[Özet]` ve `[Kaynak]` içerir.
- PRIMARY kademeli çok kaynaklı kümede `#DoğrulanmışHaber` etiketi bulunur.

#### FR-16: Memos yayını

Sistem `MEMOS_API_URL` ve `MEMOS_TOKEN` ile içerik POST eder; güncelleme PATCH, silme DELETE yapar; token yoksa açık `RuntimeError` verir; tüm istekler timeout'ludur.

**Consequences (testable):**
- Token tanımlı değilse hata mesajı `MEMOS_TOKEN` adını içerir.
- Başarılı POST sonrası memo kimliği döner.

#### FR-17: Otomatik yayın

`auto_publish` haberleri çeker, kümeleri doğrular, `level*1000 + source_count` önceliğiyle ilk N kümeyi işler; var olan run'ları atlar; Brief, Taslak, Slop taraması ve rubrik öz-değerlendirmesi yazıp durumu `published` yapar ve Memos'a gönderir.

**Consequences (testable):**
- Mevcut slug'a sahip küme `skipped` sayacına eklenir.
- Memos başarısızlığı `failed` sayacını artırır ve döngü devam eder.

### 4.4 Kalite Kapıları

**Description:** Taslakların dil/format kalitesi ve kaynak doğruluğu yayından önce otomatik denetlenir. Realizes UJ-2, UJ-3.

#### FR-18: Kademeli slop taraması

Metin 4 kademeli regex listesiyle taranır; REJECT (tier1≥3 veya tier2≥5 veya tier3≥15), REVISE (tier1≥1 veya tier2≥3 veya tier3≥8) veya PASS skoru döndürülür; bulgular kademe bazında listelenir.

**Consequences (testable):**
- Ağır slop içeren metin REJECT alır.
- Temiz metin PASS ve sıfır bulgu döndürür.

#### FR-19: Halüsinasyon kontrolü

Taslak ana içeriğinde 200 karakter yakınında kaynak atfı olmayan sayı/istatistikler, spekülatif dil, atıfsız alıntılar ve belirsiz atıf kalıpları bulunur; yüksek önemli bulgu yoksa PASS'tir.

**Consequences (testable):**
- Atıfsız sayı içeren taslak `unsourced_statistic` bulgusuyla FAIL alır.
- Kaynaklı ve atıflı metin PASS döndürür.

#### FR-20: Rubrik, postmortem ve üslup

12 puanlık rubrik (geçme eşiği 8/12) LLM ile değerlendirilir; postmortem `feedback.md` yazar ve durumu değiştirmez; üslup profili güncellenebilir pattern listesi üretir.

**Consequences (testable):**
- Rubrik toplam skoru <8 iken `passes` False'tür.
- Postmortem sonrası run durumu değişmemiştir.

### 4.5 Ajan Arayüzleri ve Sistem Araçları

**Description:** Ürün Hermes araçları, slash komutları, CLI ve retriever ile tüm yeteneklerini sunar. Realizes UJ-1, UJ-3, UJ-5.

#### FR-21: Hermes kayıt ve araç şemaları

`register(ctx)` `haber_kurator_manager` (action enum'lu), `haber_kurator_retriever` (kategori enum'lu) ve `memos_publisher` araçlarını, `/haber` slash komutunu, `hermes haber` CLI'sını, hook'ları ve skill kaydını yapar; araç yanıtları JSON string'dir ve hatalar `{"error": ...}` olarak döner.

**Consequences (testable):**
- `/haber` bilinmeyen alt komutta kullanım listesi döndürür.
- Manager tool bilinmeyen/eksik action için yapılandırılmış hata döndürür.

#### FR-22: Retriever ve bilgi erişimi

Retriever `sources`, `source_summary`, `strategy`, `voice`, `run` (slug ile), `stores`, `learnings` (konu filtresiyle) kategorilerinden içerik döndürür.

**Consequences (testable):**
- `run` kategorisinde slug yoksa hata mesajı döner.
- `sources` kategorisinde kaynak kademesi özeti döner.

#### FR-23: Sistem araçları ve hook'lar

`setup`, `audit`, `list`, `get_next_actions`, `scan_slop`, `search_runs`, `get_all_runs`, `archive_run`, `sync_state` aksiyonları; `on_session_start` açılışta sürüm loglar; `post_tool_call` `fact-check-report.md` yazıldığında durumu `verified`, `correction.md` yazıldığında `corrected` yapar.

**Consequences (testable):**
- `audit` dizin/kaynak sağlık raporu döndürür.
- `archive_run` slug'ı arşive taşır ve durumu `archived` olur.

## 5. Non-Goals (Explicit)

- Kendi haber kaynağı veya editör paneli barındırmak.
- Türkçe dışı dillerde yayın yapmak.
- Gerçek zamanlı akış (streaming) veya push bildirimi sunmak.
- Otomatik retry kuyruğu veya Memos dışı CMS entegrasyonları.
- Ücretli/abonelikli içerik erişimi.

## 6. MVP Scope

### 6.1 In Scope

- Kaynak kataloğu, RSS/Google News çekme, filtreleme, kümeleme, çapraz doğrulama.
- Run yaşam döngüsü, SQLite durum önbelleği, düzeltme/geri çekme.
- Brief/taslak üretimi (LLM + şablon), slop/halüsinasyon/rubrik kapıları.
- Memos yayını, otomatik yayın, Hermes araç/komut/CLI/hook/retriever yüzeyleri.

### 6.2 Out of Scope for MVP

- Çoklu dil desteği — ürün Türkçe yayına odaklanır.
- Web/mobil arayüz — Hermes ajanı ve CLI yeterlidir.
- Memos yeniden deneme kuyruğu — ilk sürümde hata sayılır, manuel tekrar yapılır.
- CI ve otomatik stress testi borcu — izlenen açık konudur.

## 7. Success Metrics

**Primary**
- **SM-1**: Doğrulama kapısı doğruluğu — düşük doğrulamalı kümelerin yayına girmemesi. Validates FR-08, FR-10, FR-17.
- **SM-2**: Birim test geçişi — `uv run pytest` testlerinin tamamı geçer. Validates FR-01–FR-23.

**Secondary**
- **SM-3**: Otomatik yayın doğruluğu — Memos'a yayınlanan her taslakta `[Özet]/[Detaylar]/[Kaynak]` ve en az 2 kaynak atfı bulunur. Validates FR-15, FR-16, FR-17.

**Counter-metrics (do not optimize)**
- **SM-C1**: Yayın hızı — daha fazla yayın yapmak için doğrulama eşiği veya halüsinasyon kapıları gevşetilmemelidir. SM-1 ve SM-2'yi dengeler.

## 8. Open Questions (Yanıtlanmış Kararlar)

1. **`scripts/stress_test.sh` güncellenmeli mi?** — **Karar: Eski script kullanımdan kaldırılır.** Script hâlâ kaldırılmış `IDEA_ROUTES` ve `create_run` sembollerini import ediyor; güncel 5 durumlu akışı ve haber API'sini test etmiyor. Tek doğrulama yolu `uv run pytest` olur; gerekli entegrasyon duman testleri mock'lu pytest testi olarak yazılır. Script silinene kadar çalıştırılmaz.
2. **Memos retry kuyruğu?** — **Karar: Kalıcı kuyruk MVP'de yok; sınırlı retry eklenecektir.** Yalnızca geçici hatalarda (ağ hatası, timeout, HTTP 429/5xx) en fazla 3 deneme, üstel backoff (1s, 2s, 4s) yapılır; 4xx (özellikle 401/403) tekrar denenmez. POST timeout belirsizliğinde yinelenen memo riski nedeniyle otomatik yeniden POST yerine hata kaydı bırakılıp manuel onay istenir; kalıcı hata defteri/kuyruk v2'ye bırakılır.
3. **Eşik kalibrasyonu?** — **Karar: Mevcut sabitler ölçülmüş gerçek değil, açık hipotez olarak kabul edilir.** `_EMBEDDING_THRESHOLD = 0.18`, anahtar-kelime eşiği `0.05`, `HABER_MIN_VERIFICATION_LEVEL` (varsayılan 1) ve otomatik yayın seviyesi 2 birlikte değerlendirilir: `is_safe_to_publish` CONFIG eşiğini (1 = MEDIUM), insan onaysız otomatik ilerleme ise daha sıkı seviye 2'yi (HIGH) uygular. Kodda sabit yazılı 2 sabiti `CONFIG["auto_publish_min_level"]` (varsayılan 2) olarak yapılandırılabilir hale getirilmelidir. Eşik değişikliği ancak etiketli bir haber veri setiyle ölçüm kaydı üzerinden yapılır; mevcut kayıt yoksa değerler korunur ve varsayım olarak işaretlenir.
4. **Kaynak sayısı senkronu?** — **Karar: Tek doğruluk kaynağı `sources/news_sources.json`'dur (güncel: 36 aktif kaynak).** Dokümanlarda (README, SKILL.md, USER_GUIDE.md, plugin.yaml açıklaması) elle yazılmış kaynak sayısı ifadeleri ya güncel sayıya çekilir ya da sayı vermekten kaçınıp "kaynak kataloğu" ifadesi kullanılır; hesaplanabilir sayılar gelecekte JSON'dan türetilir. Testler en az bir kaynak kataloğu varlığını doğrular.
5. **CI ve pytest otomasyonu?** — **Karar: Evet, eklenir.** GitHub Actions iş akışı Python 3.12 ve `uv` kullanır; `uv sync --extra dev` sonrası `uv run pytest` çalıştırır. Testler `urllib.request.urlopen` mock'ladığı için ağ erişimi gerektirmez; ağır `torch`/`sentence-transformers` bağımlılıklarının testlerde import edilmemesi sağlanır. CI yeşil olmadan merge yapılmaz.

## 9. Assumptions Index

- §1 ve §4.3 yayının yalnızca Türkçe içerik ürettiği varsayımına dayanır; kod yapısı bu eğilimi destekler.
- §4.4 rubrik ve postmortem akışlarının Hermes LLM varlığında anlam kazandığı; LLM yokken fallback/hata ürettiği varsayılmıştır.
- §6.2 Memos yeniden deneme ve CI eksikliğinin MVP kapsamı dışında bilinen borç olduğu varsayılmıştır.
