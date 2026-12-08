#!/usr/bin/env python3
"""PostToolUse hook: re-render a local Wayfinder map's map.html when Claude edits the map or a ticket.

Fires on Write/Edit/MultiEdit. Acts only when the edited file is <effort>/map.md or
<effort>/issues/*.md and <effort>/map.md exists. Never blocks: any failure exits 0 silently.
Edits made through Bash (sed, heredocs) don't trigger it; run `wayfinder-view` by hand then.
"""
import json
import subprocess
import sys
from pathlib import Path

try:
    path = Path(json.load(sys.stdin)["tool_input"]["file_path"])
    if path.suffix != ".md":
        sys.exit(0)
    effort = path.parent.parent if path.parent.name == "issues" else path.parent
    if (effort / "map.md").is_file():
        subprocess.run(
            [str(Path.home() / ".local/bin/wayfinder-view"), "-n", str(effort)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20, check=False,
        )
except Exception:
    pass
sys.exit(0)
