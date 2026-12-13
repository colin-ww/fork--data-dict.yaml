#!/usr/bin/env python3
"""Differential test of the expression evaluator against DuckDB.

For each assertion in datasets/<name>/asserts.txt (data-dict SQL spelling) it
compares two verdicts on the same parquet data:

  * the reference implementation: `data-dict validate-data --json`
  * the translation: `data-dict translate --target 'SQL(duckdb)'`, executed by
    the `duckdb` CLI as the count of rows where the predicate IS FALSE (CHECK
    semantics: null passes)

and prints every assertion where the two disagree, with the translation's own
fidelity notes. Divergences the notes already declare (NaN ordering, integer
modulus by zero, 128-bit sums) are expected; the interesting ones are those
without a note. Mixed-grain assertions (`x <= 2 * MIN(x)`) are not supported by
the harness: the aggregate sits in a WHERE clause.

    DD=target/debug/data-dict .claude/harness/diff-sql/diff_sql.py basic strings

Work files go in ./work (gitignored). Needs `duckdb` on PATH.
"""
import json, os, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).parent
DD = str(pathlib.Path(os.environ.get("DD", "target/debug/data-dict")).resolve())
COLS = """      - {name: id, type: number(id), constraints: [primary_key], examples: [1,2,3]}
      - {name: n, type: number(quantity), range: [-3, 9223372036854775807]}
      - {name: f, type: number(quantity), range: [-1, 3]}
      - {name: s, type: string, examples: [a, b]}
      - {name: d, type: date, range: [0001-01-01, 9999-12-31]}
      - {name: ts, type: datetime, time_zone: naive, range: [0001-01-01T00:00:00, 9999-12-31T23:59:59]}
      - {name: b, type: boolean}
      - {name: u, type: string, examples: [a, b]}
"""

def quote(a): return "'" + a.replace("'", "''") + "'"

def duck(cwd, sql):
    r = subprocess.run(["duckdb", "-json", "-c", sql], capture_output=True, text=True, cwd=cwd)
    out = r.stdout.strip()
    if r.returncode or not out:
        return "ERR", ((r.stderr or out).strip().splitlines() or [""])[-1][:160]
    return "OK", json.loads(out)

def run(name):
    work = HERE / "work" / name
    work.mkdir(parents=True, exist_ok=True)
    subprocess.run(["duckdb", "-c", (HERE / "datasets" / name / "mk.sql").read_text()], cwd=work, check=True, capture_output=True)
    asserts = [l.rstrip("\n") for l in open(HERE / "datasets" / name / "asserts.txt") if l.strip()]
    y = ('$version: "0.1.0"\n$learn_more: https://data-dict.tidyverse.org/\ntables:\n'
         '  - name: t\n    source: {parquet: data.parquet}\n    columns:\n' + COLS + "    constraints:\n")
    y += "".join(f"      - assert: {quote(a)}\n" for a in asserts)
    (work / "data-dict.yaml").write_text(y)
    sp = subprocess.run([DD, "validate-spec", "data-dict.yaml"], capture_output=True, text=True, cwd=work)
    if sp.returncode:
        print(sp.stdout, sp.stderr); return 1
    rep = json.loads(subprocess.run([DD, "validate-data", "--json", "data-dict.yaml"], capture_output=True, text=True, cwd=work).stdout)
    trans = json.loads(subprocess.run([DD, "translate", "--target", "SQL(duckdb)", "data-dict.yaml"], capture_output=True, text=True, cwd=work).stdout)
    steps = {s["assertion"]: s for s in rep["steps"] if s["code"] == "D07"}
    probs = {p["assertion"]: p for p in rep["problems"] if p.get("assertion")}
    bad = 0
    for t in trans:
        e, tr = t["expr"], t["translations"][0]
        code, notes = tr["code"], tr.get("notes", [])
        st, p = steps.get(e), probs.get(e)
        kind = p["code"] if p else "pass"
        k, v = duck(work, f"SELECT count(*) AS c FROM 'data.parquet' WHERE ({code}) IS FALSE")
        mode = "row"
        if k == "ERR":
            k, v = duck(work, f"SELECT (({code}) IS FALSE)::INT AS c FROM 'data.parquet' LIMIT 1")
            mode = "agg"
        if k == "ERR":
            print(f"[{name}] ENGINE-ERR {e!r}: {v}\n    sql: {code}"); bad += 1; continue
        theirs = v[0]["c"] or 0
        if kind in ("D08", "D09"):
            print(f"[{name}] {kind} (no verdict) {e!r}  duckdb={theirs}"); continue
        ours = (st.get("failed_row_count") if mode == "row" else int(kind != "pass")) or 0
        if ours != theirs:
            bad += 1
            print(f"[{name}] MISMATCH[{mode}] {e!r}: data-dict={ours} duckdb={theirs}\n    sql: {code}\n    notes: {notes or 'NONE'}")
    print(f"[{name}] {bad} mismatches of {len(trans)}")
    return bad

for n in (sys.argv[1:] or ["basic", "strings"]): run(n)
