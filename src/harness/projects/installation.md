# Upgrade or uninstall EverResearch

## Upgrading to 0.4.0

Run `rh projects setup-maintenance <path>` to refresh an existing project. Check the reported mode and any preserved files. Agents use the project launcher to register operations, review historical outputs and verify changes. For host enforcement configure `rh guard` in a dedicated agent environment. Supervised research on Linux requires Landlock ABI 3 or newer and an approved research policy. See [operations and recovery](operations.md).

## Uninstall

1. Remove the terminal tool with `uv tool uninstall ever-research`.
2. Remove the plugin from your agent. In Claude Code, run `/plugin uninstall ever-research@ever-research`. In other agents, use the plugin or extension manager.
3. Remove only caches exclusive to this installation. Default locations are listed below.
   - Linux: `~/.cache/ever-research`
   - macOS: `~/Library/Caches/ever-research`
   - Windows: `%LOCALAPPDATA%\ever-research\ever-research\Cache` and `%LOCALAPPDATA%\ever-research\plugin-runtime`
4. In each project you set up, do all three steps together:
   - In `AGENTS.md`, remove each EverResearch block from `<!-- everresearch:… -->` to its matching `<!-- /everresearch:… -->`. Older blocks use the `researchharness` prefix. Keep the rest of the file.
   - In `.gitignore`, delete the `# EverResearch …` comment and the `/.everresearch/…` entries that EverResearch added.
   - If you need any originals, extract them from `.everresearch/backups/initial-setup.tar.gz` first. Then delete the `.everresearch/` folder.

Older installations may still use `researchharness` in place of `ever-research` in cache paths and `.researchharness/` for project files. Check `RH_PLUGIN_CACHE_DIR` and any shared installations before deleting files. Follow the [project removal guide](../../../.agents/skills/maintain-project/references/uninstallation.md) for shared resources and registrations.
