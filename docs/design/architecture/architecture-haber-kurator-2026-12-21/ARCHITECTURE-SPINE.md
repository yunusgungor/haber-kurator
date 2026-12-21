---
name: haber-kurator
type: architecture-spine
purpose: build-substrate
altitude: feature
paradigm: 'katmanlı plugin + mixin kompozisyonu (HaberKuratorCore cephesi)'
scope: 'Haber Kuratör v3.1.0 — haber doğrulama, içerik üretimi ve Memos yayını'
status: final
created: '2026-12-21'
updated: '2026-12-21'
binds: [FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-08, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20, FR-21, FR-22, FR-23]
sources: ['docs/design/prds/prd-haber-kurator-2026-12-21/prd.md', 'docs/project-context.md']
companions: ['docs/design/architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md']
---

# Architecture Spine — Haber Kuratör

## Design Paradigm

**Katmanlı plugin + mixin kompozisyonu.** Hermes Agent eklentisi tek bir `HaberKuratorCore` cephesi sunar; çekme, tarama, yazım ve durum makinesi yetenekleri `haber_kurator/modules/` altındaki ayrı mixin'lerde yaşar ve core tarafından birleştirilir. Kayıt katmanı (`plugin_registry.py`), CLI (`cli.py`) ve araç/komut yüzeyleri yalnızca bu cepheyi çağırır.

## Invariants & Rules

```mermaid
flowchart TD
  Hermes[Hermes ctx API] --> Plugin[plugin_registry.py]
  Plugin --> Core[HaberKuratorCore]
  CLI[cli.py] --> Core
  WriterAgent[writer_agent.py] --> Core
  Core --> Fetcher[FetcherMixin]
  Core --> Scanner[ScannerMixin]
  Core --> Writer[WriterMixin]
  Core --> State[StateMachineMixin]
  Fetcher --> Models[models.py]
  Scanner --> Models
  Writer --> Models
  State --> Models
  Writer --> Memos[memos_cli.py]
  Fetcher --> Sources[sources/news_sources.json]
  State --> DB[(.state_cache/state.db)]
  Core --> Runs[runs/ dosya ağacı]
```

### AD-1 — Yayın doğrulama kapısı

- **Binds:** `all`, FR-07, FR-08, FR-10, FR-17
- **Prevents:** Doğrulama eşiği altındaki veya tek kaynaklı haberin otomatik yayınlanması
- **Rule:** Bir Story Kümesi yalnızca `CrossVerificationResult.verification_level.value >= CONFIG["min_verification_level"]` ise yayınlanabilir; altındaki küme `REWRITE` rotasıyla `captured` başlar ve `publish_verified_news` onu yayın durumuna ilerletmez.

### AD-2 — Beş durumlu yaşam döngüsü

- **Binds:** `all`, FR-10, FR-11, FR-12, FR-13
- **Prevents:** Farklı modüllerin run durumunu doğrudan yazarak geçiş kurallarını ve izlenebilirliği bozması
- **Rule:** Durumlar yalnızca `captured → verified → published → corrected → archived` kümesindendir; her geçiş `STATE_TRANSITIONS` tablosunda olmalı ve `update_state` üzerinden yapılmalıdır. `force=True` yalnızca dosya sistemi kurtarma (`sync_state`) ve düzeltme/arşivleme gibi zorunlu geçişlerde kullanılır. Eski adlar `STATE_ALIAS_MAP` ile normalize edilir.

### AD-3 — Dosya sistemi kaynak doğru, SQLite türetilmiş önbellek

- **Binds:** `all`, FR-10, FR-12
- **Prevents:** İki ayrı durum kaynağı arasında çelişki ve önbellek kaybında veri kaybı
- **Rule:** `runs/active/<slug>/` ve `runs/archive/<slug>/` altındaki dosyalar kaynak doğrudur; `.state_cache/state.db` türetilmiş bir önbellektir ve silinebilir olmalıdır. Önbellek kaybı/bozulmasında durum dosya sisteminden `sync_state` ile kurtarılır; yeni kalıcı veri yalnızca SQLite'a yazılmaz.

### AD-4 — UTF-8 ve Türkçe karakter zorunluluğu

