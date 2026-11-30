## Maintain this checkout

For a maintenance request, including read-only planning, **open this project's maintenance guide and the matching skill before reading project files or choosing a general-purpose skill**. The user's intended change determines the route. A missing configuration, run record, or implementation is something to investigate after reading the skill.

1. From the project root, run `python -IS .everresearch/maintain.py status`. This read-only command reports the mode and the guide path. Open the reported central guide in online mode or the [offline guide](.everresearch/offline/operations.md) in offline mode.
2. Use the guide's task table to choose and open the corresponding `SKILL.md`. For a request to read instructions, stop after reading the relevant guidance and reporting the files.

For a walkthrough or diagram of this codebase, use the guide's `extract-structure` entry to analyze the source and its relationships. Presentation tools can render that analysis after the source walkthrough. For a change to a reusable setting or default, use `maintain-conf`. For reproducing a run or reading its results, use `maintain-experiment`, including when you still need to locate the earlier run.

If `.everresearch/mode.toml` is missing and the user authorized EverResearch setup, run `rh projects setup-maintenance . --online` for online maintenance or `rh projects setup-maintenance .` for a standalone checkout. An older `mode.json` needs a current mode selection. If status reports a connection or mode error, report it before work that needs the guide. Use the user's selected mode.

For an authorized structure check, run `python -IS .everresearch/maintain.py check` from the project root. Use the project's own entry points to install, run tasks, and read their results.
