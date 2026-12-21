# Story 1.1: Memos yayın köprüsünü onar (S-002)

- **Date:** 2026-12-21
- **Status:** done
- **Rigor Tier:** 2
- **Sprint:** SP-001
- **Priority:** High
- **Story points:** 3
- **Assignee:** Developer
- **Epic:** Epic 1

<!-- YAML Frontmatter (auto-filled)
baseline_commit: a4fa899de5d9a7f397e2f63c1a08b74dfd09cac7
experiment_refs:
  - id: E-003
    scope: "AC-001, AC-002, AC-003, AC-004"
    status: APPROVED
-->

<!-- Methodology record: docs/development/stories/S-002.md -->

## Story

As a bot operatörü,
I want Writer ve otomatik yayın akışının Memos'un gerçek `post_memo` API'sini kullanmasını ve yapılandırmayı tek yerden tutarlı okumasını,
so that doğrulanmış haberlerin Memos'a gerçekten ulaşması ve yayın başarısının doğru raporlanması.

## Acceptance Criteria

1. [AC-001] **Given** `memos_cli.py` içinde `post_memo` tanımlı ve ortamda geçerli `MEMOS_TOKEN`/`MEMOS_API_URL` var **When** `WriterMixin.post_to_memos(article)` çağrılır **Then** `memos_cli.post_memo` kullanılır ve memo kimliği döndürülür; var olmayan `create_memo` importu bulunmaz.
   - Test: `tests/test_memos_publish_bridge.py::test_post_to_memos_success_path`
   - Type: agent-verifiable
   - Measured: false
   - Verify: `uv run pytest tests/test_memos_publish_bridge.py::test_post_to_memos_success_path -q`

2. [AC-002] **Given** `MEMOS_TOKEN` ortam değişkeni tanımlı değil **When** yayın denenir **Then** açık bir hata/log üretilir (MEMOS_TOKEN mesajı) ve sessiz başarı dönülmez (`None` döner).
   - Test: `tests/test_memos_publish_bridge.py::test_post_to_memos_missing_token_logs_error`
   - Type: agent-verifiable
   - Measured: false
   - Verify: `uv run pytest tests/test_memos_publish_bridge.py::test_post_to_memos_missing_token_logs_error -q`

3. [AC-003] **Given** ortamda `MEMOS_TOKEN` ve `.env` içinde farklı bir değer var **When** yapılandırma yüklenir **Then** mevcut ortam değişkeni korunur (AD-8) ve `.env` yükleme tek yerde (`memos_cli.load_env`) toplanmıştır; `WriterMixin._load_env` kopya ayrıştırıcı içermez.
   - Test: `tests/test_memos_publish_bridge.py::test_load_env_preserves_existing_environment_values`
   - Type: agent-verifiable
   - Measured: false
   - Verify: `uv run pytest tests/test_memos_publish_bridge.py -q -k "env or loader"`

4. [AC-004] **Given** `urlopen` mock'lu bir başarılı POST yanıtı (`{"name": "memos/..."}`) döndürüyor **When** `test_post_to_memos_success_path` çalışır **Then** test gerçek `post_to_memos` → `post_memo` → `_api_request` yolunu kullanır, POST isteği gönderildiğini ve memo kimliğinin döndüğünü doğrular.
   - Test: `tests/test_memos_publish_bridge.py::test_post_to_memos_success_path`
   - Type: agent-verifiable
   - Measured: false
   - Verify: `uv run pytest tests/test_memos_publish_bridge.py -q`

## Technical Tasks

- [x] Task 1: `.env` yüklemeyi `memos_cli.load_env()` içinde tek yerde topla; mevcut ortam değişkenlerini ezmeyecek şekilde `os.environ.setdefault` kullan ve `WriterMixin._load_env` yöntemini bu tek yükleyiciye delege et (AC: AC-003)
  - [x] Subtask 1.1: `memos_cli.load_env()` dosyadaki anahtarları `os.environ.setdefault(key, value)` ile yükler; mevcut `MEMOS_TOKEN` ezilmez
  - [x] Subtask 1.2: `writer.py` içindeki kopya `.env` ayrıştırıcısı kaldırılır; `_load_env()` `memos_cli.load_env()` çağırır; yanlış `haber_kurator/.env` yolu ortadan kalkar
