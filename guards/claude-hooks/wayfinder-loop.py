#!/usr/bin/env python3
"""Stop hook: a /wayfinder-loop run that resolved its ticket queues the next run before it stops.

Applies only to a session started by /wayfinder-loop. It blocks the stop when the run made
progress and never called t3_thread_send:
- progress: the map's done count (resolved + out of scope) rose above the baseline, the first
  `wayfinder-status` line the run printed, or the command wasn't the session's first message
  (a stale context, which the skill says to hand off to a fresh run at once)
- the map still has frontier tickets
A run still waiting on the user (its ticket open) passes, so the loop pauses. Fails open.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

VIEW = str(Path.home() / ".local/bin/wayfinder-view")
STATUS = re.compile(r"wayfinder-status (.+?): frontier=(\d+) claimed=\d+ blocked=\d+ done=(\d+)")
COMMAND = "<command-name>/wayfinder-loop</command-name>"


def prompt_text(entry):
    """Text of a turn-starting user message, or None for tool results and injected text."""
    if entry.get("type") != "user" or entry.get("isMeta"):
        return None
    content = entry.get("message", {}).get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list) and not any(b.get("type") == "tool_result" for b in content if isinstance(b, dict)):
        return " ".join(b.get("text", "") for b in content if isinstance(b, dict))
    return None


def tool_results(entry):
    content = entry.get("message", {}).get("content")
    for b in content if isinstance(content, list) else []:
        if isinstance(b, dict) and b.get("type") == "tool_result":
            c = b.get("content")
            yield c if isinstance(c, str) else " ".join(x.get("text", "") for x in c or [] if isinstance(x, dict))


def main():
    data = json.load(sys.stdin)
    if data.get("stop_hook_active"):
        return
    with open(data["transcript_path"]) as f:
        entries = [json.loads(line) for line in f if line.strip()]

    prompts = [i for i, e in enumerate(entries) if prompt_text(e) is not None]
    start = next((i for i in prompts if COMMAND in prompt_text(entries[i])), None)
    if start is None:
        return
    fresh = start == prompts[0]
    baseline = None
    for e in entries[start:]:
        if e.get("type") == "assistant":
            for b in e.get("message", {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and "t3_thread_send" in b.get("name", ""):
                    return  # next run already queued
        for text in tool_results(e):
            if baseline is None and (m := STATUS.search(text)):
                baseline = m
    if baseline is None:
        return
    folder, done0 = baseline.group(1), int(baseline.group(3))

    out = subprocess.run([VIEW, "--status", folder], capture_output=True, text=True, timeout=20).stdout
    now = STATUS.search(out)
    if not now or int(now.group(2)) == 0:
        return
    if fresh and int(now.group(3)) <= done0:
        return  # ticket still open: paused for the user

    thread = os.environ.get("T3CODE_THREAD_ID", "")
    reason = (
        f"This /wayfinder-loop run is finished and the map still has frontier tickets. Queue the next run "
        f"(skill step 4): load mcp__t3-code__t3_thread_send with ToolSearch, then call it with threadId "
        f"\"{thread}\", message \"/wayfinder-loop {folder}\", freshContext true, mode \"queue\". "
        f"Then end with one line naming the ticket resolved."
    ) if thread else (
        f"This /wayfinder-loop run is finished and the map still has frontier tickets, but this isn't a T3 Code "
        f"chat, so it can't queue itself. Tell the user to /clear and run /wayfinder-loop {folder}."
    )
    print(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
