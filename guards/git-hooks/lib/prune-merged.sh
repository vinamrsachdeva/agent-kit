#!/bin/bash
# Delete local branches that are done: their upstream branch is gone from the remote, and their work
# landed. "Landed" means the branch tip is in the remote's default branch, or (for squash and rebase
# merges, which leave the tip out) a merged GitHub PR had exactly this tip as its head. A branch with
# commits added after its PR merged stays. So does any branch checked out in a worktree.
# Set prune.mergedBranches=false (git config) to turn it off for a repo.

[ "$(git config --bool --get prune.mergedBranches)" = false ] && exit 0

for r in $(git remote); do git remote prune "$r" >/dev/null 2>&1; done

err=$(mktemp)
trap 'rm -f "$err"' EXIT
checked_out=$(git worktree list --porcelain | sed -n 's|^branch refs/heads/||p')
have_gh=$(command -v gh >/dev/null 2>&1 && echo 1)
[ -n "$have_gh" ] || echo "prune-merged: gh not on PATH ($PATH), so squash-merged branches are kept" >&2

git for-each-ref refs/heads --format='%(refname:short)|%(upstream)|%(upstream:track)|%(upstream:remotename)|%(objectname)' |
while IFS='|' read -r branch upstream track remote tip; do
	[ "$track" = "[gone]" ] || continue
	grep -qxF "$branch" <<<"$checked_out" && continue

	how=""
	default=$(git symbolic-ref -q --short "refs/remotes/$remote/HEAD")
	if [ -n "$default" ] && git merge-base --is-ancestor "$tip" "$default" 2>/dev/null; then
		how="in $default"
	elif [ -n "$have_gh" ]; then
		head=${upstream#refs/remotes/$remote/}
		pr=$(gh pr list --state merged --head "$head" --limit 20 --json number,headRefOid \
			--jq ".[] | select(.headRefOid == \"$tip\") | .number" 2>"$err" | head -1)
		[ -s "$err" ] && echo "prune-merged: gh failed for $branch: $(head -c 300 "$err")" >&2
		[ -n "$pr" ] && how="PR #$pr merged"
	fi
	[ -n "$how" ] || continue

	git branch -D -q "$branch" && echo "prune-merged: deleted local branch $branch ($how, was ${tip:0:9})" >&2
done
exit 0
