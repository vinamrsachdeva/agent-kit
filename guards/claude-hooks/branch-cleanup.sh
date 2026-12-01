#!/bin/bash
# Claude Code SessionStart hook (startup only): when a new chat opens in a git repo, delete local
# branches whose PR merged and whose remote branch is gone, the same cleanup post-merge runs on a
# pull (guards/git-hooks/lib/prune-merged.sh). It runs in the background, so the chat doesn't wait
# on the network, and prints nothing into the chat. Each run appends to <git-common-dir>/branch-cleanup.log
# (last 200 lines kept).

dir=$(python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("cwd",""))' 2>/dev/null)
cd "${dir:-.}" 2>/dev/null || exit 0
common=$(git rev-parse --git-common-dir 2>/dev/null) || exit 0
common=$(cd "$common" && pwd)
script="$HOME/.config/git/hooks/lib/prune-merged.sh"
[ -x "$script" ] || exit 0
log="$common/branch-cleanup.log"
[ -f "$log" ] && tail -n 200 "$log" >"$log.tmp" && mv "$log.tmp" "$log"
echo "== $(date '+%F %T') new chat, pid $$" >>"$log"
# setsid: its own session, so Claude Code's cleanup of the hook's process group doesn't kill it mid-run.
python3 -I -c 'import os,sys; os.setsid(); os.execv(sys.argv[1], sys.argv[1:])' "$script" >>"$log" 2>&1 </dev/null &
exit 0