- **Binds:** `all`
- **Prevents:** Türkçe/Unicode içerikte platforma bağlı encode hataları ve bozuk dosyalar
- **Rule:** Tüm dosya okuma/yazmaları `encoding="utf-8"` kullanır; JSON çıktıları `ensure_ascii=False` üretilir; Türkçe karakterler kaynakta ve veride literal tutulur. Türkçe içerik için `\uXXXX` kaçışı ve transliterasyon kullanılmaz.

### AD-5 — Slug dosya sistemi güvenliği

- **Binds:** FR-10, FR-13, FR-23
- **Prevents:** Geçersiz/çakışan slug'ın mevcut run'ı ezmesi veya dosya sistemi hatası
- **Rule:** Slug küçük harfe çevrilir, `[^a-z0-9\-_]` karakterleri `-` olur, ardışık `-` tekilleştirilir, baş/son `-` kırpılır ve 50 karakterle sınırlanır; boş slug `news-<zaman damgası>` olur. Aynı slug için mevcut run varsa dosyalar değiştirilmez ve `status: "exists"` döner.

### AD-6 — Opsiyonel ve lazy dış bağımlılık sınırı

- **Binds:** `all`, FR-06, FR-14, FR-15, FR-19
- **Prevents:** Plugin'in LLM, torch veya dotenv olmadan import edilememesi ve Hermes dışı ortamlarda çökmesi
- **Rule:** `torch`, `sentence-transformers`, `dotenv` ve Hermes LLM istemcisi top-level zorunlu import edilmez. Model yoksa anahtar-kelime benzerliği ve Türkçe şablon fallback'i devreye girer; LLM yoksa `generate_brief` açık hata, `generate_news` şablon çıktısı üretir.

### AD-7 — Dış ağ katmanı stdlib üzerinden

- **Binds:** FR-03, FR-09, FR-16
- **Prevents:** Farklı ağ istemcileri ve sarmalayıcılarla bağımlılık/uyumluluk dağılması
- **Rule:** RSS ve Google News istekleri `urllib.request` + `ThreadPoolExecutor` ile yapılır; tüm dış isteklerde timeout ve hata yakalama zorunludur. Memos istemcisi de `urllib.request` kullanır ve token'ı yalnızca `MEMOS_API_URL` hedefine `Authorization: Bearer` başlığıyla gönderir.

### AD-8 — Yapılandırma import anında okunur, env önceliklidir

- **Binds:** FR-01, FR-02, FR-08, FR-16, FR-21
- **Prevents:** Farklı modüllerin `HABER_*` ayarlarını farklı anlarda farklı değerlerle okuması
- **Rule:** `HABER_*` değişkenleri `models.py` içindeki `CONFIG` sözlüğüne import anında okunur; `load_dotenv()` mevcut ortam değişkenlerini ezmez. Testte/env değişikliğinde modülün yeniden yüklenmesi veya ilgili değerin monkeypatch'lenmesi gerekir. Varsayılanlar `.env.example` içinde belgelenir.

### AD-9 — Modül yerleşimi ve import yönü

- **Binds:** all
- **Prevents:** İş mantığının giriş noktalarına sızması ve döngüsel importlar
- **Rule:** Yeni yetenek `haber_kurator/modules/` altında ayrı bir modülde yaşar; veri modelleri/sabitler `models.py`'de kalır, iş mantığı mixin'lerde toplanır. Giriş noktaları (`plugin_registry.py`, `cli.py`, `writer_agent.py`) yalnızca core cephesini çağırır; `__init__.py` `sys.path` shim'ini kurar.

### AD-10 — Sürüm ve manifest senkronu

- **Binds:** FR-21
- **Prevents:** Farklı manifestlerde çelişen sürüm ve bağımlılık beyanları
- **Rule:** Sürüm üç yerde aynı olmalıdır: `pyproject.toml`, `plugin.yaml` ve `models.VERSION` (varsayılan 3.1.0); `plugin_registry.py` sürümü `models.VERSION`'dan türetir. Yeni zorunlu bağımlılık hem `pyproject.toml` hem `plugin.yaml` `python_dependencies` listesine eklenir ve `uv.lock` güncellenir.

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Naming (entities, files, interfaces, events) | Modül adları snake_case tekil kavram; mixin'ler `XxxMixin`; sabitler UPPER_CASE; slug'lar lowercase tireli |
| Data & formats (ids, dates, error shapes, envelopes) | Tarihler ISO 8601; run dosyaları Markdown; JSON hataları yapılandırılmış `{"error": ...}` sözlüğü; araç yanıtları JSON string |
| State & cross-cutting (mutation, errors, logging, config, auth) | Durum değişikliği yalnızca `update_state`; modüller `logging.getLogger(__name__)` kullanır; `print()` yalnızca CLI'da; token env'den okunur ve loglanmaz |

