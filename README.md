# agent-kit

My agent setup: global agent rules, skills, and guards.

```
agent-kit/
├── AGENTS.md       # global agent rules → ~/.claude/AGENTS.md
├── skills/         # skills → ~/.claude/skills
│   ├── address-review/
│   └── wayfinder-loop/
├── bin/            # scripts → ~/.local/bin
│   ├── compacted
│   └── wayfinder-view
├── guards/
│   ├── claude-hooks/            # Claude Code hooks → ~/.claude/hooks
│   ├── repo-push-guard.sh       # re-adds the push guard in repos with their own hooks folder
│   ├── git-hooks/               # push, commit and branch-cleanup hooks for every repo → ~/.config/git/hooks (core.hooksPath)
│   └── claude-permissions.json  # ask/deny rules, merged into each Claude profile's settings.json
└── install.sh      # makes those symlinks, sets core.hooksPath, merges the rules; safe to re-run
```

## Local setup

```bash
git clone https://github.com/vinamrsachdeva/agent-kit ~/git/agent-kit
~/git/agent-kit/install.sh
```

Edits in the repo take effect immediately through the symlinks.

## Install the skills only

Pick one. Installing both gives you every skill twice.

**Claude Code plugin** (updates itself):

```
/plugin marketplace add vinamrsachdeva/agent-kit
/plugin install vin-skills@vinamrsachdeva
```

Skills are namespaced: `/vin-skills:address-review`.

