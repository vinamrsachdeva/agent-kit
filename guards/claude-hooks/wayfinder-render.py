#!/usr/bin/env python3
"""PostToolUse hook: re-render a local Wayfinder map's map.html when Claude changes the map or a ticket.

Write/Edit/MultiEdit: renders the effort folder of the edited file, when that file is
<effort>/map.md or <effort>/issues/*.md.
Bash: a command can touch any file, so it checks every map near the working directory
(<cwd>, <cwd>/.scratch/*, <cwd>/*) and renders those whose markdown is newer than map.html.
Never blocks: any failure exits 0 silently.
"""
import json
import subprocess
import sys
from pathlib import Path

VIEW = str(Path.home() / ".local/bin/wayfinder-view")


def render(effort):
    subprocess.run([VIEW, "-n", str(effort)], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=20, check=False)


def stale(effort):
    html = effort / "map.html"
    if not html.exists():
        return True
    built = html.stat().st_mtime
    return any(p.stat().st_mtime > built for p in [effort / "map.md", *effort.glob("issues/*.md")])


try:
    event = json.load(sys.stdin)
    if event.get("tool_name") == "Bash":
        cwd = Path(event.get("cwd") or ".")
        efforts = {m.parent for pat in ("map.md", ".scratch/*/map.md", "*/map.md") for m in cwd.glob(pat)}
        if cwd.parent.joinpath("map.md").is_file() and cwd.name == "issues":
            efforts.add(cwd.parent)
        for effort in efforts:
            if (effort / "issues").is_dir() and stale(effort):
                render(effort)
    else:
        path = Path(event["tool_input"]["file_path"])
        effort = path.parent.parent if path.parent.name == "issues" else path.parent
        if path.suffix == ".md" and (effort / "map.md").is_file():
            render(effort)
except Exception:
    pass
sys.exit(0)
