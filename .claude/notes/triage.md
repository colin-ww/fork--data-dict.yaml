# Triage

Base: `main` at 2c3a081. Repo: https://github.com/colin-ww/fork--data-dict.yaml. All PRs target fork `main`, are independent, and merge cleanly together (checked on a throwaway branch: `cargo test --workspace` and `cargo fmt --check` pass).

## Suggested order

1. **A. Privacy** (the restricted-column invariant is the repo's strongest promise): PR #1, PR #8, PR #2, then decide issue #7.
2. **B. Spec/implementation drift** (needs a human decision on the spec): issues #5, #6.
3. **C. Robustness**: PR #10 (wheel exec bit; most user-visible), PR #3, PR #9.
4. **D. Docs**: PR #4, PR #12.

## A. Privacy and security

| # | Kind | What | Status |
|---|---|---|---|
| [#1](https://github.com/colin-ww/fork--data-dict.yaml/pull/1) | PR `claude/fix-restricted-dotted-column` | A restricted column named `a.b` leaked in D07 samples, `--json` and `render-report`: `restrict_assertion_values` split the path on the first `.`. Regression test fails before, passes after. | open |
| [#8](https://github.com/colin-ww/fork--data-dict.yaml/pull/8) | PR `claude/fix-restricted-struct-field-profiles` | Fields of a restricted struct column kept `sample_values`/`common_values` in `export-data` and `render-spec`. Now restricted via the root column. | open |
| [#2](https://github.com/colin-ww/fork--data-dict.yaml/pull/2) | PR `claude/fix-unsafe-link-urls` | Prose markdown `[x](javascript:…)` and images became live `href`/`src` in rendered HTML. Unsafe schemes now map to `#`; `site/export.md` updated. | open |
| [#7](https://github.com/colin-ww/fork--data-dict.yaml/issues/7) | issue | D05 prints foreign-key values that reference a restricted primary key; `export-data` / `render-spec` also show the unmarked child column's profile values. Needs a decision (propagate restriction? withhold?) and spec text. | open |

| [#15](https://github.com/colin-ww/fork--data-dict.yaml/issues/15) | issue | Design suggestion: one helper for "is this restricted?" (11 call sites today) plus a canary integration test (the harness idea in Rust). Upstream #218 and #264 are related. |

## B. Spec and implementation drift

| # | Kind | What |
|---|---|---|
| [#5](https://github.com/colin-ww/fork--data-dict.yaml/issues/5) | issue | The spec promises RE2 and "exact" regex results; the implementation uses Rust's `regex` with Unicode `\w \d \s \b`, rejects `\Q..\E`, accepts class intersection. `expression-execution.md` claims polars is exact (it uses Rust regex too). `UPPER('Straße')` also differs from DuckDB. Options in the issue; needs sign-off. |
| [#6](https://github.com/colin-ww/fork--data-dict.yaml/issues/6) | issue | `columns: []` validates, but `dev-validation.md` S63 names "a table with no columns" as an example. `tables: []` is also accepted. Leaning `minItems: 1`. |

## C. Robustness

| # | Kind | What |
|---|---|---|
| [#3](https://github.com/colin-ww/fork--data-dict.yaml/pull/3) | PR `claude/fix-load-bom-and-errors` | A UTF-8 BOM broke parsing; I/O and parse errors from `load`/`load_str` did not name the file. |
| [#10](https://github.com/colin-ww/fork--data-dict.yaml/pull/10) | PR `claude/fix-wheel-exec-bit` | `pip install data-dict-yaml` leaves the binary non-executable: `make_wheels.py` stores mode `0o755` without the regular-file bit, which pip requires (uv doesn't). The unit test pinned the buggy value. Found via the user's dotfiles `setup.sh`, which chmods as a workaround; reproduced with pip 24.0 vs uv. Needs a new release to help pip users. |
| [#9](https://github.com/colin-ww/fork--data-dict.yaml/pull/9) | PR `claude/fix-dd-install-dest` | R `dd_install(dest=)` failed when the destination's parent did not exist, and blamed the default cache dir. Creates the parent; error names `dest`. |

## F. Project hygiene

| # | Kind | What |
|---|---|---|
| [#16](https://github.com/colin-ww/fork--data-dict.yaml/issues/16) | issue | Lifecycle badge / maturity wording in READMEs; align CLI 0.0.3, R 0.1.0, spec 0.1.0. |

## E. CI

| # | Kind | What |
|---|---|---|
| [#13](https://github.com/colin-ww/fork--data-dict.yaml/pull/13) | PR `claude/ci-fmt-check` | CI never ran `cargo fmt --check`. Adds a `fmt` job; main is clean. Clippy left out: 3 `result_large_err` warnings need a maintainer decision (box the error or allow the lint). |

## D. Docs

| # | Kind | What |
|---|---|---|
| [#12](https://github.com/colin-ww/fork--data-dict.yaml/pull/12) | PR `claude/fix-r-readme` | `r/README.md` was the usethis template (`install.packages("testthat")`) and never said what the package is or that the CLI is separate. `datadict` is on CRAN. Replaces issue #11 (closed). |
| [#4](https://github.com/colin-ww/fork--data-dict.yaml/pull/4) | PR `claude/fix-doc-drift` | Broken anchors in `spec.md`/`validate.md` (verified by a Quarto render); `site/validation.md` renamed to `dev-validation.md` in comments and one test; AGENTS.md lists four crates and no longer mentions a nonexistent `types parquet`; fixtures path. Comments and docs only. |

## Not filed (see general-code-review.md)

Unsure or nice-to-have: multi-document YAML, merge keys, R `yaml` 1.1 vs 1.2, CI without fmt/clippy, `draft` copying values into `examples`, and the rest of that list.
