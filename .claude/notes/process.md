# Process log

Session 2026-12-13, cloud sandbox (Linux), on `main` @ 2c3a081.

## Baseline

| Check | Result |
|---|---|
| `cargo build --workspace --all-targets` | ok (~65 s cold) |
| `cargo test --workspace` | all pass |
| `cargo fmt --all --check` | clean |
| `cargo clippy --workspace --all-targets` | 3 `result_large_err` warnings |
| `python3 -m unittest discover -s tools/pypi` | 22 ok |
| R package tests (`DATA_DICT` = local build) | all pass |

The `data-dict` on `PATH` was an old PyPI build (0.0.3) without `render-report`; the first R run failed on that until `DATA_DICT` was set.

## Method

1. Read AGENTS.md, `dev-validation.md`, spec, and the invariants (restricted columns, spec/impl sync).
2. Read the code for the invariants and their edges: `validate_data.rs`, `export.rs`, `problem.rs`, `report.rs`, `lib.rs`, `keys.rs`, the CLI renderers.
3. For each suspicion, reproduce on the built binary or with a failing test before filing. Anything I could not reproduce went to general-code-review.md.
4. Fix branches: one concern each off `main`, regression test first (confirmed failing without the fix), `cargo fmt`, relevant tests. Then all six merged on a throwaway branch: `cargo test --workspace` and fmt pass.

## Harness runs (`.claude/harness/`)

- `restricted-canary/run.py`: seeds restricted columns with `CANARY-*` values and scans text and JSON output of `validate-data`, `render-report`, `export-data`, `render-spec`. On `main` it found three leaks: dotted column name in an assertion (fixed by PR #1), struct field profile (PR #8), restricted FK parent (issue #7, listed in `KNOWN`). Each fix branch was checked against its own scenario (clean after the fix); the canary was not re-run on the merged branch.
- `diff-sql/diff_sql.py`: each assertion through `validate-data` and through `translate --target 'SQL(duckdb)'` in DuckDB. `basic`: 87 assertions, 9 mismatches; `strings`: 98 assertions, 3 mismatches. Explained mismatches: DuckDB NaN ordering, integer modulus by zero, 128-bit sums (all noted in `floating-point.md`/`expression-execution.md`); `UPPER('Straße')` and `\w+` are real divergences (issue #5); `MIN(ts) = d` is a harness limitation (mixed grain); D09 overflow cases are documented.
- `linkcheck.py`: internal links and anchors in `site/*.md`. Its slug approximation can be wrong, so each hit was confirmed with a Quarto render (PR #4). Remaining reports are generated `examples/rendered/*.html` links.
- `cli-probes.sh`: malformed YAML, empty files, 0-row, all-null and nested parquet through `draft`, `describe`, `validate-*`. No crashes; prints output, asserts nothing.

## Ruled out

- Embedded JSON in rendered pages (`<` escaped as `<`); raw HTML in prose is escaped (only link schemes were a problem, PR #2).
- Crashes on 0-row, all-null and nested parquet.
- `name: no` read as boolean (it is a string here).
- "S01/S25 untested": wrong, they are covered via fixtures and snapshots.

## Not done

See the last section of [general-code-review.md](general-code-review.md).

## Re-running

```bash
cargo build --workspace --all-targets
python3 .claude/harness/restricted-canary/run.py        # expects only the KNOWN leak
python3 .claude/harness/diff-sql/diff_sql.py            # needs the duckdb CLI
python3 .claude/harness/linkcheck.py
bash .claude/harness/cli-probes.sh
```

## Follow-up (same day)

- Checked the user's dotfiles setup script (colin-ww/dotfiles, read only): it chmods PyPI-installed binaries because pip drops the exec bit of `data-dict-yaml` 0.0.3. Reproduced (pip 24.0: `-rw-r--r--`; uv: `-rwxr-xr-x`), fixed in PR #10. `pipx` not tested (uses pip, so probably affected).
- `dd_install()` on main downloads, checksums and runs the real 0.0.3 binary on Linux x86-64 (not tested on macOS/Windows/ARM).
- Upstream history: 50 commits, 2026-08-10 to 2026-11-26, mostly two Posit authors; 4 carry a Claude co-author trailer.
- Fork Actions: first workflows ran 2026-12-14 on PR #13 (no run existed for earlier branches; Actions were evidently off or the pushes predated enabling). `Publish to PyPI` fired on `workflow_run` in the fork and was skipped.
- Built a wheel with the fixed `make_wheels.py` from the real 0.0.3 binary; plain pip installs it executable and `validate-spec` runs.
- `pak::pak("tidyverse/data-dict/r")` and the fork equivalent fail in the sandbox with GitHub 403 (API access); `remotes::install_git(..., subdir = \"r\", ref = \"claude/fix-r-readme\")` works.
- Upstream has no CONTRIBUTING, SECURITY, or issue/PR templates in the repo. Upstream issue search found related #264 (closed) and PR #218 (closed).
