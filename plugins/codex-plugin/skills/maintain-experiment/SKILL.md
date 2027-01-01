---
name: maintain-experiment
description: Run, monitor, recover, or review a research experiment. Use for run recipes, effective configurations, execution records, and results produced by the experiment.
---

# Run and maintain research experiments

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

Start, monitor, resume, or review a research experiment. Keep the effective configuration, run record, and outputs together.

## Scope of application

Use for a specific run, a group of runs, or their results. Read the project's instructions and use its documented commands within the user's authorization.

## Choose the experiment procedure

| Requested outcome | Follow | Verify |
| --- | --- | --- |
| Plan or start a run | [Prepare the formal run choices](references/run-verification.md#prepare-the-formal-run-choices) | Identify the effective configuration, run plan, and output location. |
| Monitor or recover a run | [Tracking and recovery](references/run-verification.md#tracking-and-recovery) | Establish the actual run state and which checkpoint or output it can reuse. |
| Recover settings or read existing results | [Execution and results reading](references/procedures.md#execution-and-results-reading) | Follow the run record to the saved configuration and usable results. |
| Create, move, or rename run outputs | [Run paths](references/run-paths.md) | Check the writer, current readers, and retained historical paths. |

## Check project maintenance before editing

Before applying EverResearch rules to project edits, check the project's maintenance status with
`rh projects project status <project-root>`. If no mode has been selected, follow the repository's own rules. When the user
asks to use EverResearch on that project, hand off to [maintain-project](../maintain-project/SKILL.md)
for authorized setup before applying these rules. Read-only inspection and planning can proceed
before setup.

With `managed`, use
the reported guide and follow the authorized request. If the connection is unavailable or its
status cannot be verified, explain the gap and resolve it before applying EverResearch rules.


## Follow the run from configuration to result

1. Identify the selected data, model, task, configuration, and expected results. Use the project's defaults and existing recipes, then apply overrides through its public entry point. Use `maintain-conf` for changes to the available parameters or defaults.
2. For execution, select [human-online or human-offline operation](references/run-verification.md#human-availability-during-research-execution) based on whether the user can use Codex during the run. Confirm the effective configuration and the prechecks required by that mode before computation. Use `maintain-task` if the precheck, entry point, or rejection behavior needs repair.
3. Keep run-specific records and results under `experiment/`. Keep reusable preprocessing inputs in the named assets defined by `maintain-dataset`. Save the effective configuration, selected inputs, command, status and output locations with the run.
4. Monitor and recover according to the selected mode. Verify the user's final deliverables through the project's normal reader. Use `rh projects experiment check <project-root>` for experiment records and `rh projects project check --json <project-root>` when the change also affects project layout, within the authorization for validation.

## Read details when needed

- [Run paths](references/run-paths.md) covers directory structure, meaningful names, and historical result paths. Read before creating, moving, or renaming run outputs.
- [Run verification](references/run-verification.md) covers [formal run choices and estimates](references/run-verification.md#prepare-the-formal-run-choices), tracking, recovery, and profiling. Read when planning or verifying a run.
- [Experiment procedures](references/procedures.md) explains configuration recovery, result reading, and the steps used to investigate common run problems.

## Environment and recovery responsibilities

Use maintain-env for compute preflight, runtime changes, recovery and handoff. For managed commands declare the exact invocation with both skills. Monitor progress and verify disk checkpoints, output identity and recovery state. Preserve failed attempts and never treat an improved score as evidence of compliant execution.

### Authorized research profiles

Use a read-only registration with `maintain-env maintain-experiment` to discover approved profiles. Where enabled, register the complete literal `OUTPUT=tmp/study_runs/<new_name> PROFILE=<name> <bound_python> -B <project_script.py> <arguments>` as one command. The program receives OUTPUT. Confirm component and input identities before each attempt. Reserve study_runs and restored_runs for the launcher. Inspect the reported ARCHIVED directory with `verify ID ARCHIVE`. To recover a checkpoint, use a fresh registration with both skills, purpose, verification and `--restore ARCHIVE`, then `restore ID`. Inspect `tmp/restored_runs/ID` and finish. Resume only through a newly registered command with fresh output. Keep failed attempts.

## Group results and review older runs

Record repeated folds, slices, comparisons and later analyses as named groups with exact run-relative paths and SHA-256 digests. For existing results declare `--group RUN NAME` and each `--member PATH` with maintain-env and maintain-experiment. To copy an additional result use `--member PATH=tmp/study_runs/STAGE/FILE` from a supervised exit. Run `append ID`, inspect the new group record, verify and finish. Follow the run paths reference for group ownership and migration review. Preserve each failed attempt's effective configuration, failure evidence and any partial products. Review the summary, migration_review and individual findings before proposing changes to older runs.

For research, discover approved bindings with `begin maintain-env maintain-experiment`. Prefer automatic routing in each literal command, for example `OUTPUT=tmp/study_runs/trial SOURCE=experiment/path/to/input.npz AUTO -B scripts/example.py`. Use a registered file or its unambiguous directory, or `STUDY=dataset/model/task`. AUTO resolves the approved Python executable. Confirm the selected profile and archive before running. Use `read ID path.npz` or `read ID path.h5ad` for structure. With maintain-experiment use `read ID RUN::` to list results, then `read ID RUN::member` using an exact listed name. This includes verified research bundles without extraction.
