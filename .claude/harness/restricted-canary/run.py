#!/usr/bin/env python3
"""Seed `display: restricted` columns with canary values, run every output path
of the CLI, and report any canary that shows up.

AGENTS.md: "no value the data held may ever appear in tool output". Each
scenario puts `CANARY-*` strings in restricted columns only (other columns hold
`plain-*`), then greps the text and JSON from validate-data, render-report,
export-data and render-spec.

    DD=target/debug/data-dict .claude/harness/restricted-canary/run.py [scenario...]

Needs the `duckdb` CLI (to write parquet). Work files go in ./work next to this
script (gitignored). Exit status is the number of unexpected leaks; scenarios in
KNOWN are expected to leak and are reported separately.
"""
import json, os, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).parent
DD = os.environ.get("DD", "target/debug/data-dict")
WORK = HERE / "work"
HDR = '$version: "0.1.0"\n$learn_more: https://data-dict.tidyverse.org/\n'

# scenario -> (duckdb SQL writing the parquet files, tables yaml, why it may leak)
S = {}
KNOWN = {
    "fk-parent-restricted": "issue #7: FK to a restricted PK prints the child's orphan values",
}

S["unique-dup"] = ("""
COPY (SELECT * FROM (VALUES (1,'CANARY-u1'),(2,'CANARY-u1'),(3,'CANARY-u2')) t(id,secret)) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: secret, type: string, display: restricted, constraints: [unique], examples: [fake]}
""")
S["pk-composite-dup"] = ("""
COPY (SELECT * FROM (VALUES ('CANARY-a','plain-1'),('CANARY-a','plain-1'),('CANARY-b','plain-2')) t(k1,k2)) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: k1, type: string, display: restricted, constraints: [primary_key], examples: [fake]}
      - {name: k2, type: string, constraints: [primary_key], examples: [plain]}
""")
S["enum-outside"] = ("""
COPY (SELECT * FROM (VALUES (1,'CANARY-e1'),(2,'ok')) t(id,e)) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: e, type: enum, values: [ok], display: restricted}
""")
S["fk-child-restricted"] = ("""
COPY (SELECT * FROM (VALUES ('plain-1'),('plain-2')) t(k)) TO 'p.parquet';
COPY (SELECT * FROM (VALUES (1,'plain-1'),(2,'CANARY-f1')) t(id,k)) TO 'c.parquet';""", """
tables:
  - name: p
    source: {parquet: p.parquet}
    columns:
      - {name: k, type: string, constraints: [primary_key], examples: [plain]}
  - name: c
    source: {parquet: c.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: k, type: string, display: restricted, constraints: [foreign_key], examples: [fake]}
relationships:
  - {join: c.k = p.k, cardinality: many-to-one}
""")
S["fk-parent-restricted"] = ("""
COPY (SELECT * FROM (VALUES ('CANARY-p1'),('CANARY-p2')) t(k)) TO 'p.parquet';
COPY (SELECT * FROM (VALUES (1,'CANARY-p1'),(2,'CANARY-orphan')) t(id,k)) TO 'c.parquet';""", """
tables:
  - name: p
    source: {parquet: p.parquet}
    columns:
      - {name: k, type: string, display: restricted, constraints: [primary_key], examples: [fake]}
  - name: c
    source: {parquet: c.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: k, type: string, constraints: [foreign_key], examples: [fake]}
relationships:
  - {join: c.k = p.k, cardinality: many-to-one}
""")
S["assert-single"] = ("""
COPY (SELECT * FROM (VALUES (1,'CANARY-x1'),(2,'short')) t(id,secret)) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: secret, type: string, display: restricted, examples: [fake]}
    constraints:
      - assert: LENGTH(secret) < 6
""")
S["assert-two-columns"] = ("""
COPY (SELECT * FROM (VALUES (1,'CANARY-x1','plain-1'),(2,'ok','plain-2')) t(id,secret,other)) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: secret, type: string, display: restricted, examples: [fake]}
      - {name: other, type: string, examples: [plain]}
    constraints:
      - assert: LENGTH(secret) < 6 AND other IS NOT NULL
""")
S["assert-dotted-name"] = ("""
COPY (SELECT 1 AS id, 'CANARY-d1' AS "a.b", 'plain-x' AS a) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: a.b, type: string, display: restricted, examples: [fake]}
      - {name: a, type: string, examples: [plain]}
    constraints:
      - assert: LENGTH(`a.b`) < 3
""")
S["assert-struct-field"] = ("""
COPY (SELECT 1 AS id, {'zip': 'CANARY-s1', 'city': 'plain-c'} AS addr) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - name: addr
        type: struct
        display: restricted
        fields:
          - {name: zip, type: string, examples: [fake]}
          - {name: city, type: string, examples: [fake]}
    constraints:
      - assert: LENGTH(addr.zip) < 3
""")
S["assert-via-definition"] = ("""
COPY (SELECT * FROM (VALUES (1,'CANARY-x1'),(2,'s')) t(id,secret)) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: secret, type: string, display: restricted, examples: [fake]}
    definitions:
      - {name: n, expr: LENGTH(secret)}
    constraints:
      - assert: n < 3
""")
S["failed-rows-page"] = ("""
COPY (SELECT * FROM (VALUES (1,'CANARY-r1','plain-1'),(2,'CANARY-r2','plain-1'),(3,'ok','plain-3')) t(id,secret,grp)) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: secret, type: string, display: restricted, examples: [fake]}
      - {name: grp, type: string, constraints: [unique], examples: [plain]}
""")
S["profile-and-render"] = ("""
COPY (SELECT * FROM (VALUES (1,'CANARY-q1',10),(2,'CANARY-q2',20),(3,'CANARY-q2',30)) t(id,secret,n)) TO 't.parquet';""", """
tables:
  - name: t
    source: {parquet: t.parquet}
    columns:
      - {name: id, type: number(id), constraints: [primary_key], examples: [1]}
      - {name: secret, type: string, display: restricted, examples: [fake]}
      - {name: n, type: number(quantity), range: [10, 30]}
""")

