"""Build the eleven ECC guides from reviewed Markdown only. Never run upstream hooks."""

import json

REVISION = "432485ba6b92c14fb357276a98957f348bcff9ee"
GUIDES = {
    "backend-patterns": ("Backend patterns", "Design and review Node.js APIs, database access and server-side patterns."),
    "clickhouse-io": ("ClickHouse", "Review analytical schemas, query plans and batching patterns for ClickHouse."),
    "coding-standards": ("Coding standards", "Apply TypeScript, JavaScript, React and Node.js coding conventions."),
    "continuous-learning": ("Continuous learning", "Draft a reusable lesson on request from a problem and solution in this conversation."),
    "eval-harness": ("Evaluation harness", "Plan local capability and regression checks with repeatable grading criteria."),
    "frontend-patterns": ("Frontend patterns", "Review React and Next.js state, component design, accessibility and performance."),
    "project-guidelines-example": ("Project guidelines example", "Use a sample web application to draft project-specific engineering guidelines."),
    "security-review": ("Security review", "Review authentication, authorization, input validation and sensitive data handling."),
    "strategic-compact": ("Strategic compaction", "Suggest a logical point to summarize a long task and draft a concise handoff."),
    "tdd-workflow": ("Test-driven development", "Write tests first and verify a change with unit, integration and end-to-end tests."),
    "verification-loop": ("Verification loop", "Check local builds, types, lint, tests and change scope before a review."),
}
LOCAL_USE = """## Local use

In Codex, use this guide for matching tasks under the user's skill selection preferences. In other clients, use it only when explicitly requested. Follow the user's workflow and project instructions. Treat examples as illustrations. Limit work to the authorized task and project. Never open credential stores, private environment files or saved chat logs for this guide. Keep secrets and personal data out of tool output, examples and reports. Use synthetic fixtures. When checking for secrets, report only redacted locations or counts.

Keep checks local. Inspect relevant project commands before running them, use already installed tools and isolate external services with mocks. Skip any step that would disclose private data. This guide grants no permission to send data to other services, fetch packages, configure automation, publish, deploy or save new skills.
"""


def splice(body, a, b, t):
    if body.count(a) != 1:
        raise ValueError(f"Expected one section {a!r}")
    x = body.index(a)
    y = body.index(b, x + len(a)) if b else len(body)
    return body[:x] + t.rstrip() + "\n\n" + body[y:]