## Stack

| Name | Version |
| --- | --- |
| Python | >=3.12 |
| numpy | >=2.0 |
| python-dotenv | >=1.0 |
| requests | >=2.32 |
| requests-oauthlib | >=2.0 |
| scikit-learn | >=1.5 |
| scipy | >=1.14 |
| sentence-transformers | >=3.0 |
| torch | >=2.0 |
| rich | >=13.0.0 |
| pytest | >=9.0 |
| Hermes Agent Plugin API | v3.1.0 manifest |
| Memos REST API | v1 (`/api/v1/memos`) |

## Structural Seed

```text
haber-kurator/
  __init__.py          # plugin girişi, sys.path shim, register delege
  plugin_registry.py   # tool/slash/CLI/hook/skill kaydı
  cli.py               # hermes haber alt komutları
  haber_kurator_core.py # HaberKuratorCore + slop sabitleri
  haber_kurator/modules/
    models.py          # dataclass, enum, CONFIG, hatalar
    fetcher.py         # kaynak, RSS, kümeleme, doğrulama
    scanner.py         # brief/draft, kalite, düzeltme
    writer.py          # üretim, Memos, auto_publish
    state_machine.py   # durum geçişleri, SQLite
    llm.py             # LLM köprüsü
  writer_agent.py      # geriye uyumlu WriterAgent sarmalayıcısı
  memos_cli.py         # Memos REST istemcisi
  sources/             # news_sources.json
  strategy/ voice/ stores/ workflows/ references/
  runs/active/<slug>/  # kaynak doğru run dosyaları
  runs/archive/        # arşiv
  .state_cache/state.db # türetilmiş durum önbelleği
  docs/                # metodoloji ve tasarım kayıtları
```

```mermaid
flowchart LR
  subgraph Veri
    S[sources/news_sources.json]
    R[runs/active, runs/archive]
    D[(.state_cache/state.db)]
  end
  subgraph Cekirdek
    F[FetcherMixin]
    Sc[ScannerMixin]
    W[WriterMixin]
    St[StateMachineMixin]
    M[models.py]
  end
  S --> F
  F --> M
  Sc --> M
  W --> M
  St --> M
  F --> R
  St --> R
  St --> D
  W --> R
  W --> Memos[Memos API]
  F --> Net[RSS / Google News]
  W --> LLM[Hermes LLM veya sablon]
```

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
| --- | --- | --- |
| Kaynak yükleme ve filtreleme | `modules/fetcher.py`, `modules/models.py` | AD-6, AD-8, AD-9 |
| RSS çekme, kümeleme, doğrulama | `modules/fetcher.py` | AD-1, AD-7, AD-9 |
| Run yaşam döngüsü ve önbellek | `modules/state_machine.py`, `modules/models.py` | AD-2, AD-3, AD-5 |
| Brief, taslak, kalite kapıları | `modules/scanner.py`, `modules/writer.py`, `modules/llm.py` | AD-6, AD-9 |
| Memos yayını ve otomatik yayın | `modules/writer.py`, `memos_cli.py` | AD-1, AD-4, AD-7 |
| Hermes arayüzleri ve CLI | `plugin_registry.py`, `cli.py`, `__init__.py` | AD-9, AD-10 |

## Deferred

- Memos yayını için retry kuyruğu ve kalıcı hata defteri — manuel tekrar MVP için yeterli.
- Çoklu dil desteği ve dil bazlı kaynak kural setleri — ürün Türkçe yayına odaklı.
- Web/mobil editör paneli — Hermes ajanı ve CLI yüzeyi yeterli.
- Ölçüm kayıtlarının (kümeleme eşiği, doğrulama seviyesi) otomatik veri setiyle yeniden kalibrasyonu — mevcut sabitler kabul edildi.
- CI ve güncel stress testi altyapısı — açık konu olarak PRD'de izleniyor.
