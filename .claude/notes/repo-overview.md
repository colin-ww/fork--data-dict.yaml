# Repo overview

Written for a future Claude session; checked against the tree on 2026-12-13 (workspace version 0.0.3, spec 0.1.0). AGENTS.md has the rules; this has the map.

## What it is

`data-dict.yaml`: a YAML format for data dictionaries (tables, columns, types, constraints, relationships, glossary, named expressions) plus a Rust CLI, `data-dict`, that validates a dictionary at three levels, renders it, and translates its assertions to R, Python and SQL. Site: data-dict.tidyverse.org (Quarto, built from `site/`).

## Validation levels

Each level includes the ones below it. Codes are the interface; `site/dev-validation.md` is the only list of them.

| Level | Reads | Entry point | Codes |
|---|---|---|---|
| spec | the YAML only | `validate_spec.rs` | `S01`–`S36`, structural `S60`–`S69` (from the schema) |
| meta | + parquet footers | `validate_meta.rs` | `M01`–`M05` |
| data | + values | `validate_data.rs` | `D01`–`D09` |

## Data flow

1. `validate_spec::load` → `quarto_yaml::parse_file` → schema check against `schema.yaml` / `schema-field.yaml` (embedded) → structural problems (`Q-1-*` ids, mapped to `S6x`).
2. `lower.rs` turns the YAML tree into the typed model in `model.rs`, every value carrying its source span (`Spanned`).
3. `validate_spec.rs` runs the semantic `S` checks; expressions go through `expr_lex.rs` → `assert_expr.rs` (parse, type-check, IR in `assert_expr/ir.rs`).
4. `lib.rs::compare_dataset` is the shared prologue of meta and data levels: spec first, then per table read the parquet schema (`data-dict-parquet`), then `checks` per table and `cross` once (foreign keys).
5. Data level: footer-only checks first, one scan for what they could not settle (`ColumnCheck` trait, `VALUE_CHECKS`), uniqueness and foreign keys in `data-dict-parquet`, assertions in `eval.rs` (the reference implementation of the expression language).
6. Everything reports through `problem.rs` (`Problem`, `ProblemKind`, `ProblemSet`); `report.rs` turns a `ProblemSet` plus the registered `Steps` into the JSON report (`site/report.md`).

## Crates and directories

- `crates/data-dict/`: all logic. Notable files: `validate_spec.rs` (2.4k lines), `validate_data.rs`, `assert_expr.rs` + `assert_expr/ir.rs` (expression language), `eval.rs` (evaluator), `export.rs` (resolved JSON; markdown prose to HTML), `draft.rs` (starter dictionary from parquet), `translate.rs` + `emit/{r,python,duckdb,canonical}.rs` (writers) + `parse/{r,python}` (readers, with a round-trip property).
- `crates/data-dict-parquet/`: reads parquet via arrow. `metadata.rs` (what is comparable), `keys.rs` (hashable key forms), `uniqueness.rs`, `foreign_key.rs`, `profile.rs`/`describe.rs`/`sketch.rs` (profiles, histograms, distinct counts), `typed.rs` (typed column decode for the evaluator).
- `crates/data-dict-cli/`: thin `clap` wrapper (`main.rs`), HTML page assets (`render/{dict,report,shared}`: classic scripts + Preact globals, no bundler; order in `assets.rs`), live-reload server (`live.rs`), skills printed by `skill-read` / `skill-create` (`skills/*.md`).
- `crates/data-dict-lsp/`: language server (tower-lsp), behind the CLI's `lsp` feature; `editors/vscode/` is its client.
- `r/`: R package `datadict` (installs the released binary, shells out; `dd_validate_data()`).
- `tools/pypi/`: repacks release archives into PyPI wheels (`data-dict-yaml`).
- `site/`: spec (`spec.md`, embedded in the binary as `SPEC_MD`), validation reference (`dev-validation.md`), expression docs (`expressions.md`, `expression-execution.md`, `floating-point.md`), user pages, `examples/` (synced from other repos by `examples.R`; rendered pages are generated at publish time).
- Root: `schema.yaml`, `dist-workspace.toml` (cargo-dist; `release.yml` is generated, never hand-edit), `landing-page-plan.md` and `arrow-migration.md` (dated planning logs, not specs).

## Tests

- `crates/data-dict/tests/`: `validate_spec.rs` (inline YAML via `dict()`, plus fixtures in `fixtures/spec/`), `validate_meta.rs`, `validate_data.rs` (builds small parquet files with the low-level writer), `export.rs`, `report.rs`, `translate.rs`, `draft.rs`; snapshots in `tests/snapshots/` (insta; `#[cfg(unix)]` guarded).
- Every test that asserts a diagnostic also snapshots it (AGENTS.md).
- `data-dict-cli/tests/cli.rs`: end-to-end on the binary. `data-dict-parquet/tests/`: key comparability, profiles, typed decode.
- CI (`test-crates.yaml`) builds and tests on macOS, Windows and static musl Linux. No fmt, no clippy.

## Conventions worth knowing

- Diagnostics: `expected` (general rule, sentence case, full stop) + `message` (found, lowercase fragment, no full stop) + capitalised hints.
- Restricted columns: withheld in `validate_data.rs` (`is_restricted`, `restrict_assertion_values`, `value_rows`) and `export.rs` (`ExportProfile::restrict`). Anything that moves data values towards the user must gate on `display`.
- Parsers: this tool reads YAML 1.2 (`no` stays a string, `<<` merge keys are rejected); R's `yaml` package reads 1.1 (`no` → `FALSE`).
- Names may contain dots and spaces (backtick-quoted in expressions), so never split a column path on `.` without thinking; see PR #1.
- Expression semantics follow SQL `CHECK`: a row passes when the result is true or null. `NaN` comparisons are false (not null); integer overflow is `D09`, not a wrap.