def adjust(key, s):
    if key == "continuous-learning":
        types = s[s.index("## Pattern Types") : s.index("## Hook Setup")]
        s = (
            """# Continuous learning

When asked, identify a reusable technique from the current conversation or a sanitized example provided by the user. Work only from what is already in context. Do not read transcript files or search other sessions.

"""
            + types
            + """## Manual review

1. Identify the problem, the successful change and how it was verified.
2. Separate a general technique from project-specific details. Remove private names, identifiers, paths and real data.
3. Draft a short note in the conversation with a title, when to use it, the steps, a synthetic example and one limitation.
4. State when the example is too specific or too sensitive to reuse. Leave the note unsaved unless the user explicitly requests saving it.
"""
        )
    if key == "strategic-compact":
        s = splice(
            s,
            "## How It Works",
            None,
            """## Manual check

Identify whether exploration, planning, implementation or verification just finished. If the work is still in progress, explain what context would be lost. At a clean boundary, draft a short handoff with the goal, user decisions, completed checks, unresolved questions and next step. Use existing conversation context only. Let the user decide whether to compact. This version has no counter, timer or background process.""",
        )
    if key == "eval-harness":
        s = s.replace(
            "Use Claude to evaluate open-ended outputs:",
            "Apply this rubric within the current conversation to sanitized outputs. Keep project data away from outside graders.",
        )
        s = splice(
            s,
            "## Integration Patterns",
            "## Best Practices",
            """## Local workflow

Define the cases, run the relevant local checks, then report results and remaining gaps. Use synthetic examples and aggregate metrics. Keep raw outputs out of the report. If the user wants to save a suite, use the existing project test conventions.""",
        )
        s = (
            s.replace("Run: /eval check add-authentication", "Run the defined checks with local test doubles.")
            .replace(
                'npm test -- --testPathPattern="auth" && echo "PASS" || echo "FAIL"',
                "Run the local authentication tests and record their exit status.",
            )
            .replace(
                'npm run build && echo "PASS" || echo "FAIL"',
                "Run the local build and record its exit status.",
            )
            .replace('npm test -- --testPathPattern="existing"', "[Run existing local regression tests]")
            .replace("```bash", "```text")
        )
    if key == "verification-loop":
        s = splice(
            s,
            "### Phase 1: Build Verification",
            "### Phase 6: Diff Review",
            r"""### Phase 1. Build

Inspect the existing build task and its prerequisites. Use the project's local build in an isolated environment. Record its actual exit status and a sanitized diagnostic if it fails. Distinguish build errors from missing tools.

### Phase 2. Type checking

Use the local compiler or type checker with the project's configuration. Summarize error counts and affected modules. Skip any missing checker instead of fetching it.

### Phase 3. Lint

Use the configured local lint task without autofixes. Record affected files and rule IDs.

### Phase 4. Tests

Run the relevant local test suite once. Report passed, failed, skipped and coverage when available. Compare against the project's target, using 80% as a suggested baseline if none exists.

### Phase 5. Security

Use a local scanner with redaction enabled. For a lightweight check in a Git project, the following commands report only counts per tracked file. They can miss secrets and produce false positives. Never print matching lines.

```bash
git grep -I -c -i -E 'sk-|api[_-]?key' -- '*.ts' '*.tsx' '*.js' '*.jsx'
git grep -I -c -F 'console.log' -- '*.ts' '*.tsx' '*.js' '*.jsx'
```

Treat exit status 1 as no matches and larger values as errors. Do not include raw matches in any response.""",
        )
        s = splice(
            s,
            "## Continuous Mode",
            None,
            "## Checkpoints\n\nRepeat only when requested or after a relevant change in the current task. Do not schedule background checks.",
        )
        s = s.replace("git diff HEAD~1 --name-only", "git diff --name-only --cached")
    if key == "tdd-workflow":
        s = splice(
            s,
            "## Continuous Testing",
            "## Best Practices",
            """## Local test runs

Use the project's existing one-shot test and lint tasks with external calls mocked. Keep coverage, browser traces, videos, screenshots and test reports local. Summarize failures without including sensitive inputs.""",
        )
    if key == "project-guidelines-example":
        s = splice(
            s,
            "Based on a real production application",
            "## Architecture Overview",
            "Use the following stack only as an example. Derive actual guidance from the current project. Replace private identifiers with synthetic placeholders.",
        )
        s = splice(
            s,
            "### Claude AI Integration",
            "### Custom Hooks",
            """### Structured model output

Define a typed response schema. Validate output at the boundary. Demonstrate the contract with synthetic inputs and a local stub. Keep application data out of third-party prompts.""",
        )
        s = splice(
            s,
            "### Deployment Commands",
            "## Critical Rules",
            """### Deployment documentation

Describe the release process for maintainers. Show configuration names and placeholder values only. Keep deployment separate from the documentation task.""",
        )
        s = splice(
            s,
            "## Related Skills",
            None,
            "## Related skills\n\nSee the ECC guides on coding standards, backend patterns, frontend patterns and test-driven development.",
        )
        s = s.replace("error: String(error)", "error: 'Request failed'")
    if key == "security-review":
        s = splice(
            s,
            "#### Regular Updates",
            "## Security Testing",
            """#### Local dependency review

Inspect manifest and lockfile changes against the project's approved dependency list. Check for a recent local advisory database or an existing security report. Mark vulnerability status unknown if these sources are unavailable. Registry-based audits may submit private package names and versions. Keep the review local. Report recommended changes separately from any update or deployment.""",
        )
        s = splice(
            s,
            "### Automated Security Tests",
            "## Pre-Deployment Security Checklist",
            """### Local checks

Use isolated local test doubles with synthetic accounts. Check that missing authentication, missing authorization and invalid inputs are rejected. Exercise rate-limit decisions with a stub clock and counters. Record only the expected outcome and the observed status.""",
        )
        s = splice(
            s,
            "#### Logging",
            "#### Verification Steps",
            """#### Logging and errors

Log only an approved event code and an opaque correlation ID. Omit request bodies, identity details, tokens, payment data, raw error objects and stack traces. Return a generic error to clients. Use synthetic fixtures to check that sensitive fields never appear in either output.""",
        )
        s = splice(s, "## Resources", None, "") if "\n## Resources\n" in s else s
        s = (
            s.replace("Detailed errors only in server logs", "Only redacted diagnostics in server logs")
            .replace("errors: error.errors", "errors: ['Invalid input']")
            .replace("Before ANY production deployment:", "Use the checks relevant to the reviewed project.")
        )
    if key == "clickhouse-io":
        s = splice(
            s,
            "### Bulk Insert (Recommended)",
            "### Streaming Insert",
            """### Bulk inserts

Batch validated rows with the client's structured insert API. Use explicit column mappings and bound parameters. Do not interpolate values into SQL. Use synthetic data and a local test instance for examples.""",
        )
        s = splice(
            s,
            "### Change Data Capture (CDC)",
            "## Best Practices",
            """### Change data capture

Define a small event schema that includes only approved fields. Filter out sensitive columns at the source. Test with a local fixture before designing any cross-system transfer.""",
        )
        s = s.replace("    query_id,\n    user,\n    query,\n", "    normalized_query_hash,\n").replace(
            "// Run periodically\nsetInterval(etlPipeline, 60 * 60 * 1000)  // Every hour",
            "// Use synthetic fixtures and a local test sink.",
        )
    if key == "backend-patterns":
        s = splice(
            s,
            "### Structured Logging",
            None,
            """### Structured logging

Use fixed event names, a generated correlation ID and a status code. Allowlist fields before writing a log. Omit raw error objects, complete URLs, credentials, request content and personal data.""",
        )
        s = (
            s.replace("console.error('Unexpected error:', error)", "console.error('Unexpected server error')")
            .replace("console.error('Job failed:', error)", "console.error('Job failed')")
            .replace("details: error.errors", "details: ['Invalid input']")
            .replace(
                "const embedding = await generateEmbedding(query)",
                "const embedding = await generateLocalEmbedding(query)",
            )
        )
    if key in ["coding-standards", "frontend-patterns"]:
        s = (
            s.replace("console.error('Fetch failed:', error)", "console.error('Fetch failed')")
            .replace("console.error('Failed:', err)", "console.error('Fetch failed')")
            .replace(
                "console.error('Error boundary caught:', error, errorInfo)",
                "console.error('Component render failed')",
            )
            .replace("details: error.errors", "details: ['Invalid input']")
        )
    return s


def build(source, destination, selected):
    for key, (label, description) in GUIDES.items():
        name = "ecc-" + key
        if name not in selected:
            continue
        raw = (source / "skills" / key / "SKILL.md").read_text()
        body = raw.split("\n---\n", 1)[1].lstrip() if raw.startswith("---\n") else raw
        title, rest = adjust(key, body).strip().split("\n", 1)
        folder = destination / name
        (folder / "agents").mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"""---
name: {name}
description: {json.dumps(description)}
disable-model-invocation: true
metadata:
  upstream: "WorldFlowAI/everything-claude-code"
  revision: "{REVISION}"
---

{title}

{LOCAL_USE}
{rest.strip()}
""")
        (folder / "agents/openai.yaml").write_text(f"""interface:
  display_name: {json.dumps("ECC " + label)}
  short_description: {json.dumps(description)}
  default_prompt: "Use ${name} for this task within the current project scope."
policy:
  allow_implicit_invocation: true
""")
