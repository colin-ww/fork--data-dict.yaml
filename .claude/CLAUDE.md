@../AGENTS.md

# Working in this fork (`colin-ww/fork--data-dict.yaml`)

This file lives on the `0-claude` branch, which Claude owns. Read it, then `notes/README.md`.

## Rules for this fork

- **Upstream is `tidyverse/data-dict`. Never open issues, PRs or comments there.** Everything goes to this fork: issues here, PRs with base `main` here. The owner reviews, then copies text over to upstream by hand, so write PR/issue bodies that stand alone (problem, repro, fix, tests) and don't lean on fork-only context.
- **`0-claude` is Claude's branch: commit and push directly, no PR.** It holds only `.claude/` (notes, harness, this file). Fixes live on their own branches off `main`, one PR per concern (`claude/fix-<topic>`), never on `0-claude`.
- Put test helpers and harnesses in `.claude/harness/` unless they belong in a fix's own PR branch (a regression test always does).
- Clear defect → PR (or issue if it needs a decision, or the spec has to change). Unsure or "nice to have" → `notes/general-code-review.md`. Every issue and PR is listed, with its category and order, in `notes/triage.md`.
- Keep `notes/process.md` current: what was checked, how, and what was not.
- The rules in AGENTS.md hold here: new features need spec text approved by a human *before* any implementation; spec and implementation must not drift; restricted column values must never reach output; comments explain why only; sentence-case headings; don't touch `site/examples/` (report breakage instead).
- Don't add features or change defaults nobody asked for: propose them in the notes or an issue.

## Working with the owner

- Terse and direct, bullets and headings. Friendly colleagues, not boss and assistant: challenge ideas, say when something is a bad idea, propose alternatives.
- Tappable multiple-choice questions are welcome for real decisions. Don't ask what a sensible default answers.
- R code (harness, `r/` package): tidyverse, native pipe `|>`, DRY, short pipe chains. Rust and Python follow the repo's own style.
- No person-level data in the repo, ever; harness data is synthetic.

## This file's name

Upstream ships `.claude/claude.md` (lowercase, containing only `@../AGENTS.md`). It is renamed here to `CLAUDE.md` so Claude Code on Linux loads it; on macOS/Windows the two names are the same file, so don't add both.

## Commands (from the repo root)

```bash
cargo build --workspace --all-targets      # ~65 s cold
cargo test --workspace                     # all green on main as of 2026-12-13
cargo fmt --all --check                    # clean on main; CI does NOT run it
cargo clippy --workspace --all-targets     # 3 result_large_err warnings on main; CI does NOT run it
cargo insta review                         # snapshots (needs cargo-insta)
python3 -m unittest discover -s tools/pypi # wheel packer, 22 tests
DATA_DICT=$PWD/target/debug/data-dict Rscript -e 'testthat::test_local("r")'   # R package
```

- `data-dict` on `PATH` may be an older PyPI build without `render-report`; always point `DD` / `DATA_DICT` at `target/debug/data-dict`.
- `duckdb`, `quarto`, `pandoc` are installed in the cloud sandbox; `air` (R formatter) is not.
- Only `gh api` REST works for GitHub (no `gh pr`/`gh issue`). Create PRs with `gh api -X POST repos/colin-ww/fork--data-dict.yaml/pulls -f title=… -f head=… -f base=main -F body=@file`.
- `git add -A` on a fix branch can sweep up `.claude/harness/*/work` leftovers; stage explicit paths.

## Harness (`.claude/harness/`)

- `restricted-canary/run.py`: seeds restricted columns with marker values and greps every output path for them. Run it after any change touching `display`, profiles, diagnostics or export.
- `diff-sql/diff_sql.py`: runs each assertion through `validate-data` and through the `SQL(duckdb)` translation in DuckDB and prints disagreements. Run it after touching the evaluator or the DuckDB emitter.
- `linkcheck.py`: internal links/anchors in `site/*.md`.
- `cli-probes.sh`: malformed and edge-case inputs thrown at the CLI.

## Pointers

- `notes/repo-overview.md`: what each part of the repo does and where to look.
- `notes/triage.md`: issues, PRs, categories, suggested order.
- `notes/general-code-review.md`: the unsure and nice-to-have list, plus what was not reviewed.
- `notes/process.md`: what was done and how.
