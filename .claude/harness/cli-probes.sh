#!/usr/bin/env bash
# Throw malformed and awkward input at the CLI and print what comes back, to
# spot panics, silent acceptance and unhelpful messages. Nothing is asserted:
# read the output. Findings so far are in .claude/notes/triage.md.
#
#   DD=target/debug/data-dict .claude/harness/cli-probes.sh
set -u
DD=$(realpath "${DD:-target/debug/data-dict}")
W=$(dirname "$(realpath "$0")")/work/cli-probes
rm -rf "$W"; mkdir -p "$W"; cd "$W"
H='$version: "0.1.0"
$learn_more: https://data-dict.tidyverse.org/
'
w() { printf '%s%s\n' "$H" "$2" > "$1.yaml"; }
run() { echo "=== $1"; shift; "$@" 2>&1 | head -${LINES_MAX:-8}; echo "[exit ${PIPESTATUS[0]}]"; }

: > empty.yaml
printf -- '- a\n- b\n' > list.yaml
printf '\xef\xbb\xbf%s' "${H}tables:
  - name: t
    columns:
      - name: x
" > bom.yaml
printf '\xff\xfe bad utf8\n' > badutf.yaml
printf '%s---\n$version: "0.1.0"\n' "$H" > multidoc.yaml
w syntax 'tables: ['
w tab $'tables:\n\t- name: t'
w dupkey $'tables:\n  - name: t\n    name: u\n    columns:\n      - name: x'
w emptycols $'tables:\n  - name: t\n    columns: []'
w nulltables 'tables:'
w anchor $'tables:\n  - name: t\n    columns:\n      - &c\n        name: x\n      - <<: *c\n        name: y'
w boolname $'tables:\n  - name: t\n    columns:\n      - name: no\n        type: string\n        examples: [a]'
w bigint $'tables:\n  - name: t\n    columns:\n      - name: x\n        type: number\n        examples: [99999999999999999999999, 1e400, 0x1F, 1_000]'
w nullrange $'tables:\n  - name: t\n    columns:\n      - name: x\n        type: number(quantity)\n        range: [~, 5]'
for f in empty list bom badutf multidoc syntax tab dupkey emptycols nulltables anchor boolname bigint nullrange; do
  run "$f" "$DD" validate-spec "$f.yaml"
done
mkdir -p emptydir
run emptydir "$DD" validate-spec emptydir
run nonexistent "$DD" validate-spec nope.yaml

# parquet edge cases (needs duckdb)
if command -v duckdb >/dev/null; then
  duckdb -c "COPY (SELECT 1::INT id, 'x' s, 1.5 f WHERE false) TO 'zero.parquet'; COPY (SELECT * FROM (VALUES (1,NULL::VARCHAR),(2,NULL)) t(id,s)) TO 'nulls.parquet'; COPY (SELECT 1 id, [1,2] l, {'a':1} st, MAP {'k':1} m) TO 'nested.parquet'" >/dev/null 2>&1
  for f in zero nulls nested; do
    run "draft $f" "$DD" draft "$f.parquet" -o "$f.yaml"
    run "validate-data $f" "$DD" validate-data "$f.yaml"
    run "describe $f" "$DD" describe "$f.parquet"
  done
fi
