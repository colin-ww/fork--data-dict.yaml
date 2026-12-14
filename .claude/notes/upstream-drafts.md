# Upstream drafts (copy and paste)

Texts for `tidyverse/data-dict`, standalone (no fork references). Fork PR/issue numbers are only in the headings, to find the code: the branch is `claude/<topic>` in the fork. Each PR's diff is at `https://github.com/colin-ww/fork--data-dict.yaml/pull/N/files`.

Suggested AI disclosure line for each PR (add at the end, or drop if you prefer):

> This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.

Suggested send order: PRs first (small, tested), then issues (they need a maintainer decision and spec text). The fork's AGENTS.md says new features need spec text signed off by a human; none of these PRs changes the spec, and the issues propose, not implement.


---

## PR (fork #10)

**Title:** Make wheel entries regular files so pip keeps the exec bit

**Description:**

````markdown
## Problem

`pip install data-dict-yaml` leaves the `data-dict` binary non-executable (`-rw-r--r--`), so the command fails with "permission denied". `uv tool install` is fine (`pipx` untested).

`make_wheels.py` stores the script's zip mode as `0o755`. pip only keeps the exec bit when the mode also carries the regular-file type bits (`stat.S_ISREG(mode) and mode & 0o111`, in pip's `zip_item_is_executable`), so it drops it. uv only checks the permission bits.

## Repro

```bash
pip download data-dict-yaml==0.0.3 --no-deps
python3 -m venv v && v/bin/pip install --no-deps data_dict_yaml-*.whl
ls -l v/bin/data-dict          # -rw-r--r--   (pip 24.0)
uv venv u && uv pip install --python u/bin/python data_dict_yaml-*.whl
ls -l u/bin/data-dict          # -rwxr-xr-x
```

## Fix

Store `stat.S_IFREG | mode` (`0o100755` / `0o100644`) in `external_attr`. Checked by rewriting the 0.0.3 wheel's zip attributes the same way and installing it with pip 24.0: `-rwxr-xr-x`.

## Tests

`test_binary_is_executable` asserted the buggy `0o755`, so it passed. It now expects `S_IFREG | 0o755` (and `S_IFREG | 0o644` for the metadata). It fails without the fix. A new test also builds a wheel and installs it with pip (`--target`, offline, `--platform` so any host can install it) and checks the binary is executable; it fails without the fix too. `python3 -m unittest discover -s tools/pypi`: 23 tests pass.

Already-published wheels (0.0.1–0.0.3) keep the bug, so a new release is needed for pip users to benefit.

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## PR (fork #1)

**Title:** Withhold restricted values for a column whose name contains a dot

**Description:**

````markdown
## Problem

`display: restricted` promises that no value the data held ever appears in tool output (AGENTS.md, "Restricted columns"). `restrict_assertion_values` (`validate_data.rs`) breaks that promise for a restricted column whose **name contains a dot**.

An assertion's sampled values are keyed by the column path joined with `.` (`eval.rs`, `path.join(".")`). `restrict_assertion_values` recovered the column with `path.split('.').next()`, so a restricted column `a.b` was looked up as `a`, found not restricted, and its values were printed.

## Repro (before this change)

`t.parquet` has a string column `a.b` holding SSNs; the dictionary marks it `display: restricted` and asserts ``LENGTH(`a.b`) = 5``:

```
$ data-dict validate-data data-dict.yaml
error[D07]: An assertion must hold for every row.
  ...
17 |           - assert: LENGTH(`a.b`) = 5
   |                     ^^^^^^^^^^^^^^^^^ is false for 3 rows: 1, 2, 3 (a.b=123-45-6789)
```

The same values are in `--json` (`values`) and therefore in `render-report`. Quoted names are legal (`tests/fixtures/spec/quoted-names-ok.yaml`), and Parquet allows dots in column names.

## Fix

Match the path against whole column names: a path is restricted when it equals a restricted column's name, or starts with that name followed by `.` (a struct field path under it). Behaviour for names without dots is unchanged. When a dotted name is ambiguous (column `a.b` vs field `b` of struct `a`) this errs towards withholding.

## Tests

`assertion_values_withheld_for_restricted_column_with_dot_in_name` fails before the change (`p.q=-2` in the output) and passes after. `cargo test -p data-dict` and `cargo fmt --check` pass.

Not in this PR (judgement calls, see notes): a foreign key that references a restricted primary key but is not itself marked restricted still prints its orphan values (D05).

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## PR (fork #8)

**Title:** Restrict the profiles of fields under a restricted struct column

