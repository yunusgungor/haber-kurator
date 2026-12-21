---
project_name: 'haber-kurator'
user_name: 'Yunus'
date: '2026-12-21'
sections_completed: ['technology_stack', 'language_rules', 'framework_rules', 'testing_rules', 'quality_rules', 'workflow_rules', 'anti_patterns']
existing_patterns_found: 63
status: 'complete'
rule_count: 63
optimized_for_llm: true
---

# Project Context for AI Agents

_This file contains critical rules and patterns that AI agents must follow when implementing code in this project. Focus on unobvious details that agents might otherwise miss._

---

## Technology Stack & Versions

- **Dil:** Python `>=3.12` (pyproject.toml); 3.12 taban sözdizimi (`str | None`, `list[str]`) kullanılır, 3.13+ sözdizimi ve geriye uyum taklidi eklenmez
- **Sürüm üç yerde — senkron tut:** paket `haber-kurator` `pyproject.toml` (3.1.0), `plugin.yaml` (3.1.0), `models.py` `VERSION = os.getenv("HABER_VERSION", "3.1.0")` (`plugin_registry.py` bunu import eder); testler `VERSION == "3.1.0"` bekler; test öncesi `HABER_VERSION` env temizlenir
- **İki manifest sınırı:** Hermes plugin kurulumu `plugin.yaml` `python_dependencies`'ı (yalnızca rich>=13.0.0), paket kurulumu `pyproject.toml` bağımlılıklarını (numpy>=2.0, python-dotenv>=1.0, requests>=2.32, requests-oauthlib>=2.0, scikit-learn>=1.5, scipy>=1.14, sentence-transformers>=3.0, torch>=2.0) kurar; yeni zorunlu bağımlılık iki manifeste de eklenir, `uv lock` güncellenir
- **Opsiyonel/lazy import zorunlu:** `torch`/`sentence-transformers` (`_ensure_embedding_model` iki durumlu sentinel) ve `dotenv` (`try/except ImportError`) top-level zorunlu import edilmez; `agent.auxiliary_client` ImportError'da `None` döner (`modules/llm.py`)
- **Ağ katmanı stdlib:** RSS/HTTP istekleri `urllib.request` + `ThreadPoolExecutor` ile yapılır (`requests` pyproject'te olsa da fetcher kullanmaz)
- **LLM çağrısı:** async bağlamda `call_llm_with_fallback`; `call_llm_sync` yeni event loop açar, çalışan asyncio döngüsü içinden çağrılmaz
- **Tuning sabitleri:** `_EMBEDDING_MODEL = "all-MiniLM-L6-v2"` ve `_EMBEDDING_THRESHOLD = 0.18` (E-017 ölçümüyle ayarlı) gerekçesiz değiştirilmez
- **Yapılandırma:** `HABER_*` env değişkenleri `models.py` içindeki `CONFIG` sözlüğüne **import anında** okunur; `load_dotenv()` mevcut env'i ezmez (env öncelikli). Testte env değiştirirken modülü yeniden yükle veya monkeypatch hedefle; varsayılanlar `.env.example` içinde
- **Kaynak listesi:** tek doğruluk kaynağı `sources/news_sources.json` (`scripts/export_sources_to_json.py` dışa aktarır); `_load_news_sources` plugin root → `~/.hermes/plugins/haber-kurator/` → CWD adaylarını sırayla arar, `HABER_SOURCES_JSON` ile ezilir, dosya yoksa boş sözlük döner (gömülü fallback yok)
- **Platform:** Hermes Agent General Plugin (`__init__.py` → `register(ctx)`); `__init__.py` içindeki `sys.path` shim'i `haber_kurator.modules.*` importları için zorunlu
- **Kod yerleşimi:** mixin'ler `haber_kurator/modules/` altında ayrı dosyalar (`fetcher.py`, `scanner.py`, `writer.py`, `state_machine.py`, `llm.py`, `models.py`); `haber_kurator_core.py` `HaberKuratorCore` sınıfı ve slop pattern sabitlerini birleştirir. `pyproject.toml` `packages.find` yalnızca `haber_kurator*` paketler — yeni modüller bu pakete girer; üst düzey `cli.py`/`plugin_registry.py`/`haber_kurator_core.py` Hermes plugini olarak dosyadan yüklenir
- **Depolama:** run klasörü dosyaları (`runs/active/<slug>/`, `runs/archive/`) kaynak doğrudur; SQLite `.state_cache/state.db` gitignore'da, türetilmiş ve atılabilir önbellektir — kayıp durumunda `sync_state(force=True)` dosya sisteminden kurtarır; testlerde `tmp_path` root ver
- **Geliştirme araçları:** pytest>=9.0, paket yöneticisi `uv` (`uv.lock`); lint/format yapılandırması yok — çevre kodun stiline uy; `rich` yalnızca `cli.py` sunum katmanında kullanılır

## Critical Implementation Rules

### Language-Specific Rules

- **UTF-8 zorunlu:** tüm dosya okuma/yazma `encoding="utf-8"`, JSON çıktısı `ensure_ascii=False`; Türkçe karakterler kaynakta/veride/README'de literal yazılır (`\uXXXX` kaçışı ve transliterasyon yok)
- **Hata deseni iki katmanlı:** eksik slug/run gibi kullanıcı girdileri `{"error": "..."}` döndürür; altyapı hataları `HaberKuratorError` alt sınıfları (`SourceError`, `StateError`, `ConfigError`, `LLMError`) ile `slug=` bağlamı verilerek fırlatılır
- **Dar except:** `except Exception` yalnızca sınır katmanında (ağ/LLM/parsing) ve loglayıp düşmeli (fallback dönüş) kullanılır; `logger.warning/error` tercih edilir, modüllerde `print()` yoktur
- **Timezone:** `fromisoformat` timezone-aware dönebilir; karşılaştırma öncesi her iki taraf `timezone.utc`'ye normalize edilir — naive/aware datetime çıkarması yasak
- **Path:** dosya yolları `pathlib.Path` ile `self.root` / `self.active_runs` üzerinden birleştirilir; string birleştirme ve hardcoded mutlak yol yok
- **Slug (`_slugify`):** başlık lowercase, `[^a-z0-9]` → `-`, 50 karakterle kırp, ardışık `-` tekilleştir, baş/son `-` kırp; boşsa `news-<YYYYMMDDHHMMSS>`; sonuç `YYYY-MM-` önekli. Var olan run klasörü overwrite edilmez, `{"slug", "status": "exists"}` döner
- **Tarih/format:** tarih alanları ISO 8601 string olarak saklanır; JSON dönen tool metodları `json.dumps(..., indent=2, ensure_ascii=False)` kullanır
- **Modül importları:** iç modüller `from haber_kurator.modules.X import Y` ile mutlak import edilir; doğrudan çalıştırılabilir script'ler `sys.path.insert(0, repo_root)` deseni kullanır (`tests/test_haber_kurator_core.py`)

### Framework-Specific Rules

- **Plugin girişi:** `__init__.py` yalnızca `sys.path` shim'ini kurar ve `plugin_registry.register(ctx)`'e delege eder; `register` içinde `HaberKuratorCore(Path(__file__).parent)` bir kez oluşturulur ve kaydedilen tool/hook/komutlar bu kapanışı paylaşır
- **Manifest senkronu:** yeni tool/hook/komut/skill `plugin_registry.py`'de `ctx.register_*` çağrısına **ve** `plugin.yaml` `provides_*` listesine birlikte eklenir; `register` imzası `register(ctx: Any)` olarak kalır
- **Tool deseni:** tool'lar tek bir `action` enum'lu şema + JSON string döner (`json.dumps(..., ensure_ascii=False)`); tool katmanından exception sızdırılmaz, hata `{"error": ...}` JSON'u olarak döner; aksiyon eşlemesi `tool_haber_kurator_manager` / `tool_haber_kurator_retriever` sarmalayıcılarındadır
- **Hook imzası:** `on_session_start(**kwargs)` ve `post_tool_call(tool_name, args, result, **kwargs)` esnek `**kwargs` kabul eder; `ctx.register_hook(name, fn)` ile kaydedilir
- **CLI ve slash komut:** `ctx.register_cli_command("haber", setup_fn=lambda sub: register_cli(sub, core))`; `cli.py` `register_cli(haber_parser, core)` fonksiyonuyla argparse subparser ağacı kurar. `/haber` slash komutu `ctx.register_command` ile; skill `ctx.register_skill` + `SKILL.md` ile
- **Mixin sözleşmesi:** mixin'ler `HaberKuratorCore.__init__`'in sağladığı `root`, `strategy`, `voice`, `active_runs`, `stores`, `workflows`, `archive`, `references`, `_state_cache`, `_state_cache_dir`, `_db_path` gibi özniteliklere güvenir; yeni mixin bu sözleşmeyi docstring'inde belgeler, core dışında başlatma yapmaz
- **Durum geçişi:** durum değişiklikleri yalnızca `update_state(slug, new_state, force=..., route=...)` üzerinden yapılır; 5 durumlu `STATE_LIFECYCLE` + `STATE_TRANSITIONS` kontrolü ve `STATE_ALIAS_MAP` eski ad eşlemesi korunur; FS kurtarma dışında `force=True` kullanılmaz
- **İçerik formatı:** Writer çıktısı Türkçe `[Özet]` / `[Detaylar]` / `[Kaynak]` bölümleridir; yayınlanan haberlerde 2+ bağımsız kaynak doğrulaması olmadan yayın yolu açılmaz

### Testing Rules

- **Çalıştırma:** `uv run pytest` (conftest: paket `uv pip install -e .` ile import edilebilir); test öncesi `HABER_VERSION` env'i temizlenir çünkü `TestConstants` `VERSION == "3.1.0"` bekler
- **Dosya/örgüt:** tek birim test dosyası `tests/test_haber_kurator_core.py` (103 test); alan başına pytest sınıfı (`TestRssFetchRetry`, `TestStateMachine`, `TestSlopDetection`, `TestRunManagement`, `TestNewsVerification`, `TestStatePersistence`, `TestLoadIdempotency`, `TestWriterAgent`, `TestSearchNews`, `TestLLMFunctions`) + `test_is_fresh_*` gibi modül düzeyi fonksiyonlar
- **İzolasyon:** her test `HaberKuratorCore(tmp_path)` fixture'ı ile kendi geçici root'unu ve taze SQLite `state.db`'sini alır; testler arası global durum paylaşılmaz, gerçek repo `runs/` klasörüne yazılmaz
- **Ağ yok:** HTTP testleri `patch("urllib.request.urlopen", ...)` ile MagicMock context manager kullanır; gerçek RSS/ağ çağrısı ve `time.sleep` beklemesi testte yapılmaz
- **Import deseni:** test dosyası `sys.path.insert(0, repo_root)` yapar ve `haber_kurator_core` üzerinden import eder (plugin paketi dışından çalışır)
- **LLM mock:** Writer/Scanner testlerinde `call_llm_sync` / `call_llm_with_fallback` patch'lenir; LLM yokken fallback davranışı da test edilir
- **Regresyon iddiaları:** sabit değişikliklerini kırmamak için asgari eşikler test edilir — `STATE_LIFECYCLE` 5 durum, slop pattern toplamı >= 54, `dataclass` varsayılanları
- **Stress testi:** entegrasyon/kenar durum kontrolü `bash scripts/stress_test.sh` (çalışma öncesi/sonrası `/tmp/haber-kurator-test*` temizlenir); Hermes entegrasyonu öncesi plugin `$hermes_home/plugins/haber-kurator` altına kopyalanır
- **Yeni test:** yeni özellik/branch için aynı dosyada ilgili sınıfa veya yeni `Test*` sınıfına test eklenir; ağ/hata branch'leri mock'lanır

### Code Quality & Style Rules

- **Biçim:** linter/formatter yapılandırması yok — çevre dosyanın stiline birebir uy: 4 boşluk girinti, satır sonu, mevcut import sırası (stdlib → üçüncü parti → iç paket)
- **Dosya/adlandırma:** dosya adları snake_case, tek kavram (`fetcher.py`, `state_machine.py`); sınıflar PascalCase (`HaberKuratorCore`, `RunState`), mixin'ler `XxxMixin`; fonksiyon/değişken snake_case, gizli yardımcılar `_` önekli; sabitler UPPER_CASE modül düzeyinde (`STATE_LIFECYCLE`, `FULL_SLOP_TIER1`, `CONFIG`)
- **Dokümantasyon:** her modül başlık docstring'i (başlık + `===` alt çizgi + ne yaptığı) ve mixin sınıfı docstring'i taşır; karmaşık fonksiyonlarda `Args:` / `Returns:` bölümleri yazılır; yorumlar "neden"i açıklar ("ne" koddan okunur)
- **Bölüm ayraçları:** dosya içi bölümler `# ══════` başlık blokları, alt bölümler `# ────` çizgileriyle ayrılır (mevcut dosyalardaki düzeni koru)
- **Veri modelleri:** `models.py` yalnızca dataclass/enum/exception/sabit içerir, iş mantığı barındırmaz (döngüsel import riskini önler); yeni model dataclass olarak eklenir
- **Tip ipuçları:** çoğu fonksiyon imzası tiplidir; yeni kodda Python 3.12 tipleri (`str | None`, `dict[str, Any]`) tercih edilir, mevcut `Optional[...]` kullanımları topluca değiştirilmez
- **Dil kullanımı:** sınıf/fonksiyon/değişken adları İngilizce; kullanıcıya dönük CLI mesajları, docstring açıklamaları ve README/AGENTS dokümanları Türkçedir (mevcut dosyalar karışık; bulunduğun dosyanın diline uy)
- **Sihirli sayılar:** eşik ve zaman aşımları `CONFIG` sözlüğüne veya adlı modül sabitine taşınır (`_EMBEDDING_THRESHOLD`, retry delay'leri); kod içine çıplak sabit gömülmez
- **Loglama:** modüller `logging.getLogger(__name__)` kullanır; `logger.warning("mesaj %s", deger)` biçimi tercih edilir

### Development Workflow Rules

- **Git:** varsayılan dal `master`; commit'ler Conventional Commits önekiyle atılır (`feat:`, `fix:`, `refactor:`, `chore:`, `docs:`) ve gerekiyorsa `(scope)` + metodoloji kayıt kimliği eklenir — örn. `refactor: consolidate LLM calls into modules/llm.py (E-023)`
- **CI yok:** testler ve stress testi yerelde çalıştırılır (`uv run pytest`, `bash scripts/stress_test.sh`); merge öncesi ilgili testler geçmiş olmalıdır
- **Metodoloji zinciri:** yeni özellik/refactor çalışması `docs/` altındaki metodoloji kayıtlarına (E → IR → SP → S → QR → PR) bağlanır; ölçülen değişiklikler `E-xxx` kaydına atıfla commit edilir. Proje ayarları `docs/config.toml`'da (dil Türkçe), şablonların görünmez HTML yorumları silinmez, `tech-debt.md` başlık/tablo şekli şablonla aynı tutulur
- **Sürüm yükseltme:** `pyproject.toml`, `plugin.yaml`, `models.py` `VERSION` (ve varsa test beklentisi) birlikte güncellenir; bağımlılık değişirse `uv lock` yenilenir
- **Hermes entegrasyon testi:** testten önce plugin dosyaları `$hermes_home/plugins/haber-kurator` altına kopyalanır; `plugin_registry.py` `_RELOAD_TARGETS` yalnızca aktif ajan oturumunda kod değişikliğini yakalamak içindir — kalıcı çözüm dosyaları Hermes home'a kopyalamaktır
- **Gizliler:** `.env` ve `.env.*` gitignore'dadır, asla commit edilmez; yalnızca `.env.example` güncellenir. `.state_cache/` ve `runs/` üretim verileri gitignore'da kalır
- **Doküman senkronu:** CLI komutu/tool/aksiyon eklenince `README.md`, `SKILL.md` ve `AGENTS.md` (test senaryoları) ilgili bölümleri güncellenir; `AGENTS.md` bazı eski bilgiler içerebilir, kod ve `scripts/` gerçek davranışı doğrular

### Critical Don't-Miss Rules

- **Tek kaynakla yayınlama:** 2+ bağımsız kaynak doğrulaması (LOW_CONFIDENCE değil) olmadan haber yayınlanmaz; `CONFIG["min_verification_level"]` altındaki doğrulamalar insan onayı ister
- **Doğrulama katmanlarını atlama:** slop taraması (4 kademe) ve hallucination kontrolü pipeline'da atlanmaz; slop pattern listeleri değiştirildiğinde `>= 54` test eşiği korunur
- **Mevcut run'ı ezme:** aynı slug için mevcut run klasörü varsa üzerine yazılmaz, `status: "exists"` döner; `runs/active/` ve `.state_cache/` git'e eklenmez
- **Güvenlik:** Memos token'ı yalnızca `MEMOS_TOKEN` env'inden okunur, log/çıktıya yazılmaz, sadece `MEMOS_API_URL` hedefine gönderilir; tüm dış HTTP çağrılarına timeout verilir; RSS/HTML içeriği güvenilmeyen veri olarak işlenir (başlık/özet metinlerini etiketlerden temizle, LLM'e/prompt'a ham şüpheli HTML enjekte etme)
- **Kenar durumları sessizce çökme:** boş/yalnızca boşluk içerik, 0 baytlık dosya, emoji/CJK/Arapça gibi Unicode içerik, izin kilitli klasör ve bozuk state önbelleği hata fırlatmak yerine loglanıp güvenli varsayılana düşer (mevcut `except (OSError, PermissionError)` ve `sync_state(force=True)` desenleri)
- **Regex ve pattern değişikliği:** slop pattern'leri Türkçe/İngilizce gerçek içerikte test edilmeden eklenmez; `re` desenleri satır sonu/başlangıç çapalarıyla mevcut listeyle uyumlu yazılır
- **Performans tuzakları:** kaynak başına ağ çağrıları `ThreadPoolExecutor` (`rss_max_workers`) ile paralelleştirilir, SQLite durum cache'i her run için dosya taramasına tercih edilir; yeni bir ağ/LLM döngüsü seri ve retry'siz yazılmaz
- **Ölçüm iddiasında kanıt:** performans/eşik değişikliği iddiası test veya `E-xxx` kaydı olmadan yazılmaz; "çalışıyor" demek için ilgili testi/stress testini çalıştırıp sonucu raporla
- **Şablon ve .metodoloji dosyaları:** `docs/development/_template_*.md` içindeki HTML yorumları ve tablo şekli değiştirilmez; `.metodoloji/` çıktıları commit edilmez

---

## Usage Guidelines

**For AI Agents:**

- Read this file before implementing any code
- Follow ALL rules exactly as documented
- When in doubt, prefer the more restrictive option
- Update this file if new patterns emerge

**For Humans:**

- Keep this file lean and focused on agent needs
- Update when technology stack changes
- Review quarterly for outdated rules
- Remove rules that become obvious over time

Last Updated: 2026-12-21
