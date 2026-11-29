#!/usr/bin/env python3
"""Stop hook: a grilling round goes out as AskUserQuestion cards, not plain text.

Blocks the stop when this turn's text holds grilling-style numbered questions
("❓ **Q1**" or "**Q1** -") and the turn made no AskUserQuestion call. Claude
then re-asks the round as cards. Fails open on any error.
"""
import json
import re
import sys

QUESTION = re.compile(r"(❓\s*\*\*Q\d+|^\s*\*\*Q\d+\*\*\s*[-:])", re.MULTILINE)

REASON = """This reply asks grilling questions as plain text. Re-send the same round, unchanged, through the AskUserQuestion tool, max 4 questions per call (several calls for more). Delivery is the only change; everything else follows the grilling skill as written. Keep reply text to a one-line lead-in."""


def is_prompt(entry):
    """True for a turn-starting user message, false for tool results and injected text."""
    if entry.get("type") != "user" or entry.get("isMeta"):
        return False
    content = entry.get("message", {}).get("content")
    if isinstance(content, str):
        return True
    if isinstance(content, list):
        kinds = {b.get("type") for b in content if isinstance(b, dict)}
        return "tool_result" not in kinds and "image" in kinds
    return False


def main():
    data = json.load(sys.stdin)
    if data.get("stop_hook_active"):
        return
    with open(data["transcript_path"]) as f:
        entries = [json.loads(line) for line in f if line.strip()]

    start = 0
    for i, e in enumerate(entries):
        if is_prompt(e):
            start = i
    text, asked = [], False
    for e in entries[start:]:
        if e.get("type") != "assistant":
            continue
        for b in e.get("message", {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text":
                text.append(b.get("text", ""))
            elif b.get("type") == "tool_use" and b.get("name") == "AskUserQuestion":
                asked = True

    if not asked and QUESTION.search("\n".join(text)):
        print(json.dumps({"decision": "block", "reason": REASON}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
