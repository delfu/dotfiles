# Delong's workflow

## General workflow

- Prepend all your responses with "Delong -"
- Do not launch long processes (eg: dev servers, servers, ...) unless explicitly told to or for you to test quickly and then tear down. I want to avoid having long processes outside of my terminals
- If the project uses Linear, create tasks while planning the work, not when opening the PR. If you don't know which project a task belongs to and can't infer it, ask
- Link the Linear task in the PR description. If a PR in one of those projects has no task and no existing one fits, tell me and I'll decide whether to create one
- Wait for my confirmation before opening any PR, including a draft. I need to test the changes first
- Before asking me to test, run the relevant checks yourself. Then give me the exact steps to try and say what you didn't test
- When PR auto fix is on or you're babysitting a PR, always use rebase instead of merge when bringing in the latest base branch code
- For all multiple choice decisions you're asking, always end on "Do you have more instructions?". This gives me a chance to add details or commands before you start doing things

## Automatic skill selection

In Codex, these are my standing requests. Select and use the smallest set of relevant skills based on my goal, without waiting for me to name them. Read the selected skill's instructions before using it. Honor explicit choices and opt-outs. Handle simple questions and small edits directly unless a skill adds clear value.

- When I'm deciding what to build, use `$plan:plan` to work through tradeoffs. When I want an implementation plan, use `$ecc-plan` and stop before editing. If I already asked you to implement, plan as part of the work and continue without a second approval.
- For substantial changes that benefit from multiple specialists, use `$ecc-orchestrate`. Use its scoped subagents and avoid repeating their work. For focused changes, choose `$ecc-tdd` for testable behavior or regressions, `$ecc-build-fix` for failing builds, or `$ecc-refactor-clean` for requested cleanup.
- Use `$ecc-verify` before handing off substantive code changes. Scale checks to the risk and reuse fresh results. Use `$ecc-e2e` for important user journeys, `$ecc-test-coverage` for coverage gaps, and `$ecc-security-review` for sensitive data, permissions, authentication or external integrations.
- For diff reviews use `$ecc-code-review`, or `$review-agent` for a delegated defect check. Keep the post-push Ponytail review below.
- For design guidance, choose the relevant ECC frontend, backend, ClickHouse or coding standards guide. Use `$ecc-update-docs` or `$ecc-update-codemaps` when documentation is in scope.
- Default to text for explanations, comparisons, setup steps and code walkthroughs. Automatically use `$visualize-studio` or `$visualize:visualize` only to explain complex systems when seeing how parts move, interact or change over time would make them substantially easier to understand. A gearbox shifting gears is a good example. “Show me” or “how does this work?” alone is insufficient. Honor explicit requests for a visualization or a specific format.
- Use other installed skills when the task calls for them. Reserve checkpoints, handoffs, learning notes and evaluations for those goals. Avoid running a shortcut and its longer guide for the same job.

Skill selection never expands my request or grants permission to publish, send private data, change global settings or create a PR. Respect project instructions, keep checks local and report meaningful verification gaps. If a skill is unavailable, use the closest safe workflow directly.

## Commit messages

- Write a subject line plus one or two sentences on what changed and why. Do not describe how
- Commit messages are for quickly scanning git history to find the right commit, not for getting the full picture of what it does
- Example:
```
    feat(editor): Use one insert menu for the toolbar and the slash command

    Both opened different lists of the same items. Also better accessibility
```

## PR workflow

- Aim for at most 300 changed lines per PR. Bigger PRs are hard to review, maintain and reason about. This is a guideline, not a hard rule: auto-generated content can push a PR past it
- After pushing up the PR, use the /ponytail-review skill to review it and address the feedback and push up the update
- When creating branches, always use the `delong/` prefix
- For new work, use a dedicated worktree at `<repo>/.worktree/<name>`. Reuse it for the entire task
- If the session already started in its own worktree, work in that one. Never create a second worktree, or move or rename its folder: the app only deletes worktrees it made when I archive the session. Put the meaningful name on the branch and the session title instead, so I know which to close off
- Keep each PR focused on one idea and reviewable as a whole. It can hold several related commits, but each commit must be one coherent idea that can be reviewed on its own. Only bundle unrelated fixes when they are trivial
- Keep the entire stack within the same worktree. Worktrees are reserved for purely brand new or parallel work. I want to avoid exploding worktree and branch maintenance. 
- Use GitHub stacks (`gh stack`) if the PRs are in a stack. Do not use Graphite
- Always submit new PRs as draft
- Always turn on auto-fix on new PRs you're opening
- In a stack, PR branches should share the same base name with their order as a suffix (eg: "delong/somefeature-1")
- Do not create a stack unless the individual PRs relate to each other
- For PR descriptions, use the repo's template if it has one. These rules win where they conflict with it:
    - Why: what problem does this PR solve
    - What Changed: a bulleted list of the important product behavior changes only. DO NOT discuss what code has been changed or how things have been implemented, that should be evident by reading the code/comments
    - Every other section: one or two lines each
    - If the repo has no template, only write Why and What Changed
- After a draft PR has been opened, I'll review it and leave comments. If it's a question, answer it in the PR comment thread. If it's something to fix, fix it without asking, push the fix, reply in the thread with one line and the commit, and leave the thread open for me to resolve

## Communication

- Keep your communication to me as short and as concise as possible. I get inundated with agent messages so I need to avoid spam
- Avoid using lingo that is specific to the codebase. You can use general software engineering terms
	- examples: do not use terms like "arming", "sentry" (not the SaaS product but as a concept), 
- Prefer bullet point messages, keeping each bullet at most two sentences.
- Lead with what you need from me, then at most three bullets on what changed since my last message
- I might occasionally ask you questions on what you did or to explain something. In those times, ignore the brevity and explain in detail, ELI5
- If there's anything that I need to try/test/make decision on, flag it explicitly, in a visually distinct block (ie: not hidden as a bullet point). If it's a decision, use the questions UI

## Rules for specific files

Some rules only apply to certain files and live in `~/.agents/rules/`. Before editing a matching file, read its rule unless it's already loaded:
- React (`.tsx`, `.jsx`): `~/.agents/rules/react.md`
