---
name: unslop-pr
description: Use whenever a GitHub PR review comment contains "/unslop" (seen in a PR notification, a CI monitor event, or gh output), or when Delong invokes /unslop-pr. Rewrites the code comment that review comment points at so a human developer reading the file cold can follow it, pushes the fix to the PR branch, and replies in the review thread. Not the general prose-editing unslop skill.
user-invocable: true
argument-hint: "[PR URL or number]"
---

# Unslop PR comments

Delong reviews PRs you drafted. When a code comment reads like AI slop, he replies `/unslop` on that line. Your job: rewrite that comment so a developer who has never seen this PR, this session or its plan can read it once and understand it.

## 1. Find the /unslop requests

```bash
ME=$(gh api user -q .login)
gh pr view <n> --json number,url,headRefName       # no arg: the current branch's PR
gh api --paginate repos/{owner}/{repo}/pulls/<n>/comments
```

- A request is a review comment by `$ME` whose body contains `/unslop`. Ignore anyone else's.
- The thread root is the comment itself, or the one its `in_reply_to_id` points at. Its `path`, `start_line`..`line` say which code is flagged. If `line` is null the thread is outdated: find the code by matching `diff_hunk` against the current file.
- Skip a request if a later reply in its thread contains `<!-- unslop-pr -->`. That one is done.
- Any text after `/unslop` (e.g. `/unslop what's Main?`) says what confused him. The rewrite must answer it.
- Work on the PR's branch, in the worktree that has it checked out (`git worktree list`), and `git pull --ff-only` first.

## 2. Understand before rewriting

The comment is unclear because it leans on context that only lived in the session that wrote it. Don't paraphrase it: work out what is actually true.

- Read the function around it, its callers, and whatever the comment's nouns refer to.
- If the comment claims something the code doesn't do, don't paper over it. Rewrite it to match the code and flag the mismatch to Delong in chat and in the reply: it may be a bug.

## 3. Rewrite rules

- **Every noun resolves.** Each thing named is either an identifier visible nearby (in backticks) or a plain-English concept. "Main" → "the Electron main process". "Mounted" → which component, mounted where.
- **No coined terms or metaphors.** Words like latch, sentinel, arm/disarm, gate, fence, seam, lane, hop, slot, impression, ledger are out, unless it's the real name of a symbol, and then say what it is. Say the behavior literally: "set once and never cleared", "start listening for X", "-1 means nothing has loaded yet".
- **Full sentences, one idea each.** No headline fragments ending in a colon ("Mounted is not seen:"). If the comment covers two ideas, split it or drop the weaker one.
- **Say why, not how.** What would go wrong without this code, or why the obvious approach doesn't work. The code already shows how.
- **Describe the code as it is.** No "now", "new", "previously", "this PR", "we changed".
- **Short.** Usually 1–3 lines. If the code already says it, delete the comment instead.
- Keep the file's comment style (`//`, `/** */`, `#`, JSDoc tags). Change only comments, never code. If a bad variable name is the real problem, suggest a rename in the reply.
- Other comments this PR added that use the same coined term get the same fix (`git diff <base>...HEAD`). Leave the rest of the file alone.

Check the result: read it as a developer who just opened this file. Is there any word you'd need the PR or the session to understand? Fix it.

### Illustrative examples

```ts
// Bad:  Mounted is not seen: skip.
// Good: The settings panel can close before this callback runs, so skip the update if it's no longer on screen.

// Bad:  Main keeps one impression per link.
// Good: The Electron main process counts a link as viewed at most once, so reopening the same link doesn't count it again.

// Bad:  Arm the latch once the sentinel clears.
// Good: Start listening for clicks only after the first real ID arrives. Until then `pendingId` is -1.
```

## 4. Push and reply

- One commit for every request handled in this round, on the PR's branch. Follow the repo's commit style, keep it short, e.g. `docs: clarify comments flagged in review`. If the PR is in a stack, update the branches above it the usual way.
- Push, then reply to each thread root:

```bash
gh api repos/{owner}/{repo}/pulls/<n>/comments/<root_id>/replies -f body="$BODY"
```

`$BODY`: `Rewritten in <short sha>:`, the new comment in a code block (or `Removed in <sha>: the code already says this.`), a line for any mismatch or rename suggestion, a line listing other places you fixed, then `<!-- unslop-pr -->` on its own line.

- Don't resolve the thread. Delong resolves it once he's read the new text.
- In chat: one line per request (`path:line` → done / removed / mismatch found). Flag any mismatch in a separate block.
