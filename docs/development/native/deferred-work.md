# Deferred Work

Work knowingly deferred from a review, a quick-dev run, or an autonomous dev
loop. The ledger is append-only and lives at
`{implementation_artifacts}/deferred-work.md` (default
`docs/development/native/deferred-work.md`).

- One entry per deferred item, numbered `DW-1`, `DW-2`, … — never renumber.
- `status: open` until closed, then `status: done <date>` (or `status: closed`
  when the outcome is "not fixing") — never delete an entry.
- Before appending, scan for the same issue (same location and substance). If it
  exists, add a `seen-again: <date> (<origin>)` line instead of a duplicate.
- Canonical format and severity vocabulary:
  `{metodoloji-root}/skills/code-review/references/deferred-work-format.md`.
- Writers: `code-review`, `quick-dev`, `dev-auto`. Triage/close: the maintainer.
- Mechanical half (validate / migrate / append / close):
  `python3 {metodoloji-root}/skills/code-review/scripts/deferred-work.py --check`
  (`--migrate --write` converts legacy sections, `--add` appends one entry,
  `--close --id DW-<n> --resolution "<outcome>"` closes one in place).
- Nothing blocks by default: the orient digest counts open entries, the audit
  parses the format, and the commit gate names open entries as an advisory.

The entry shape (replace the placeholder, do not leave it in the ledger):

```markdown
### DW-1: <one-line title>

origin: <workflow + artifact + date, e.g. "code review of S-011, 2026-11-03">
location: <file:line or component, or "n/a" for deferred goals>
severity: <critical | high | medium | low>
reason: <why this was deferred rather than done now, one or two sentences>
status: open
```

### DW-2: CI paketlenmiş plugin yüklemesini doğrulamıyor

origin: code review of 4-1-repair-test-suite-and-ci.md, 2026-12-21
location: uv.lock:203; pyproject.toml:24-29; .github/workflows/ci.yml
severity: medium
reason: Proje virtual=.; kök modüller setuptools paketine dahil değil. Paketleme tasarımı S-001 kapsamı dışında, önceden var olan durum.
status: open

### DW-3: Gelecek tarihli zaman damgaları _is_fresh'te koşulsuz taze sayılıyor

origin: code review of 2-1-date-and-freshness-normalization.md, 2026-12-24
location: haber_kurator/modules/fetcher.py:407
reason: Pre-existing davranış (eski kodla aynı); (now - dt) alt sınırı yok, gelecek tarih/feed saat hatası tazelik filtresini atlatıyor — S-006 kapsamı dışı.
status: open
