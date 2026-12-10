---
name: wayfinder-loop
description: "Work a local Wayfinder map one ticket per fresh session in this T3 Code chat, queuing the next run until the map is clear."
disable-model-invocation: true
argument-hint: "[map folder]"
---

Work a local Wayfinder map (`<folder>/map.md` plus `<folder>/issues/`) one ticket per run, every run a fresh session of this same T3 Code chat. Each run ends by queuing the next with cleared context: the `/clear` then `/wayfinder` the user would otherwise type. The user steps in only when a ticket needs them.

## 1. Find the map

The folder is `$ARGUMENTS`. If that's empty, run `wayfinder-view --status`: one `wayfinder-status` line per map under `.scratch/`. Take the only map with `frontier` above 0; several, ask which through AskUserQuestion; none, say so and stop.

Run `wayfinder-view --status <folder>`. Its line is this run's **baseline**: the Stop hook compares against it.

## 2. Fresh or not

If this command is the conversation's first message, go to step 3. Anything earlier (charting the map, an earlier ticket) means a stale context: skip to step 4 and queue a fresh run, working no ticket here.

## 3. Work one ticket

Read `~/.claude/skills/wayfinder/SKILL.md` and follow its **Work through the map** mode on this map, with no ticket named, through its last step: the ticket claimed, resolved as its type, closed with its resolution, the map's Decisions so far updated, new tickets and graduated fog written. One ticket per run (research tickets excepted, as wayfinder says).

The user is away. Every question goes through AskUserQuestion so the chat waits on them mid-turn and T3 Code surfaces it. A turn that ends while the ticket is still open is a pause: the user's reply continues the same ticket, and step 4 comes once it closes.

## 4. Queue the next run

Run `wayfinder-view --status <folder>` and branch on it:

- **`frontier` above 0**: load `mcp__t3-code__t3_thread_send` with ToolSearch and call it with `threadId` = `printenv T3CODE_THREAD_ID`, `message` = `/wayfinder-loop <folder>` (absolute path), `freshContext: true`, `mode: "queue"`. End the turn with one line: the ticket just resolved, by name, and its answer's gist.
- **`frontier` 0, tickets still open**: stop the loop. Name each open ticket and what holds it: a claim (possibly stale, from a session that died) or open blockers. The user decides.
- **Every ticket done**: stop the loop. Say the map is clear and restate its Destination.

`T3CODE_THREAD_ID` empty means this isn't a T3 Code chat: tell the user to `/clear` and run `/wayfinder-loop <folder>` by hand.
