<div align="center">

# EverResearch

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![PyPI](https://img.shields.io/pypi/v/ever-research?label=PyPI&logo=python&logoColor=white)](https://pypi.org/project/ever-research/)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Compatible-blue)](plugins/agent-plugin/)
[![Skills.sh](https://img.shields.io/badge/Skills.sh-16%20skills-171717?logo=vercel&logoColor=white)](https://skills.sh/opensae/everresearch)
[![Checks](https://github.com/OpenSAE/EverResearch/actions/workflows/install-smoke.yml/badge.svg)](https://github.com/OpenSAE/EverResearch/actions/workflows/install-smoke.yml)
[![npm installer](https://img.shields.io/badge/npm-Installer-CB3837?logo=npm&logoColor=white)](plugins/installer/)

[中文](README.zh-CN.md)

</div>

**A research workspace for AI agents**

EverResearch helps AI agents understand research codebases, develop reusable components, run and verify experiments, and preserve what you learn. Keep working in your own repository with your existing environments and computing resources.

![EverResearch organizes a research project into reusable components](src/assets/pictures/banner.png)

## Highlights

- **Understand a project.** Trace how a paper’s ideas connect or follow a training command through the code with interactive maps.
- **Organize an existing repository.** Preview changes, identify dependencies and check that the original commands still work.
- **Extend a pipeline.** Add datasets, model variants, tasks and configurations that share the same training or evaluation code.
- **Verify a run.** Check the environment, inputs and effective settings before running the project’s own checks.
- **Reproduce results.** Keep configurations with outputs and record what changed, what failed and what to try next.
- **Work across agents.** Use the same project with different agents, connected to a shared installation or maintained offline.

<a id="install"></a>

## Quick Start

| Agent | Installation |
| --- | --- |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/codex-color.svg" alt="" width="18" height="18"> Codex | [Codex plugin](plugins/codex-plugin/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/claude-color.svg" alt="" width="18" height="18"> Claude Code, Claude Cowork and web | [Claude plugin](plugins/claude-plugin/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/cursor.svg" alt="" width="18" height="18"> Cursor | [Cursor plugin](plugins/cursor-plugin/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/githubcopilot.svg" alt="" width="18" height="18"> GitHub Copilot CLI | [Install guide](plugins/agent-plugin/#install-in-github-copilot-cli) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/gemini-color.svg" alt="" width="18" height="18"> Gemini CLI | [Gemini extension](plugins/gemini-extension/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/qwen-color.svg" alt="" width="18" height="18"> Qwen Code | [Install guide](plugins/agent-plugin/#install-in-qwen-code) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/deepseek-color.svg" alt="" width="18" height="18"> DeepSeek Harness | [DeepSeek plugin](plugins/deepseek/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/opencode.svg" alt="" width="18" height="18"> OpenCode | [OpenCode plugin](plugins/opencode/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/openclaw-color.svg" alt="" width="18" height="18"> OpenClaw | [OpenClaw plugin](plugins/openclaw/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/vercel.svg" alt="" width="18" height="18"> Skills CLI | [Install guide](plugins/agent-plugin/#install-with-the-skills-cli) · [Skills.sh](https://skills.sh/opensae/everresearch) |

**Terminal.** Install the published wheel from GitHub Releases with Python 3.11–3.13.

```bash
uv tool install --upgrade https://github.com/OpenSAE/EverResearch/releases/download/v0.4.0/ever_research-0.4.0-py3-none-any.whl
rh --version
rh doctor
```

Offline installers are available on [GitHub Releases](https://github.com/OpenSAE/EverResearch/releases/latest).

### Start with a read-only preview

Replace `./MyProject` with your checkout. The first command reports the current layout and suggested changes. For CI, use `--strict` for a pass/fail check or `--json` for structured output.

```sh
rh projects project check ./MyProject --onboarding
```

After reviewing the plan, run `rh projects setup-maintenance ./MyProject --online` to register the project. First setup writes maintenance files and [backs up selected originals](src/harness/projects/README.md#online-and-offline-maintenance). For a new standalone project, omit `--online`.

## What You Can Ask Your Agent

| Goal | Example request |
| --- | --- |
| Understand a repository | Map the training entry point, data loader and model. Link each step to its source. |
| Adopt a project | Propose a layout and verification plan. Wait for my approval before editing. |
| Develop a model | Add a variant and keep the original model as a baseline. |
| Add data | Connect this dataset to training and evaluation. Check that the splits stay separate. |
| Run a baseline | Check the environment and configuration, then run the baseline. |
| Reproduce a result | Rerun the baseline from its saved configuration and compare the metrics. |
| Review experiments | Which run had the best validation score on this split? Show the settings that differed. |
| Keep a research note | Record the evidence, failed attempts and next hypothesis for this experiment. |

## How It Works

The agent reads the project’s `AGENTS.md` and uses its maintenance launcher to register work and check results. Specialized skills guide each change. The project keeps its own code, commands and outputs. A typical layout looks like this.

```text
MyProject/
├── base/           # Shared code and entry points
├── datasets/       # Data loading and preprocessing
├── models/         # Models and variants
├── tasks/          # Training, evaluation and analysis
├── conf/           # Experiment settings
├── experiment/     # Run records and results
├── scripts/        # Standalone tools
├── tests/          # Project tests
└── doc/            # Research notes and documentation
```

## Research Workflow

Suppose you want to test a new model variant.

1. **Establish a baseline.** Run the original command and record the dataset split, metric and settings.
2. **Change one variable.** Register the variant in the same task and keep the evaluation settings fixed.
3. **Verify the run.** Run the project’s precheck. Read native outputs with its result reader. For EverResearch records, run `rh projects experiment check ./MyProject` to check the saved files.
4. **Review the evidence.** Compare scores on the same split, link the run records and save any open questions. Rerun the key configuration before reporting a result.

For host enforcement, configure `rh guard` in a dedicated agent environment. Supervised research runs require Linux with Landlock ABI 3 or newer and an approved research policy. See [operations and recovery](src/harness/projects/operations.md).

## Research Skills

The agent selects from 16 skills based on the task. Start with `maintain-project` for work that spans several components.

| Task | Skills |
| --- | --- |
| Connect a project and check its environment | [`maintain-project`](.agents/skills/maintain-project/SKILL.md) · [`maintain-env`](.agents/skills/maintain-env/SKILL.md) |
| Trace shared code, dependencies and entry points | [`maintain-base`](.agents/skills/maintain-base/SKILL.md) · [`maintain-code`](.agents/skills/maintain-code/SKILL.md) |
| Build components and configure tasks | [`maintain-dataset`](.agents/skills/maintain-dataset/SKILL.md) · [`maintain-model`](.agents/skills/maintain-model/SKILL.md) · [`maintain-task`](.agents/skills/maintain-task/SKILL.md) · [`maintain-conf`](.agents/skills/maintain-conf/SKILL.md) |
| Run experiments and preserve findings | [`maintain-experiment`](.agents/skills/maintain-experiment/SKILL.md) · [`maintain-knowledge`](.agents/skills/maintain-knowledge/SKILL.md) |
| Map papers and code interactively | [`extract-structure`](.agents/skills/extract-structure/SKILL.md) |
| Work with repositories, datasets and Spaces | [`maintain-github`](.agents/skills/maintain-github/SKILL.md) · [`maintain-huggingface`](.agents/skills/maintain-huggingface/SKILL.md) |
| Maintain tests and docs, try ideas and evaluate skills | [`maintain-optional`](.agents/skills/maintain-optional/SKILL.md) · [`maintain-tmp`](.agents/skills/maintain-tmp/SKILL.md) · [`maintain-skill`](.agents/skills/maintain-skill/SKILL.md) |

## Examples

### SAM2 before and after

Compare the [upstream repository](https://github.com/facebookresearch/sam2) with the [SAM2 template](src/harness/projects/templates/sam2/). The template keeps the upstream implementation in `third_party/` and separates data adapters, model settings and tasks. The two columns show selected paths independently.

| Upstream SAM2 | EverResearch template |
| --- | --- |
| `sam2/` | `base/` |
| `training/` | `conf/` |
| `sav_dataset/` | `datasets/` |
| `checkpoints/` | `models/` |
| `tools/` | `tasks/` |
| `notebooks/` | `scripts/` |
| | `third_party/` |

### ExtractStructure

Ask the agent to map how attention connects to the encoder and decoder in *Attention Is All You Need*. The [skill](.agents/skills/extract-structure/SKILL.md) generates an interactive map. This screenshot previews the result.

![Paper structure map](.agents/skills/extract-structure/assets/screenshots/attention-paper-structure.png)

<a id="research-projects"></a>

## Project Templates

Browse 21 [project templates and maintenance records](src/harness/projects/templates/README.md). Check each project’s instructions for required data, weights and hardware.

| Project | Research area |
| --- | --- |
| [CUB-200](src/harness/projects/templates/cub/) | Fine-grained image classification |
| [Depth Anything 3](src/harness/projects/templates/depth_anything_3/) | Depth estimation |
| [FastVLM](src/harness/projects/templates/fastvlm/) | Efficient vision-language modeling |
| [FlagEmbedding](src/harness/projects/templates/flag_embedding/) | Text embeddings and retrieval |
| [LightEval](src/harness/projects/templates/light_eval/) | Language model evaluation |
| [LLMLingua](src/harness/projects/templates/llmlingua/) | Prompt compression and LLM efficiency |
| [RF-DETR](src/harness/projects/templates/rf_detr/) | Object detection |
| [SAM2](src/harness/projects/templates/sam2/) | Image and video segmentation |
| [VGGT](src/harness/projects/templates/vggt/) | 3D visual geometry |
| [CogVideoX](src/harness/projects/templates/cogvideox/) | Text-, image-, and video-conditioned generation |
| [CoTracker3](src/harness/projects/templates/cotracker/) | Point tracking and video benchmarks |
| [Depth Anything V2](src/harness/projects/templates/depth_anything_v2/) | Relative and metric depth, point clouds, and benchmark scoring |
| [DINOv2](src/harness/projects/templates/dinov2/) | Self-supervised visual features and dense prediction |
| [LeRobot](src/harness/projects/templates/lerobot/) | Robot imitation learning, simulation, and policy serving |
| [Whisper](src/harness/projects/templates/whisper/) | Speech recognition, translation, and timestamps |
| [NanoChat](src/harness/projects/templates/nanochat/) | Tokenizer training and language model pretraining |
| [TRL](src/harness/projects/templates/trl/) | Language model fine-tuning, preference optimization, and reinforcement learning |
| [Reasoning Gym](src/harness/projects/templates/reasoning_gym/) | Verifiable reasoning tasks and language model evaluation |
| [Ai2 Safety Eval](src/harness/projects/templates/ai2_safety_eval/) | Model safety classification and refusal evaluation |
| [MathVista](src/harness/projects/templates/math_vista/) | Visual mathematical reasoning with local generation and scoring |
| [AgentFlow](src/harness/projects/templates/agentflow/) | Tool-assisted inference, response replay and Flow-GRPO training prechecks |

For a training example, see [CUB-200](src/harness/projects/templates/cub/) or download BirdStudy from [GitHub Releases](https://github.com/OpenSAE/EverResearch/releases/latest).

## Documentation and Contributing

- [Agent plugins](plugins/) · [CLI and npm installer](plugins/installer/) · [Build from source and optional MCP integration](src/harness/utils/release/README.md)
- [Project guide](src/harness/projects/README.md) · [Operations and recovery](src/harness/projects/operations.md)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Citation](CITATION.cff) · [GitHub Issues](https://github.com/OpenSAE/EverResearch/issues)

<a id="uninstall"></a>

[Upgrade or uninstall EverResearch](src/harness/projects/installation.md)

## Roadmap

We plan to compare experiment settings and results side by side, improve onboarding reports with more real repositories and keep testing installation across agents.

## License

EverResearch is released under the [Apache 2.0 License](LICENSE). Included third-party components retain their respective licenses.