**[skills.sh](https://skills.sh)** (copies editable files; update by hand):

```bash
npx skills add vinamrsachdeva/agent-kit
```

## Skills

| Skill | What it does |
| --- | --- |
| [address-review](skills/address-review/SKILL.md) | Settle every unresolved review thread on a PR, bot or human |
| [wayfinder-loop](skills/wayfinder-loop/SKILL.md) | Work a local Wayfinder map one ticket per fresh session, hands-off, in one T3 Code chat |

### address-review

Walks every unresolved review thread on a PR (Copilot, other bots, humans) one at a time: shows the full comment, checks its claim against the code and the spec, and proposes a bucket: real bug, style/naming, disagree, already handled, defer, design change, spec was wrong. You make the call; it fixes and commits locally (bugs via TDD) before moving on. Once every item is settled, it files issues for deferred and design items, reviews the fix commits, pushes, and posts the replies after your "go". It resolves bot threads only; human threads stay open for their reviewer.

- **Run:** `/address-review [pr-number]`. Only you can trigger it. With no number it uses the current branch's PR.
- **Auto:** `/address-review --auto [pr-number]` takes its own recommendation at every gate (buckets, review findings, the go) and pushes and replies without asking. The final summary lists each thread's bucket and reason so you can audit.
- **Needs:** `gh`, logged in. Works best alongside [Matt Pocock's skills](https://github.com/mattpocock/skills) (`/tdd`, `/code-review`, `/domain-modeling`, `/grill-with-docs`, `/retro`), which it hands work to.
- **Best run** in the session that built the PR, so the spec and earlier review findings are in context.

### wayfinder-loop

Replaces the `/clear`, `/wayfinder <map>`, repeat cycle after charting a [Wayfinder](https://github.com/mattpocock/skills) map. Each run follows wayfinder's **Work through the map** for one ticket, then sends `/wayfinder-loop <map>` back to its own T3 Code chat through T3's `t3_thread_send` with `freshContext` (T3's `/clear`), queued behind the current turn. The chat keeps going on its own; HITL questions come as AskUserQuestion cards, which T3 Code surfaces as needing you. It stops when no ticket is takeable: the map is clear, or what's left is claimed or blocked, and it names those.

- **Run:** `/wayfinder-loop [map folder]` in the chat that charted the map (it queues a fresh run first) or a new one. With no folder it picks the `.scratch/*` map with frontier tickets, asking if there are several.
- **Stop hook** (`guards/claude-hooks/wayfinder-loop.py`): a run that resolved its ticket but didn't queue the next gets sent back to do it. A run whose ticket is still open, waiting on you, stops normally; the loop resumes once your reply closes the ticket. `install.sh` wires it into both profiles.
- **Needs:** T3 Code (it reads `T3CODE_THREAD_ID`), the local-markdown tracker, `wayfinder-view`. One loop per map: two loops on one map would both take the first frontier ticket.

## Tools

### compacted

Prints the summary Claude works from after a chat is compacted: everything before the compaction now reaches the model only as this summary. Shows it as formatted markdown through [glow](https://github.com/charmbracelet/glow) when installed (`brew install glow`), plain text otherwise or when piped.

- `compacted`: in a T3 Code chat's side-panel terminal, the summary for that chat. Elsewhere, a list of recent chats in the current folder (T3 Code titles, `[compacted]` marked) to pick from.
- `compacted <title words>`: the chat whose T3 Code title contains them, e.g. `compacted listings`.
- `compacted <session-id | path.jsonl>`: a specific Claude Code transcript.
- `compacted -e [...]`: edit that summary in `$EDITOR` (raw, system reminders included) and write it back into the transcript, with a timestamped backup next to it. A running chat keeps its history in memory, so Claude sees the edit only once the chat is resumed or restarted. Edit while the chat is idle.
- **Needs:** `jq`, `sqlite3`, zsh. Says so when the chat hasn't been compacted.
- **How it finds the chat:** Claude Code keeps every chat's transcript in `~/.claude/projects/<folder>/<session>.jsonl`, but chats in the same folder share it, and T3 Code doesn't tell its terminal which chat it belongs to. So `compacted` prints a marker and erases it at once, finds the chat terminal log that received it (`~/.t3/userdata/logs/terminals/`, named by base64 thread id), and maps the thread to its Claude session in T3 Code's database. These are T3 Code internals; if an update changes them, it falls back to the list.

### wayfinder-view

Renders a [Wayfinder](https://github.com/mattpocock/skills) map kept in the local-markdown tracker (`<effort>/map.md` plus `<effort>/issues/NN-slug.md`) as one HTML page: the destination, status counts that filter the tickets, the frontier, a dependency graph coloured by status, every ticket with its blockers by name, and the map's decisions, fog and out-of-scope sections. Ticket state comes from each file's `Status:`, `Assignee:` and `Blocked by:` lines. The markdown stays the only source; the page is a view of it.

- `wayfinder-view`: every `.scratch/*/map.md` under the current folder (or the map in it). Writes `map.html` next to each `map.md`, and opens those that still have open tickets.
- `wayfinder-view <dir>`: one effort folder, or a repo root. Naming a single map's folder opens it even when finished. `-n` writes without opening.
- `wayfinder-view --status [<dir>]`: writes nothing; prints one line of ticket counts per map (`frontier=… claimed=… blocked=… done=… total=…`). `wayfinder-loop` uses it to decide whether to keep going.
- **Auto-refresh:** a Claude Code `PostToolUse` hook (`guards/claude-hooks/wayfinder-render.py`) re-renders the page whenever Claude writes or edits the map or a ticket; reload the tab to see it. After a Bash command it can't tell which files changed, so it re-renders any map near the working directory (the folder itself, `.scratch/*/` and its direct subfolders) whose markdown is newer than its `map.html`. A Bash edit to a map elsewhere needs a manual `wayfinder-view`. `install.sh` wires it into both profiles.
- **Needs:** `python3`. The page loads `marked` and `mermaid` from jsDelivr; offline it shows raw text and no graph.

## Guards

Stop agents from publishing on their own. They catch accidents, not an agent set on getting around them.

- **Push guard** (`guards/git-hooks/pre-push`): a push started by Claude Code, Codex, or any program without a terminal opens a macOS dialog listing what it pushes: per branch, the new commits' subjects, or **FORCE** with how many remote commits it replaces and whether the files change. It goes through only on a click on **Push** (it gives up, blocked, after 5 minutes). A push you type in your own terminal goes straight through, unless it rewrites or deletes `main`/`master`: then it asks y/N. Because it's a git hook, it catches every way of pushing: any agent, any profile, scripts, `/usr/bin/git`. GUI git clients have no terminal either, so they get the dialog too.
- **Commit guard** (`guards/git-hooks/pre-commit`): refuses a commit that stages a secret: `.env`-style files and private keys by name, and in the added lines, common key shapes, plus your own secrets by hash when `~/.claude/hooks/secretlib.py` exists, plus `gitleaks` when installed. It names file, line and kind, never the value. It also keeps your work email out of personal repos (and in work repos), from three local settings: `identity.workEmail`, `identity.workDir`, `identity.workRemote` (see the hook's header); pair them with `includeIf` rules that set `user.email`. And in a repo whose `.git/info/exclude` keeps skill scaffolding local (`.scratch/`, `CONTEXT.md`, `docs/adr/`, `docs/agents/`, `plans/`), it refuses added lines that cite it (`.scratch/...`, `research/NN`, "issue 15", `docs/adr`), since teammates don't have those files (`lib/scan-localrefs.py`; `localref-ok` on a line skips it).
- **Branch cleanup** (`guards/git-hooks/post-merge`, `lib/prune-merged.sh`): after every merge, including each `git pull` that merges or fast-forwards, it prunes the remotes and deletes local branches whose upstream is gone and whose work landed: the tip is in the remote's default branch, or a merged GitHub PR had exactly that tip as its head (squash and rebase merges). A branch with commits added after the merge stays, and so does one checked out in a worktree. `git pull --rebase` doesn't run `post-merge`. Turn it off per repo with `git config prune.mergedBranches false`. A Claude Code `SessionStart` hook (`guards/claude-hooks/branch-cleanup.sh`) runs the same cleanup when a new chat opens in a repo, in the background and silent; each run appends to `.git/branch-cleanup.log`. `install.sh` wires it into both profiles.
- **Chaining:** every other hook name links to `_chain`, which runs the repo's own `.git/hooks/<name>`; both guards do the same after their checks. The global `core.hooksPath` would otherwise hide them.
- **Ask rules** (`guards/claude-permissions.json`): Claude Code asks before `git push` and before `gh` commands that publish or change things on GitHub (PRs, issues, comments, reviews, releases, repos, gists, secrets, workflow runs, `gh api` writes). It also asks before git commands that throw away work for good (`reset --hard`, `clean`, `checkout --`, `restore`, `stash drop`/`clear`, `branch -D`, `reflog expire`, `gc --prune`), which no git hook can see. It denies `--no-verify` and `core.hooksPath`, the two ways to skip the git hooks. `install.sh` adds the rules to `~/.claude/settings.json` and `~/.claude-personal/settings.json`, keeping what's there and backing each file up first.
- **Hidden-guard fix** (`guards/repo-push-guard.sh`): a repo that sets its own `core.hooksPath` (husky, lefthook, pre-commit, a `scripts/git-hooks` folder) beats the global one, so git never runs the push guard there. This adds a marked block at the top of that folder's `pre-push` (creating it if needed) that runs the guard first. The change stays on your machine: a new hook file goes in the repo's `.git/info/exclude`, an edited tracked one gets `skip-worktree`, so it never shows in `git status` or reaches the remote. If the repo later changes that hook, a pull stops; undo with `git update-index --no-skip-worktree <file>` and `git checkout <file>`, pull, re-run. `install.sh` runs it over every repo one level under `$AGENT_KIT_REPO_ROOTS` (default `~/git ~/vb/git`); pass repo paths to do just those.
- **`push-guard`** (`guards/claude-hooks/push-guard.py`): a Claude Code `PreToolUse` hook that blocks `git push` in a repo where the push guard wouldn't run (its own hooks folder, without the block above), and names the fix. It covers repos the fixer hasn't seen yet, or whose hook got regenerated. `install.sh` wires it into both profiles.
- **`gh-guard`** (`guards/claude-hooks/gh-guard.py`): a Claude Code `PreToolUse` hook that opens a macOS dialog before `gh` commands that change GitHub or expose credentials: repo/PR/issue/release/gist/label/secret/variable writes, `workflow run`, `run rerun`/`cancel`, `auth token`/`login`/`refresh`/`logout`, extension installs, `alias set`, and `gh api` writes (`-X` other than GET, `-f`/`-F`/`--input`, graphql mutations). The command runs only on a click on **Allow** (blocked after 5 minutes). Reads pass silently, and so does `gh` text in a heredoc that is only written to a file or passed as an argument (one fed to `bash`/`sh`/`ssh` is still checked). The ask rules above don't hold in auto mode, where a classifier decides instead; this does. It sees through `cd … &&`, `$(…)`, `bash -c` and `env`/`sudo`, but not `gh` aliases, `curl` to the API or scripts on disk, so keep the token's scopes small too (no `delete_repo`). `install.sh` wires it into both profiles.
- **`kill-guard`** (`guards/claude-hooks/kill-guard.py`): a Claude Code `PreToolUse` hook that blocks killing processes by name or pattern. Wire it up in `settings.json` under `hooks.PreToolUse` with matcher `Bash` and command `python3 -I ~/.claude/hooks/kill-guard.py`.

## License

MIT
