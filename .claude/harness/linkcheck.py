#!/usr/bin/env python3
"""Check internal links and anchors in site/*.md.

Anchors are approximated with pandoc's slug rules, which can be wrong for
headings with `&` or punctuation: confirm any hit by rendering the page
(`quarto render spec.md` in a scratch copy) and reading the ids. Links into
examples/rendered/ are generated at publish time and reported as missing.

    python3 .claude/harness/linkcheck.py      # from the repo root
"""
import re, pathlib, sys
site = pathlib.Path("site")
def slug(h):
    h = re.sub(r"\s*\{[^}]*\}\s*$", "", h)            # drop {#id .class}
    h = re.sub(r"`", "", h)
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)
    h = h.lower()
    h = re.sub(r"[^\w\s\-.]", "", h)                  # pandoc keeps . _ -
    h = re.sub(r"\s+", "-", h.strip())
    h = re.sub(r"^[^a-z]+", "", h)
    return h
anchors = {}
for f in site.glob("*.md"):
    a = set(); in_code = False
    for line in f.read_text().splitlines():
        if line.startswith("```"): in_code = not in_code
        if in_code: continue
        m = re.match(r"^#{1,6}\s+(.*)$", line)
        if m:
            a.add(slug(m.group(1)))
            e = re.search(r"\{#([^\s}]+)", m.group(1))
            if e: a.add(e.group(1))
        for e in re.finditer(r'\{#([\w-]+)[^}]*\}', line): a.add(e.group(1))
    anchors[f.name] = a
bad = 0
for f in site.glob("*.md"):
    in_code = False
    for n, line in enumerate(f.read_text().splitlines(), 1):
        if line.startswith("```"): in_code = not in_code
        if in_code: continue
        for m in re.finditer(r"\]\(([^)\s]*)\)", line):
            t = m.group(1)
            if t.startswith(("http", "mailto:")): continue
            file, _, frag = t.partition("#")
            target = file or f.name
            if file and not (site/file).exists():
                print(f"{f}:{n}: missing file {t}"); bad += 1; continue
            if frag and target.endswith(".md") and frag not in anchors.get(target, set()):
                print(f"{f}:{n}: no anchor {t}"); bad += 1
print("bad:", bad)
