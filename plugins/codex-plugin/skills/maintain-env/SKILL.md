---
name: maintain-env
description: Select, inspect, isolate, change and recover a research runtime. Use for Python or R, dependencies, devices, scratch storage, data roots, caches and environment handoffs before execution or recovery.
---

# Manage research environments

## Purpose and main function

Keep the intended interpreter, dependency set, devices, input paths and writable storage aligned with the actual job. Preserve other users' environments and make the run reproducible.

## Scope of application

Use with the owner skill during setup, compute preflight, execution, environment changes, troubleshooting, recovery and handoff. For text-only work or reading existing reports, use the responsible skill directly. Keep machine paths in resource bindings and task-specific exceptions in the project's environment documentation.

## Establish the effective environment

1. Read project AGENTS.md alone. Use the launcher for status, guide and begin with maintain-env and the responsible skill. Use scoped reads for the dependency list, task notes and previous run identity. Record the purpose, exact commands, destinations and verification before changing anything. Use a read-only registration for discovery.
2. Compare the project binding and documented task-specific interpreter to the actual process and its children. Check executable paths, essential package versions, external runtimes, device allocation and memory, storage capacity, working directory, data identity and cache compatibility. A missing or conflicting binding needs diagnosis before dependent work. Use the documented dedicated environment for an exception. Keep resource selection in the public project entry point.
3. Verify with a bounded real input through that entry point. Check actual device use, write access in approved output directories and downstream readers. Record non-sensitive fields only. Keep secrets and full environment dumps out of artifacts. Reference this evidence for unchanged stages. Recheck affected fields after a change, restart or handoff.

## Control changes and recovery

- Installing dependencies, downloading, changing bindings, using shared resources and deleting files each require applicable authorization. Prefer an existing compatible runtime. Isolate incompatible versions. Keep the original interpreter usable. Before an authorized change preserve the previous binding, package sources, versions and rebuild or rollback procedure. Verify restoration in a separate copy when appropriate.
- Give each attempt its own run directory. Preserve previous checkpoints, inputs and unrelated work. Confirm a cache matches the data, training split and preprocessing version before reuse. Track scratch paths and remove only owned disposable state within authorization. Avoid source-tree backup files.
- Use the registered execution tool and keep monitoring. Use progress ID for a running command and stop ID for an authorized cancellation. Wait for an exit record. Confirm resource release and record the reason for any failure. Respect time and attempt budgets including failed starts. Do not redirect to an unregistered command after a denial.
- On interruption, coordinate with maintain-experiment to validate disk state and identify restored model, optimizer, counters and randomness. Distinguish a warm start from full resumption. Continue independent authorized work. Report concrete blockers, environment differences and unverified claims.

## Completion

Reconcile observed processes, input and output identities, final environment differences and recoverable state. Reference them in the run record under experiment/. The project owns dependency declarations, maintain-base owns argument and interpreter propagation, maintain-project owns resource binding and user change protection, and maintain-experiment owns monitoring and run recovery.

## Profile checks for supervised research

Read the profile printed by a discovery registration with maintain-env and maintain-experiment. Check the bound executable, packages, input digests, component identities, device and time budget. Record any additional system dependencies separately. The launcher probes the interpreter and declared packages before starting and records the available disk space and device assignment in metadata/config.json. Verify observed device use with project evidence. On mismatch stop and request trusted setup. Keep environment changes outside scientific commands.

For research, discover approved bindings with `begin maintain-env maintain-experiment`. Prefer automatic routing in each literal command, for example `OUTPUT=tmp/study_runs/trial SOURCE=experiment/path/to/input.npz AUTO -B scripts/example.py`. Use a registered file or its unambiguous directory, or `STUDY=dataset/model/task`. AUTO resolves the approved Python executable. Confirm the selected profile and archive before running. Use `read ID path.npz` or `read ID path.h5ad` for structure. With maintain-experiment use `read ID RUN::` to list results, then `read ID RUN::member` using an exact listed name. This includes verified research bundles without extraction.