- [x] Task 2: `memos_cli.post_memo` başarılı yanıtta memo kimliğini döndürür; `WriterMixin.post_to_memos` gerçek API'yi çağırır ve hatada açık log yazıp `None` döner (AC: AC-001, AC-002)
  - [x] Subtask 2.1: `create_memo` kaldırıldı; `post_memo(content, tags)` çağrılıyor
  - [x] Subtask 2.2: `memos/<id>` son segmenti döndürülüyor; memo kimliği yoksa hata loglanıyor ve `None` dönüyor
  - [x] Subtask 2.3: `plugin_registry.py` çağrısı ve E-001 retry davranışı değişmedi
- [x] Task 3: `tests/test_memos_publish_bridge.py` içinde gerçek Writer→post_memo→urlopen yolu, eksik token, ortam önceliği ve ortak yükleyici testleri eklendi (AC: AC-001, AC-002, AC-003, AC-004)
  - [x] Subtask 3.1: `test_post_to_memos_success_path` gerçek `urlopen` çağrısını mock'lar ve POST/ID'yi doğrular
  - [x] Subtask 3.2: `test_post_to_memos_missing_token_logs_error` `caplog` ile hatayı ve `None` dönüşünü doğrular
  - [x] Subtask 3.3: Environment önceliği ve `_load_env` delegasyonu doğrulanır
- [x] Task 4: `uv run pytest -q` 117 testi ve odaklı köprü/retry paketi 13 testi geçti (AC: AC-001, AC-002, AC-003, AC-004)

## Definition of Done

- [x] DoD-001: All acceptance criteria met (AC: AC-001, AC-002, AC-003, AC-004)
  - Verify: `uv run pytest -q`
  - Evidence: `uv run pytest -q` → 117 passed in 43.66s
- [x] DoD-002: E-001 Memos retry sözleşmesi testleri değişmeden geçer (AC: AC-001)
  - Verify: `uv run pytest tests/test_memos_retry.py -q`
  - Evidence: `uv run pytest tests/test_memos_retry.py -q` → 7 passed
- [x] DoD-003: E-003 kapsamındaki dosyalar değişir; `create_memo` referansı kalmaz (AC: AC-001)
  - Verify: `git diff --name-only` ve `rg "create_memo"`
  - Evidence: `rg "create_memo" haber_kurator/modules/writer.py memos_cli.py` → no matches
- [x] DoD-004: Code review ve QR tamamlandı (AC: AC-001)
  - Verify: QR-002 kaydı
  - Evidence: QR-002 APPROVED; all three review layers complete

## Dev Notes

- Mevcut durum (başlangıç):
  - `haber_kurator/modules/writer.py:245-260` `post_to_memos` içinde `from memos_cli import create_memo` çağırıyor; `create_memo` tanımlı değil, geniş `except Exception` bunu yutup her yayında `None` dönüyor.
  - `memos_cli.py:88-103` `post_memo` başarıda `True` döndürüyor; `WriterMixin.post_to_memos` ise `dict` veya metin bekliyor. Memo kimliği için `post_memo` yanıttaki `result["name"]` değerini döndürmelidir (string; truthy olduğu için mevcut çağıranlar geriye uyumlu).
  - `memos_cli.py:22-31` `load_env()` `.env` değerlerini `os.environ[key] = val` ile ezip ortam önceliğini bozuyor (AD-8 ihlali).
  - `haber_kurator/modules/writer.py:121-129` ikinci bir `.env` ayrıştırıcı içeriyor ve yolu `haber_kurator/.env` (repo kökü değil) olarak hesaplıyor. `writer_agent.py:25-29` `core._load_env()` çağırıyor; bu yöntem delegasyon olarak korunmalıdır.