COMMANDS = [
    ("validate-data", ["validate-data", "data-dict.yaml"]),
    ("validate-data-json", ["validate-data", "--json", "data-dict.yaml"]),
    ("render-report", ["render-report", "data-dict.yaml", "-o", "report.html"]),
    ("export-data", ["export-data", "data-dict.yaml"]),
    ("render-spec", ["render-spec", "data-dict.yaml", "-o", "spec.html"]),
]

def run(name):
    d = WORK / name
    shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    sql, tables, = S[name]
    subprocess.run(["duckdb", "-c", sql], cwd=d, check=True, capture_output=True)
    (d / "data-dict.yaml").write_text(HDR + tables)
    leaks = []
    for label, args in COMMANDS:
        r = subprocess.run([str(pathlib.Path(DD).resolve()), *args], cwd=d, capture_output=True, text=True)
        text = r.stdout + r.stderr
        for f in ("report.html", "spec.html"):
            if (d / f).exists() and label in ("render-report", "render-spec"):
                text += (d / f).read_text(errors="replace")
        # a canary only in the dictionary's own `examples` would be a false hit, so
        # the dictionaries above use `fake`/`plain` there
        hits = sorted({w for w in text.replace('"', " ").replace("`", " ").replace("(", " ").replace(")", " ").replace(",", " ").split() if "CANARY" in w})
        if hits: leaks.append((label, hits))
    return leaks

def main():
    names = sys.argv[1:] or list(S)
    unexpected = 0
    for n in names:
        leaks = run(n)
        tag = "ok  " if not leaks else ("KNOWN" if n in KNOWN else "LEAK")
        print(f"{tag:5} {n}" + (f"   ({KNOWN[n]})" if n in KNOWN and leaks else ""))
        for label, hits in leaks:
            print(f"        {label}: {', '.join(hits)[:150]}")
        if leaks and n not in KNOWN: unexpected += 1
    sys.exit(unexpected)

main()