**Description:**

````markdown
## Problem

AGENTS.md: a `display: restricted` column's data values must never appear in tool output, and `ExportProfile::restrict()` strips `sample_values` / `common_values` / `range` / `histogram` for it ("the website renders through this export, so gating here covers it").

`build_column` (`export.rs`) only calls `restrict()` when **that column's own** `display` is `restricted`. A struct column's fields are columns in the export tree but can't carry `display` (the schema rejects it), so the fields of a restricted struct column were profiled and exported with all their values.

## Repro (before)

`addr` is a restricted `struct` with fields `zip`, `city`; data `{zip: 'CANARY-s1', ...}`:

```
$ data-dict export-data data-dict.yaml --pretty
... "name": "zip", ... "profile": { "sample_values": ["CANARY-s1"], "common_values": { "values": [{ "value": "CANARY-s1", "count": 1 }] } }
```

`render-spec` embeds the same export, so the values are also in the HTML page. Found with a canary scan (a restricted column seeded with marker values; every command's output grepped). The validation side already handles this: `values_outside_enum` takes the restriction from the root column of the path.

## Fix

A field's profile is restricted when its root column (`prefix.first()`) is. Counts (`distinct`, `missing`) are kept, like for a top-level restricted column.

## Tests

`export_data_restricts_profiles_of_fields_of_a_restricted_struct` fails before (`97201` in the output) and passes after. `cargo test -p data-dict` and `cargo fmt --check` pass.

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## PR (fork #2)

**Title:** Neutralise script-bearing link and image URLs in rendered prose

**Description:**

````markdown
## Problem

`markdown_html` (`export.rs`) renders every prose field (`description`, `details`, `todo`, glossary definitions) to HTML. Its doc comment promises that "dictionary text can't smuggle markup into a page that embeds the export", and raw HTML is indeed escaped. Link and image **destinations are not filtered**, so:

```yaml
description: "[click me](javascript:alert(document.domain))"
```

exports as `<a href="javascript:alert(document.domain)">click me</a>`. The page built by `render-spec` / `render-report` puts that HTML into the DOM with `innerHTML`, so the link is live. The same goes for `<javascript:...>` autolinks, entity-encoded schemes (`&#106;avascript:`), and `data:` URLs.

Why it matters: dictionaries are meant to be co-authored by agents and pulled from other repos (the site's `update-examples` workflow syncs example dictionaries from other repositories and publishes the rendered pages on data-dict.tidyverse.org). A click-to-run script in a description is a stored XSS in that setting. I checked the rest of the page: the embedded JSON island escapes `<` as `<`, and raw HTML is escaped, so this is the only hole I found.

## Fix

Destinations are checked after CommonMark has decoded entities. A link or image whose destination has a scheme other than `http`, `https` or `mailto` is pointed at `#`; the link text stays. Schemeless destinations (relative paths, `//host/..`, `#fragment`) and `:` inside a path or query are untouched (`safe_url`).

`site/export.md` says what the export does to prose, so it now mentions this too.

## Tests

`prose_links_cannot_carry_a_script` covers mixed-case, leading-whitespace, entity-encoded, autolink, image, `data:` and `vbscript:` forms, and checks that https/relative/fragment/mailto/`/a:b` links survive. It fails without the change. `cargo test -p data-dict`, `cargo fmt --check` pass.

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## PR (fork #3)

**Title:** Ignore a UTF-8 byte order mark and name the file in load errors

**Description:**

````markdown
## Problem

Two rough edges when loading a dictionary (`validate_spec.rs`, `load` / `load_str`):

1. **A UTF-8 byte order mark breaks the first key.** Notepad, Excel "CSV UTF-8" exports and some Windows editors prepend `U+FEFF`. The mark is invisible, so the error is baffling:

   ```
   error[Q-1-18]: An object may only contain the properties its schema defines.
    --> bom.yaml:1:1
   1 | $version: "0.1.0"
     | ^^^^^^^^ Unknown property '$version'
   ```

2. **Load failures don't say which file.** A missing path prints `No such file or directory (os error 2)`; an empty one `Parse error: No YAML document found`; invalid UTF-8 `stream did not contain valid UTF-8`. These are pre-flight problems with no span, so the message is all the user gets (AGENTS.md: a problem should carry enough context to see where it comes from). That matters most with a directory of dictionaries or the `--json` report.

## Fix

* `load_str` strips a leading BOM before parsing (the source map holds the stripped text, so spans stay consistent).
* I/O and parse messages are prefixed with the file name: `absent.yaml: No such file or directory (os error 2)`.

## Tests

`a_byte_order_mark_is_ignored` and `an_unreadable_document_names_the_file` (`tests/validate_spec.rs`); both fail without the change. The full `cargo test --workspace` passes, so no snapshot depended on the old wording; `cargo fmt --check` passes.

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## PR (fork #9)

**Title:** dd_install(): create the directory of a custom dest, and name it on failure

**Description:**

````markdown
## Problem

`dd_install(dest = )` (added in 366044c) breaks when `dest` is in a directory that doesn't exist yet:

```r
dd_install(dest = "~/tools/bin/data-dict")   # ~/tools/bin missing
#> Error: Failed to install the data-dict binary into ~/.cache/R/datadict
#> Warning: cannot create file '~/tools/bin/data-dict', reason 'No such file or directory'
```

* The code created `dd_dir()` (the default cache directory) rather than the directory of `dest`, so `file.copy()` fails after the download has succeeded.
* The error then names `dd_dir()`, not the place the install was going, which sends the user to the wrong directory.
* A side effect: the default cache directory is created even though nothing is installed there.

## Fix

`dir.create(dirname(dest), recursive = TRUE, showWarnings = FALSE)`, and the error names `dest`. No change for the default location (`dirname(dest)` is `dd_dir()` then).

## Test

A new test builds a fake release archive for this platform in a temp dir, points `base_url` at it with `local_mocked_bindings()` (so it needs no network, unlike the existing download test), and installs to a nested, missing `dest`. It fails before the change and passes after; the whole R suite passes against a local build (`DATA_DICT=target/debug/data-dict`). Skipped on Windows, where the release is a zip. I couldn't run `air` here, so long lines are wrapped by hand to 80 columns.

Not changed: with a binary already at `dest`, `dd_install(version = "x")` returns early without looking at `version`, so asking for a different version silently keeps the old one (`force = TRUE` works around it). Left as is, as it may be intended.

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## PR (fork #12)

**Title:** Describe the R package and how to get the CLI in the README

**Description:**

````markdown
## Problem

`r/README.md` is still the usethis template: it says to `install.packages("testthat")` and `pak::pak("r-lib/testthat")`, and never says what the package is for or that it needs the `data-dict` binary.

## Fix

- Say what the package is: a thin wrapper that runs the `data-dict` CLI and returns its HTML report.
- Correct the install commands (`datadict` is on CRAN; development version from `tidyverse/data-dict/r`).
- Explain how the binary is found: `dd_install()`, an existing copy on the `PATH` (e.g. from `uv tool install data-dict-yaml`), or the `DATA_DICT` environment variable.

Docs only. The README is not built from an `.Rmd`, so there is nothing to regenerate.

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## PR (fork #4)

**Title:** Fix broken doc anchors and stale references to site/validation.md

**Description:**

````markdown
## What

Documentation-only fixes found while checking the docs against the implementation. No behaviour change; the only code touched is comments and one test comment.

**Broken anchors** (checked by rendering `spec.md` and `validate.md` with Quarto and reading the generated ids):

| Where | Link | Fix |
|---|---|---|
| `spec.md` ×4 (lines 12, 32, 112, 343) | `#name-label-description--details` | the id is `name-label-description-details` (one hyphen) |
| `spec.md:304` | `validate.md#what-data-validation-checks` | no such heading; the constraint rules are under `validate.md#named-constraints` |
| `spec.md:336`, `validate.md:55` | `#table-constraints` / `spec.md#table-constraints` | no such heading; table constraints are under `#assertions` (as `spec.md:36` already links) |

**Stale file name.** The validation reference was renamed `site/dev-validation.md`, but code comments (`lib.rs`, `validate_{spec,meta,data}.rs`, `data-dict-parquet/src/{keys,foreign_key,typed,metadata}.rs`) and two test comments still point at `site/validation.md`, which doesn't exist. AGENTS.md calls `dev-validation.md` the single source of truth for check codes, so a dangling pointer is a trap for the next reader. (`arrow-migration.md` is a dated log and left alone.)

**AGENTS.md**
* "three crates" → four (`data-dict-lsp` is a workspace member behind the CLI's `lsp` feature).
* The CLI is described as `validate-*` "plus `types parquet`"; there is no `types` command. Listed what the CLI actually has.
* Fixtures are said to live in `tests/fixtures/{valid,invalid,spec}/`; only `spec/` exists (same fix in the `validate_spec.rs` header).

## Note on the "spec needs sign-off" rule

`spec.md` is touched only to repair link targets; no wording of the specification changes.

## Checks

`cargo fmt --check`, `cargo test --workspace` pass. A script over `site/*.md` finds no remaining broken internal links other than `examples/rendered/*.html`, which are generated at publish time.

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## Issue (fork #5)

**Title:** SIMILAR TO / COLUMNS regex: Perl classes are Unicode here but ASCII in RE2 (spec says RE2, exact)

**Body:**

````markdown
## Summary

`expressions.md` and `expression-execution.md` say `SIMILAR TO` and `COLUMNS('<regex>')` take **RE2** patterns "which the reference implementation matches exactly", and that DuckDB and polars are therefore exact. The implementation uses Rust's `regex` crate (`eval.rs`, `assert_expr.rs`, `assert_expr/ir.rs`), which differs from RE2 in ways that change verdicts:

1. **Perl classes are Unicode-aware.** In RE2 `\w`, `\d`, `\s`, `\b` are ASCII-only. In the `regex` crate they are Unicode unless disabled.
2. **Syntax accepted by one and not the other.** `\Q...\E` and `\C` are valid RE2 but rejected here (S21); class intersection `[\w&&[^_]]` is accepted here but is not RE2.

## Repro

`d.parquet` has a string column `s` with rows `1:'ü'`, `2:'٣'` (Arabic-indic three), `3:'a b'` with a no-break space, `4:'x'`.

```yaml
constraints:
  - assert: s SIMILAR TO '\w'
  - assert: s SIMILAR TO '\d'
  - assert: s SIMILAR TO 'a\sb'
```

`data-dict validate-data` reports (rows that violate): `\w`: row 3 only; `\d`: rows 1, 3, 4; `\s`: rows 1, 2, 4.

DuckDB (RE2) on the same data, `regexp_full_match(s, ...)`: `\w` matches only `x`; `\d` matches nothing; `a\sb` matches nothing. So the translated `SQL(duckdb)` code disagrees with the reference implementation on `ü`, `٣` and the NBSP, and the fidelity table for `SIMILAR TO` carries no note about it. (I found this with a differential run of every assertion in a table through `validate-data` and through `translate --target 'SQL(duckdb)'` executed in DuckDB: 98 assertions, the only unexplained divergences were this and `UPPER` below.)

Polars also uses the Rust `regex` crate, so it agrees with data-dict here and not with RE2; the claim in `expression-execution.md` ("So do polars and DuckDB, which are therefore exact") is wrong for one of the two.

## Options (needs a decision, so no PR)

* **Make the implementation RE2-compatible for the Perl classes**: rewrite `\w \d \s \b` (and negations) to their ASCII forms before compiling, e.g. `[0-9A-Za-z_]`, `[0-9]`, `[\t\n\f\r ]`, `(?-u:\b)`. Needs a small tokenizer to handle classes (`[\w-]`) and escapes (`\\w`). `\Q..\E` could be handled the same way.
* **Or change the spec** to say "the Rust `regex` crate's syntax with Unicode classes", and add a note for the `SQL(duckdb)` target (and fix the polars claim).

Per AGENTS.md the spec wording needs sign-off either way.

Related, smaller: `UPPER('Straße')` is `STRASSE` here (Rust full case mapping) but `STRAẞE` in DuckDB; `expressions.md` says "each character mapped to lower or upper case", which doesn't say which. Same for `LOWER('İ')`.
````

---

## Issue (fork #6)

**Title:** `columns: []` validates, but S63 documents "a table with no columns" as an error

**Body:**

````markdown
## Summary

`columns: []` validates cleanly, but `dev-validation.md` lists "a table with no columns" as the example of S63 (*Empty mapping*), and `spec.md` marks `columns` as required.

## Repro

```yaml
$version: "0.1.0"
$learn_more: https://data-dict.tidyverse.org/
tables:
  - name: t
    columns: []
```

`data-dict validate-spec` → `ok`. For comparison `source: {}` gives S63-style "Object has 0 properties, less than minimum 1" (the schema's `minProperties: 1`), and `columns:` (null) is rejected as "Expected array, got null".

## Why it's a question, not a PR

Either the docs are wrong (S63 is about mappings, and the example should be `source: {}`), or the schema should require `minItems: 1` on `columns` (spec change, needs sign-off). A table with no columns can't describe anything and `validate-meta` would flag every column in the data as undocumented (M03), so rejecting it early seems right; I'd lean to adding `minItems: 1` (if the quarto-yaml-validation dialect supports it) and a fixture. Zero tables (`tables: []`) is also accepted; same question, probably fine to allow.
````

---

## Issue (fork #7)

**Title:** D05 prints foreign-key values that reference a restricted primary key

**Body:**

````markdown
## Summary

`display: restricted` on a primary key does not protect the foreign-key values that reference it. D05 prints orphan values from the *child* column, and only that column's own `display` is consulted (`foreign_key_not_found`, `validate_data.rs`).

## Repro

`person.ssn` is a restricted primary key; `claim.ssn` is a foreign key to it, not marked restricted:

```yaml
tables:
  - name: person
    source: {parquet: person.parquet}
    columns:
      - {name: ssn, type: string, display: restricted, constraints: [primary_key], examples: ["000-00-0000"]}
  - name: claim
    source: {parquet: claim.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: ssn, type: string, constraints: [foreign_key], examples: ["000-00-0000"]}
relationships:
  - join: claim.ssn = person.ssn
    cardinality: many-to-one
```

```
error[D05]: ... has 2 values not found in `person.ssn` (`999-99-9999`, `888-88-8888`; rows: 2, 3)
```

Those are values of the restricted domain, printed to the terminal, the `--json` report and `render-report`.

## Options

* Treat a foreign key as restricted when the primary key it references is (resolve through the relationship, as `resolve_foreign_key` already does), and report `redacted` as for any withheld column.
* Or leave it as the author's responsibility (mark both columns) and say so in `spec.md#display`; a validator warning when an FK and its PK disagree would also work.

AGENTS.md's rule ("no value the data held may ever appear in tool output") reads as favouring the first, but it extends `display` semantics beyond the column it is written on, so I left it as an issue.
````

---

## PR (fork #13)

**Title:** Check formatting in CI

**Description:**

````markdown
## Problem

CI builds and tests but never checks formatting, so unformatted code can reach `main`. `main` is currently clean under `cargo fmt --all --check`, so the check would pass today and keep it that way.

## Change

A `fmt` job in `test-crates.yaml` that runs `cargo fmt --all --check` on `ubuntu-latest` with the stable toolchain's `rustfmt`. It needs no build, so it finishes in seconds.

Not included: `cargo clippy`. `main` has three `result_large_err` warnings (`translate.rs`, two in `validate_spec.rs`), so a `-D warnings` job would fail until those are fixed or explicitly allowed. That is a design choice (box the error, or allow the lint) left to the maintainers.

This change was prepared with Claude Code (AI assistance). I reproduced the problem and ran the tests described above.
````

---

## Issue (fork #15)

**Title:** Route every restricted-column decision through one helper, and test it with canary values

**Body:**

````markdown
## Problem

`display: restricted` promises that no data-derived value reaches tool output. Whether a column is restricted is decided separately at 11 call sites (`is_restricted` / `restrict()` in `validate_data.rs` and `export.rs`), each starting from a column name or path. Three leaks found so far came from that duplication, not from the rule itself:

- a restricted column whose name contains a `.` (assertion values were keyed by the joined path and split on the first `.`);
- fields of a restricted struct column (the profile was restricted for the root column only);
- a foreign key that references a restricted primary key (the child column isn't marked, so its orphan values and profile print).

Related earlier work: #218 (enforce `display: restricted` in export, validate-data and render) and #264.

## Suggestion

- One type or function answers "is this path restricted?" (root column and every nested path, resolved once per table), and every output path (diagnostic values, JSON report, export profiles, render) asks it. New outputs then can't forget to.
- A regression test that plants marker values (for example `CANARY-…`) in restricted columns only, runs `validate-data`, `render-report`, `export-data` and `render-spec`, and fails if any marker appears in any output. I have such a script (Python plus the DuckDB CLI); it could become a Rust integration test using the existing parquet writer in the tests.

I haven't started on the refactor, since it touches the core invariant. Happy to open a PR if you want one.
````

---

## Issue (fork #16)

**Title:** Show the project's maturity (lifecycle badge) in the READMEs

**Body:**

````markdown
## Suggestion

Say how early the project is where people first land. Today the "Early preview" pill is on the site's index page and PyPI marks the package Alpha, but the README, the R package README and `DESCRIPTION` don't.

R convention is a lifecycle badge ([stages](https://lifecycle.r-lib.org/articles/stages.html)): `usethis::use_lifecycle_badge("experimental")` adds it to a README. The stage itself is a maintainers' call, so this is an issue, not a PR.

Also worth aligning: the CLI is 0.0.3, the R package 0.1.0, the spec 0.1.0.
````
