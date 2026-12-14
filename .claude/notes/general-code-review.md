# General code review: unsure and nice-to-have

Things I did not think clear-cut enough for a PR or issue. Each says how sure I am. Filed items are in [triage.md](triage.md).

## Behaviour worth a decision

- **Multi-document YAML**: a second `---` document is silently ignored. Probably should be an error (sure it is surprising; unsure it matters).
- **Merge keys `<<`** are rejected. Defensible for a spec, but say so in the spec if intended.
- **YAML 1.1 vs 1.2**: this parser reads 1.2 (`name: no` stays a string). R's `yaml` package reads 1.1 (`no` becomes `FALSE`), so anyone loading a dictionary in R sees different values (the Norway problem). Worth a line in the docs for the R package.
- **`draft` copies real values into `examples`** and marks nothing `display: restricted`. For PII data that publishes values by default. Suggest: `--no-examples` or a warning (feature, so spec first).
- **`draft` cannot infer nested types**; `describe` labels a LIST column "struct".
- **`1e400` as an `examples` value** is accepted (infinite after parse). Unsure whether it matters.
- **`UPPER`/`LOWER`**: Unicode semantics unspecified (related to #5).

## Numerics (reading only, not reproduced)

- FK `common_type`: int ↔ float via Float64 loses precision above 2^53, so distinct large integers could compare equal. Likewise f32 vs f64 could give false orphans. Needs a test with real parquet to confirm.
- `keys.rs`: UInt64 above `i64::MAX` vs Int64 may wrap in the hashable key form. Extreme edge.

## Export

- The export profile map is keyed by `path.join(".")`; a top-level column `a.b` could collide with field `b` of struct `a`. Only read, not reproduced. Same family as PR #1.
- `emptycols` / `tables: []` accepted (see #6).

## R package

- `dd_install()` prints the CLI version only on a fresh install; when it finds an existing binary, and in `dd_validate_data()`, nothing says which CLI version ran. Nice to have: a version line (or a check that the CLI is not older than the package).
- No mirror/URL override for `dd_install()`: matters on air-gapped machines (use a PyPI mirror and the `PATH` instead).
- `dd_install(version=)` is ignored if a binary already exists (silently returns the old one).

## Repo hygiene

- CI (`test-crates.yaml`) runs neither `cargo fmt --check` nor `clippy`. Main is fmt-clean; clippy has 3 `result_large_err` warnings (`translate.rs:154`, `validate_spec.rs:101`, `:115`). Cheap to add `fmt --check`.
- Upstream's `.claude/claude.md` is lowercase. Linux Claude Code may not load it; here it is renamed (`CLAUDE.md`).

## Not reviewed (or only skimmed)

- `crates/data-dict-lsp/` and `editors/vscode/`.
- `crates/data-dict-cli/render/*` JS beyond the XSS/embedding path (embedded JSON escapes `<`; raw HTML in prose is escaped).
- `parse/{r,python}` and `emit/{r,python}` round-trip properties (only exercised through DuckDB differential tests of `SQL(duckdb)`).
- Performance and memory (AGENTS.md has a benchmarking protocol; I ran none).
- Windows and macOS behaviour (the cloud sandbox is Linux; snapshots are `#[cfg(unix)]`).
- `site/examples/` (AGENTS.md: report, don't fix; nothing broke).
- Release workflow, `dist` config, wheel contents beyond the 22 unit tests.
