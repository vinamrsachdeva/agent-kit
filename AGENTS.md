# Global agent rules

## Response style

- When reporting information to me, be extremely concise and sacrifice grammar for the sake of concision.
- Before sending any prose reply, invoke the unslop skill and apply it.

## Grilling

- Follow the grilling skill exactly as written. The one change is delivery: send each round through the AskUserQuestion tool instead of plain text, with several calls if it has more than 4 questions. A `grill-cards` Stop hook blocks rounds sent as plain text.
- Card text renders as Markdown, and a single newline collapses into a space. In the final card that summarizes the session and asks me to confirm, put each decision on its own `- ` bullet and separate groups with blank lines.

## Pull requests

- When writing a PR description (new PR, or rewriting/reformatting an existing one), first check the repo for PR guidance (`.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/`, `CONTRIBUTING.md`, `AGENTS.md`/`CLAUDE.md`), then:
  1. Repo mandates a full PR format: follow it strictly. Skip the `pr` skill.
  2. Repo only requires certain sections or content: use the `pr` skill's format, plus whatever extra text covers each required item.
  3. No guidance: use the `pr` skill's format as-is.

## Local-only skill scaffolding

- Some repos keep skill working files out of git: `.scratch/` (specs, tickets, research notes, maps, prototypes), `CONTEXT.md`, `docs/adr/`, `docs/agents/`, `plans/`, listed in `.git/info/exclude`. Check with `cat "$(git rev-parse --git-common-dir)/info/exclude"`. In those repos, nothing that leaves the machine may point at them: code, comments, docstrings, test names, docs, commit messages, PR bodies, PR or issue comments. That rules out `.scratch/...` paths, `research/NN`, local ticket or issue numbers ("issue 15", "09's grey"), spec sections ("spec, Outcomes"), ADR numbers, "the locked table", "research settled", and skill names (grilling, wayfinder, to-spec). Write the reason itself instead. GitHub `#NNN` refs and files git tracks are fine. Where the scaffolding is tracked, this rule doesn't apply.
- A global `pre-commit` hook (`scan-localrefs.py`) blocks the obvious path and number patterns. It can't catch prose like "per the spec", so check for that yourself before committing. For a real false positive, add `localref-ok` to that line.

## Killing processes

- Never kill by name or pattern (`pkill`, `killall`, `kill $(pgrep …)`, `… | xargs kill`): `-f` patterns match full command lines, so `pkill -f cat` hits every app under `/Applications`. Run `pgrep -fl '<pattern>'`, check the list, then `kill <PID>`. To free a port: `lsof -ti tcp:<port> -sTCP:LISTEN`. A `kill-guard` hook blocks the unsafe forms.

## Pushing

- A global `pre-push` hook opens a dialog for every push an agent starts; it goes through only when I click Push. When it says "blocked", tell me and wait: I either click Push on a retry or push myself.
