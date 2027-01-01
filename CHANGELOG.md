# Changelog

This file records user-facing changes to EverResearch. See [GitHub Releases](https://github.com/OpenSAE/EverResearch/releases) for published installers and checksums.

## 0.4.0

- Register agent operations with the project launcher. Review scoped reads, writes, backups, commands and completion in the operation log.
- Select approved research profiles by input or task. Capture source, configuration, runtime details and output hashes for successful and failed runs.
- Inspect NumPy and HDF5 schemas, verify archived outputs, and recover a working copy for further analysis.
- Move existing products with a checked migration plan. Check each historical project independently under assets/history/.
- Upgrade existing projects with `rh projects setup-maintenance <path>`. Review preserved files before continuing. Supervised computation requires a trusted research policy and Linux Landlock support.

## 0.3.2

- Add the eight-dimension answering guide to project maintenance and agent plugins.
- Put the request-to-skill table first in the maintenance guide.

- Keep terminal and plugin project checks on the runtime selected during connection.
- Set up projects in `.everresearch/` and retain support for previously selected modes.
- Check active source without counting ignored artifacts. Recognize registered model and dataset identifiers.
- Route agents to the instructions needed by the current task and provide independent goal verification.
- Build public CLI and plugin packages from the same audited source.

- Report project root naming as a suggestion, independently of structural acceptance.
- Back up project files once before first maintenance setup. Prioritize source and documentation within 200 MB, inventory data and media without copying them, and reuse the first backup on retries.
- Require the project maintenance mode file before specialist skills apply EverResearch rules to project edits.
- Document how to uninstall EverResearch and remove it from a project.

## 0.3.1

- Add `rh projects project status <path>` to report whether EverResearch maintenance is active and ready to use.
- Check the project's maintenance status before applying EverResearch rules to edits. Keep read-only inspection and onboarding plans available before setup.

## 0.3.0

- Show a read-only onboarding report for a first project check and keep showing onboarding progress while a configured project still has layout fixes. The report identifies likely model and dataset code.
- **Automation:** use `rh projects project check --strict <path>` or `--json` in scripts and CI that rely on the exit code. The default onboarding report exits 0 when the report is generated, even if the project still needs changes.
- Use the EverResearch name in the CLI and write plain-English project guidance when setting up maintenance.
- Add a lightweight example that reproduces an experiment from its recorded configuration.
- Check the published package on Linux, macOS, and Windows.

## 0.2.3

- Ship installer archives as GitHub Release downloads and verify the runtime checksum before the first use of a plugin installed from GitHub.

## 0.2.1

- Add support for Python 3.13.