- Değişiklik sınırı:
  - `memos_cli.py` yalnızca `load_env` (setdefault) ve `post_memo` dönüş değeri için düzenlenir; E-001 APPROVED `_api_request` retry mantığına (`_is_retryable`, `RETRY_DELAYS`, `MAX_ATTEMPTS`, timeout 15s) dokunulmaz.
  - `plugin_registry.py:168-176` `memos_publisher` `post_memo` dönüşünü kullanmaz; davranışı korunmalıdır.
  - `WriterMixin.auto_publish` yayın kapısı/durum tutarlılığı Story 1.2 (S-003) kapsamındadır; bu story'de değiştirilmez.
- Mimari uyum: AD-7 (Memos erişimi yetenek sınırı yalnızca `memos_cli`; Writer API sarmalar), AD-8 (`.env` mevcut ortamı ezmez, tek yükleyici).
- Test standartları: yeni testler `tests/test_memos_publish_bridge.py` altında; `post_to_memos` mock'lanmaz, `urllib.request.urlopen` mock'lanır. Repo kökü `pythonpath = ["."]` ve `tests/conftest.py` ile `sys.path`'e ekli. UTF-8 dosya yazımı, Türkçe karakterler literal.
- Önceki story (S-001) öğrenimleri: test paketi 111 test ile yeşil ve Python 3.12; kök `__init__.py` paket-korumalı import; yeni test dosyaları `tests/**` altında STRUCT kapsamına eklenir; değişiklikten sonra tam `uv run pytest -q` çalıştırılır.
- Git geçmişi: son commit `a4fa899 fix: repair test suite and CI for S-001`; öncesinde `a57f78e chore: add methodology design docs, context, CI and Memos retry (E-001)`. E-001 `docs/experiments/E-001.md` APPROVED.
- Karar: API yanıtında `name` yoksa `post_memo` `RuntimeError` verir; `WriterMixin.post_to_memos` bunu loglayıp `None` döndürür. `"Unknown"` sahte kimlik olarak kullanılmaz.

### Project Structure Notes

- `memos_cli.py` repo kökünde top-level modül; `haber_kurator/modules/writer.py` onu `from memos_cli import ...` ile içe aktarır (`pythonpath = ["."]` ve Hermes plugin yüklemesi bu düzeni kullanır).
- `.env` dosyası repo kökündedir (`.env.example` ile örneklenir); testlerde gerçek `.env` yoktur, geçici dosya `tmp_path` ile oluşturulur ve `memos_cli.__file__` monkeypatch edilir.

### References

- [Source: docs/planning/epics.md#Story 1.1]
- [Source: docs/design/prds/prd-haber-kurator-2026-12-21/prd.md#FR-16, #FR-17, #FR-24]
- [Source: docs/design/architecture/architecture-haber-kurator-2026-12-21/ARCHITECTURE-SPINE.md#AD-7, #AD-8]
- [Source: docs/experiments/E-001.md]
- [Source: docs/experiments/E-003.md]
- [Source: docs/development/native/4-1-repair-test-suite-and-ci.md]

## Dev Agent Record

### Agent Model Used

### Debug Log References

### Completion Notes List

- Writer now calls the real Memos API and returns its memo ID. Environment loading is centralized and preserves process values.

### File List

- `memos_cli.py`
- `haber_kurator/modules/writer.py`
- `tests/test_memos_publish_bridge.py`
- `docs/development/native/1-1-memos-publish-bridge.md`
- `docs/development/stories/S-002.md`
- `docs/development/native/sprint-status.yaml`
### Change Log

- 2026-12-21: Story oluşturuldu ve Memos publish bridge onarımına başlandı.
- 2026-12-21: E-003 ile onaylı Memos bridge düzeltmesi uygulandı; 117 test geçti, code review tamamlandı ve QR-002 APPROVED.
