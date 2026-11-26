#!/usr/bin/env python3
"""Block a commit whose added lines point at agent-skill scaffolding that this repo keeps local-only.

Some repos keep the skills' working files out of git (listed in .git/info/exclude): .scratch/ specs
and tickets, research notes, CONTEXT.md, docs/adr/, docs/agents/. A comment like "see research/22"
or "per .scratch/foo/spec.md" then ships pointing at something no teammate has. This finds those.

Active only when .git/info/exclude lists one of those paths; where they are tracked, it does nothing.
A line containing `localref-ok` is skipped, for a real false positive.
Fail-open: any crash lets the commit through.
"""
import os
import re
import subprocess
import sys

SCAFFOLD = (".scratch", "docs/agents", "docs/adr", "CONTEXT.md", "CONTEXT-MAP.md", "plans")

# (kind, pattern, scaffold path that must be excluded for it to apply; None = any of them)
RULES = [
    ("scratch path", re.compile(r"\.scratch\b"), ".scratch"),
    ("research note number", re.compile(r"\bresearch/\d+"), None),
    ("local ticket path", re.compile(r"\bissues/\d{2}-[\w-]+"), None),
    ("local ticket/research number", re.compile(r"(?i)\b(?:ticket|issue|research(?: ticket| note)?)\s+\d{1,3}\b"), None),
    ("spec section", re.compile(r"\bspec(?:'s)?,?\s+\"[A-Z]"), ".scratch"),
    ("ADR", re.compile(r"\bdocs/adr\b|\bADR[- ]?\d{1,4}\b"), "docs/adr"),
    ("docs/agents", re.compile(r"\bdocs/agents\b"), "docs/agents"),
    ("glossary file", re.compile(r"\bCONTEXT(?:-MAP)?\.md\b"), "CONTEXT.md"),
    ("plans dir", re.compile(r"(?<![\w/.-])plans/[\w.-]+(?:\.md\b|/)"), "plans"),
    ("skill artifact", re.compile(r"\b(?:where-we-are\.md|wayfinder|grill(?:ing|-me)|to-spec|to-tickets)\b"), None),
]


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, errors="replace").stdout


def local_scaffold():
    """Scaffold paths this repo's info/exclude lists (and git doesn't track)."""
    p = os.path.join(git("rev-parse", "--git-common-dir").strip(), "info", "exclude")
    try:
        lines = [l.strip().strip("/") for l in open(p, encoding="utf-8", errors="replace")]
    except OSError:
        return set()
    found = {s for s in SCAFFOLD if s in lines or f"**/{s}" in lines}
    return {s for s in found if not git("ls-files", "--", s).strip()}


def added_lines():
    """(path, line number, text) for every line the staged diff adds."""
    path, n = None, 0
    for line in git("diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--diff-filter=ACMR").splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            n = int(m.group(1)) if m else 0
        elif line.startswith("+") and path:
            yield path, n, line[1:]
            n += 1


def main():
    local = local_scaffold()
    if not local:
        return 0
    rules = [(k, r) for k, r, need in RULES if need is None or need in local]
    hits = []
    for path, n, text in added_lines():
        if "localref-ok" in text:
            continue
        for kind, rx in rules:
            m = rx.search(text)
            if m:
                hits.append(f"  {path}:{n}  {kind}: {m.group(0)!r}")
                break
    if not hits:
        return 0
    print("pre-commit: blocked, staged lines point at agent scaffolding this repo keeps local-only "
          f"({', '.join(sorted(local))} in .git/info/exclude):", file=sys.stderr)
    print("\n".join(hits[:50]), file=sys.stderr)
    if len(hits) > 50:
        print(f"  … and {len(hits) - 50} more", file=sys.stderr)
    print("Teammates don't have those files. State the reason itself instead of citing it. "
          "A real false positive: add `localref-ok` to that line.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
