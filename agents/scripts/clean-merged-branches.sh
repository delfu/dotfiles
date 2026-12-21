#!/bin/bash
# Deletes local delong/ branches whose PR has merged. Run by the SessionStart hook in settings.json.
# Local only. Pass --dry-run to list without deleting. Deletions are logged with the commit, so
# `git branch <name> <commit>` brings one back.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
log="$HOME/.claude/clean-merged-branches.log"

git remote get-url origin >/dev/null 2>&1 || exit 0

# Newest first, so the top of a stack goes before the branches under it.
git for-each-ref --sort=-committerdate --format='%(refname:short) %(objectname) %(worktreepath)' 'refs/heads/delong/' |
while read -r branch tip worktree; do
  [ -n "$worktree" ] && continue

  # A branch stacked on this one still needs it.
  stacked=$(git for-each-ref --contains "$tip" --format='%(refname:short)' 'refs/heads/delong/' | grep -vxF "$branch")
  [ -n "$stacked" ] && continue

  # The tip must be a commit of a merged PR, so unpushed work and reused branch names are kept.
  prs=$(gh pr list --head "$branch" --state all --json number,state,commits </dev/null 2>/dev/null) || continue
  pr=$(jq -r --arg tip "$tip" '
    if any(.[]; .state == "OPEN") then empty
    else first(.[] | select(.state == "MERGED" and any(.commits[]; .oid == $tip)) | .number) end' <<<"$prs")
  [ -n "$pr" ] || continue

  if [ "$1" = "--dry-run" ]; then
    echo "would delete $branch (PR $pr merged)"
  elif git branch -D "$branch" >/dev/null 2>&1; then
    echo "$(date '+%F %T') $(git rev-parse --path-format=absolute --git-common-dir) deleted $branch $tip (PR $pr merged)" >>"$log"
  fi
done
exit 0
