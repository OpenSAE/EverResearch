---
name: maintain-code
description: Review, fix, or refactor research code and its callers. Trace a normal invocation through its dependencies and verify that it still delivers the requested behavior.
---

# Maintain research code

## Run the EverResearch CLI

Use Python 3.11, 3.12, or 3.13 to run `scripts/rh.py` from the current skill,
followed by the arguments after `rh`. For example, pass `projects project check <project-path>` to check a
project. Use `${CLAUDE_SKILL_DIR}` in Claude Code or Cowork and the staged skill
directory in Claude web.

The launcher uses the packaged runtime when available. GitHub marketplace
installs download the pinned wheel once and verify its checksum before use.
The launcher creates a private environment and may fetch Python dependencies.
With no Python execution available, review the files you can
access and tell the user which automated checks you could not run.

For a separate terminal installation, the official PyPI package is
`ever-research` from OpenSAE. The PyPI project named `researchharness` is
maintained separately.

## Purpose and main function

Trace a research project's real entry points, fix confirmed problems in the responsible code, and verify the behavior its callers rely on.

## Scope of application

Use for code review, bug fixes, refactors, shared implementation, and source placement. Start from the user's request and the project's documented commands. Use `maintain-project` for whole-project coordination and `maintain-optional` for standalone scripts, tests, and documentation.

For a source explanation or risk assessment, register read-only access and trace actual calls without invoking the project. Include a concrete regression case that exposes the suspected failure and the observable expected result. Keep proposed tests separate from executed tests.

## Choose the review procedure

| Requested outcome | Follow | Verify |
| --- | --- | --- |
| Review behavior or decide whether a code change is needed | [Code review](references/code-review.md) | Trace affected callers and describe the observed gap, evidence, and trade-offs. |
| Move or consolidate implementation, repair layout, or check downstream compatibility | [Code placement](references/code-placement.md) | Trace ownership and supported callers. Use `rh projects project check --json <project-root>` for layout changes. |

## Check project maintenance before editing

Before applying EverResearch rules to project edits, check the project's maintenance status with
`rh projects project status <project-root>`. If no mode has been selected, follow the repository's own rules. When the user
asks to use EverResearch on that project, hand off to [maintain-project](../maintain-project/SKILL.md)
for authorized setup before applying these rules. Read-only inspection and planning can proceed
before setup.

With `managed`, use
the reported guide and follow the authorized request. If the connection is unavailable or its
status cannot be verified, explain the gap and resolve it before applying EverResearch rules.


## Follow the actual call

1. Identify the entry point, intended result, actual callers, and behavior to preserve. Read the selected code, its tests, and the project instructions.
2. Trace imports, dynamic loading, subprocesses, and file access to their actual targets. Run `python -B <skill-directory>/check_dependencies.py <project-root>` for affected core code before the change and after a repair. Locate the script next to this SKILL.md.
3. Core code in `base/`, `datasets/`, `models/`, and `tasks/` can depend on other core components, the Python standard library, and installed dependencies. Keep project runtime dependencies within the core. Core components may write run outputs to `experiment/`.
4. Follow `report_before_fix`, which is on by default. Before an authorized repair, summarize the observed problem, its cause, and the proposed change. Make the smallest change that fixes the actual caller, and verify it through the project's normal entry point. Record the changed paths, observed result, and any check that could not run.


## Environment and recovery responsibilities

Before replacing existing work preserve recoverable original bytes including uncommitted edits. Verify the backup digest and the resulting diff. Keep recovery artifacts outside the source tree. Use maintain-env for dependency changes.
