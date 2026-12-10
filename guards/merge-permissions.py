#!/usr/bin/env python3
"""Add claude-permissions.json's ask/deny rules, and agent-kit's hooks, to Claude Code settings files.

  merge-permissions.py <settings.json>...

Union only: rules already in a settings file stay, so per-profile extras survive. A file whose
rules change is backed up to <settings.json>.bak-agent-kit first. Safe to re-run.
"""

import json
import shutil
import sys
from pathlib import Path

RULES = json.loads((Path(__file__).resolve().parent / "claude-permissions.json").read_text())
# Hooks wired in by install (kill-guard is still wired by hand; see README).
HOOKS = [
    ("PreToolUse", {"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 -I ~/.claude/hooks/push-guard.py", "timeout": 15}]}),
    # Waits up to 5 min for a click in its dialog.
    ("PreToolUse", {"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 -I ~/.claude/hooks/gh-guard.py", "timeout": 320}]}),
    # New chats only, not resume or compact; returns at once and cleans up in the background.
    # Re-renders a local Wayfinder map's map.html after an edit to the map or a ticket.
    ("PostToolUse", {"matcher": "Write|Edit|MultiEdit|Bash", "hooks": [{"type": "command", "command": "python3 -I ~/.claude/hooks/wayfinder-render.py", "timeout": 30}]}),
    # A /wayfinder-loop run that resolved its ticket queues the next run before it stops.
    ("Stop", {"hooks": [{"type": "command", "command": "python3 -I ~/.claude/hooks/wayfinder-loop.py", "timeout": 30}]}),
    ("SessionStart", {"matcher": "startup", "hooks": [{"type": "command", "command": "~/.claude/hooks/branch-cleanup.sh", "timeout": 10}]}),
]

for arg in sys.argv[1:]:
    path = Path(arg).expanduser()
    if not path.exists():
        print(f"skip {path}: no such file")
        continue
    settings = json.loads(path.read_text())
    perms = settings.setdefault("permissions", {})
    added = 0
    for kind, rules in RULES.items():
        have = perms.setdefault(kind, [])
        new = [r for r in rules if r not in have]
        have.extend(new)
        added += len(new)
    for event, entry in HOOKS:
        have = settings.setdefault("hooks", {}).setdefault(event, [])
        cmd = entry["hooks"][0]["command"]
        mine = [e for e in have if cmd in {h.get("command") for h in e.get("hooks", [])}]
        if not mine:
            have.append(entry)
            added += 1
        elif mine[0].get("matcher") != entry.get("matcher"):  # matcher changed in a later version
            mine[0]["matcher"] = entry.get("matcher")
            added += 1
    if not added:
        print(f"{path}: permissions and hooks up to date")
        continue
    shutil.copy2(path, f"{path}.bak-agent-kit")
    path.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
    print(f"{path}: added {added} permission rules / hooks (backup: {path}.bak-agent-kit)")
