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

**A research harness that turns AI agents into long-term research collaborators.**

EverResearch enables your AI agents to understand, organize, extend, verify, and continuously maintain scientific research projects. It makes your models, datasets, experimental pipelines, results, and scientific knowledge reusable as your research evolves.

Spend less time managing research and more time making discoveries.

![EverResearch organizes a research project into reusable components](src/assets/pictures/banner.png)

## Highlights

- **Automatic project maintenance.** Turn existing research repositories into organized, reusable projects and keep them organized as your research evolves.
- **Verified research workflows.** Check project integrity, trace dependencies, and validate models, datasets, and tasks through real execution.
- **Continuous research accumulation.** Reuse models, datasets, configurations, experimental results, and scientific knowledge across research iterations.
- **Interactive research understanding.** Explore the scientific logic of papers and the implementation structure of codebases through interactive maps.
- **Cross-agent compatibility.** Use the same research workflows across Codex, Claude, Cursor, Gemini, DeepSeek, and other supported agents.
- **Local and flexible.** Work with your existing repositories, environments, and computing resources, with both online and standalone offline maintenance.

**16 research skills · 9 agent integrations · 20 tested research project templates**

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

### What you can ask your agent to do

| Goal | Ask your agent | What you get |
| --- | --- | --- |
| Adopt a project | “Organize this research repository and verify that its existing workflows still work.” | An organized and validated research project. |
| Extend your research | “Add this dataset or model to my existing evaluation pipeline.” | Reusable components and configurations. |
| Maintain your code | “Find duplicated implementations and consolidate them into reusable components.” | Cleaner code with verified execution paths. |
| Reproduce an experiment | “Rerun the baseline from its saved configuration and compare the results.” | A new run and a metrics comparison. |
| Understand your project | “Explain how the model, dataset, and evaluation pipeline work together.” | A project-grounded explanation. |
| Understand a paper | “Generate an interactive map of this paper's methodology and key findings.” | An interactive scientific structure map. |
| Accumulate knowledge | “Preserve the useful insights from these experiments for future research.” | Organized and reusable research knowledge. |

Run `rh projects project check ./MyProject --onboarding` for a read-only preview. Scripts and CI can use `--strict` for pass/fail or `--json` for machine-readable results.

To connect a checkout online, run `rh projects setup-maintenance ./MyProject --online`. The first setup
[backs up project files locally](src/harness/projects/README.md#online-and-offline-maintenance).
Structure checks in a Git checkout cover tracked and new non-ignored files. Use the project's result
reader for its native outputs, or `rh projects experiment check ./MyProject` for EverResearch-format runs.
Run the project's original commands after reorganizing it.

## Upgrading to 0.4.0

Run `rh projects setup-maintenance <path>` to refresh an existing project. Check the reported mode and any preserved files. Agents use the project launcher to register operations, review historical outputs and verify changes. For host enforcement configure `rh guard` in a dedicated agent environment. Supervised research on Linux requires Landlock ABI 3 or newer and an approved research policy. See [operations and recovery](src/harness/projects/operations.md).

## Features

Research is a continuous process. New experiments build on previous discoveries, models evolve, and research projects accumulate both code and knowledge.

EverResearch helps AI agents maintain that continuity across the entire research lifecycle.

| Capability&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | What you can do |
| --- | --- |
| **Project&nbsp;Management** | Automatically understand, organize, and continuously maintain new or existing research projects. |
| **Component&nbsp;Management** | Integrate datasets, preprocessing pipelines, model variants, and weights as reusable research components. |
| **Experiment&nbsp;Management** | Connect configurations, execution commands, results, and artifacts to reproduce and extend previous experiments. |
| **Code&nbsp;Maintenance** | Trace component dependencies, consolidate reusable implementations, and make coordinated changes across the project. |
| **Workflow&nbsp;Verification** | Validate project structure, execution entry points, and representative workflows using real models and datasets. |
| **Structure&nbsp;Mapping** | Transform scientific papers and complex codebases into interactive maps of methods, evidence, and component relationships. |
| **Knowledge&nbsp;Management** | Accumulate scientific knowledge, research notes, and reusable insights across research iterations. |
| **Human-AI&nbsp;Collaboration** | Help agents understand research questions in context, explain scientific and engineering decisions, and communicate the evidence behind their answers. |
| **GitHub&nbsp;Publishing** | Prepare project releases and publish updates to GitHub repositories. |
| **Hugging&nbsp;Face** | Download and publish datasets, and manage Spaces using your Hugging Face account. |

## How It Works

EverResearch gives your agent a shared understanding of how a scientific project is organized. Each component has a clear responsibility, allowing new datasets, models, and experiments to fit into the same project as research progresses.

```text
YourProject/
├── base/          # Shared code and execution entry points
├── datasets/      # Data loading and preprocessing
├── models/        # Model implementations and variants
├── tasks/         # Training, evaluation, and analysis
├── conf/          # Experiment configurations
├── experiment/    # Experiment records and results
├── scripts/       # Standalone utilities
├── tests/         # Project tests
└── doc/           # Research and project documentation
```

Start from scratch or bring an existing repository. EverResearch helps your agent understand the current project before reorganizing it, preserving useful code, supported commands, and existing results.

- **Before a run** review the effective configuration and run the project’s precheck.
- **After a run** keep the configuration and outputs with the experiment, then run `rh projects experiment check ./MyProject`.
- **During a weekly review** ask your agent which experiments ran and which configuration produced the best result on your chosen metric.
- **Before submission** rerun a key result from its recorded configuration and compare the outputs.

The project remains yours. Its scientific code, execution commands, configurations, and experimental results stay within the project. EverResearch provides the shared maintenance workflows and tools.

## Research Skills

The [`maintain-project`](.agents/skills/maintain-project/SKILL.md) skill coordinates research project maintenance. It directs the agent to specialized skills according to the task rather than asking the user to manage every component separately.

| Skill | Responsibility |
| --- | --- |
| [`maintain-project`](.agents/skills/maintain-project/SKILL.md) | Whole-project understanding and maintenance |
| [`maintain-dataset`](.agents/skills/maintain-dataset/SKILL.md) | Datasets, preprocessing, and data loading |
| [`maintain-model`](.agents/skills/maintain-model/SKILL.md) | Model implementations, variants, and weights |
| [`maintain-task`](.agents/skills/maintain-task/SKILL.md) | Training, evaluation, and scientific tasks |
| [`maintain-conf`](.agents/skills/maintain-conf/SKILL.md) | Configurations and experiment parameters |
| [`maintain-env`](.agents/skills/maintain-env/SKILL.md) | Approved research environments, inputs and recovery |
| [`maintain-experiment`](.agents/skills/maintain-experiment/SKILL.md) | Experiment execution, records, and results |
| [`maintain-base`](.agents/skills/maintain-base/SKILL.md) | Shared code, resources, and execution workflows |
| [`maintain-code`](.agents/skills/maintain-code/SKILL.md) | Code dependencies and reusable implementations |
| [`maintain-knowledge`](.agents/skills/maintain-knowledge/SKILL.md) | Research knowledge and reusable insights |
| [`extract-structure`](.agents/skills/extract-structure/SKILL.md) | Interactive paper and code structure maps |
| [`maintain-github`](.agents/skills/maintain-github/SKILL.md) | GitHub project and release workflows |
| [`maintain-huggingface`](.agents/skills/maintain-huggingface/SKILL.md) | Hugging Face repositories, downloads, uploads, and Spaces |

See the [complete skill library](.agents/skills/) for additional maintenance workflows.

All agent integrations share the same research skills and core tools, so the way your projects are organized does not depend on a particular model or agent.

## Research Projects

EverResearch is designed to organize most open-source AI projects. We tested it on twenty research project templates covering computer vision, multimodal learning, retrieval, language model evaluation, and other machine learning tasks.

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

[Browse the template catalog and maintenance records](src/harness/projects/templates/README.md).

For a full training example, download BirdStudy from [GitHub Releases](https://github.com/OpenSAE/EverResearch/releases/latest) or browse its [CUB-200 template](src/harness/projects/templates/cub/).

### SAM2 before and after

Selected top-level paths from [upstream SAM2](https://github.com/facebookresearch/sam2) and the [organized template](src/harness/projects/templates/sam2/).

```text
Upstream SAM2           EverResearch SAM2 template
sam2/                   base/         Shared runtime and launchers
training/               conf/         Task and model settings
sav_dataset/            datasets/     Dataset adapters
checkpoints/            models/       Segmentation models
tools/                  tasks/        Training and inference
notebooks/              scripts/      Standalone tools
                        third_party/  Upstream implementation
```

### ExtractStructure example

![ExtractStructure map of the Attention Is All You Need paper](.agents/skills/extract-structure/assets/screenshots/attention-paper-structure.png)

## Roadmap

- Compare past experiment results alongside the settings that produced them.
- Improve the onboarding report using examples from more research repositories.
- Verify installation as agent hosts change their plugin interfaces.

Tell us which workflow would help your lab in [GitHub Issues](https://github.com/OpenSAE/EverResearch/issues).

## Documentation and Contributing

- [Contributing](CONTRIBUTING.md), [changes](CHANGELOG.md), and [software citation](CITATION.cff)
- [Agent plugins and installation](plugins/)
- [Research project organization and workflows](src/harness/projects/README.md)
- [CLI, npm installer and local usage](plugins/installer/)
- [Build from source and optional MCP integration](src/harness/utils/release/README.md)

We welcome contributions from researchers and developers. Share a research workflow, propose a reusable skill, or help bring EverResearch to another agent ecosystem through [GitHub Issues](https://github.com/OpenSAE/EverResearch/issues) and pull requests.

## Uninstall

1. Remove the terminal tool with `uv tool uninstall ever-research`.
2. Remove the plugin from your agent. In Claude Code, run `/plugin uninstall ever-research@ever-research`. In other agents, use the plugin or extension manager.
3. Delete the default cache directories:
   - Linux: `~/.cache/researchharness`
   - macOS: `~/Library/Caches/researchharness`
   - Windows: `%LOCALAPPDATA%\researchharness\researchharness\Cache` and `%LOCALAPPDATA%\researchharness\plugin-runtime`
4. In each project you set up, do all three steps together:
   - In `AGENTS.md`, remove each EverResearch block from `<!-- everresearch:… -->` to its matching `<!-- /everresearch:… -->`. Older blocks use the `researchharness` prefix. Keep the rest of the file.
   - In `.gitignore`, delete the `# EverResearch …` comment and the `/.everresearch/…` entries that EverResearch added.
   - If you need any originals, extract them from `.everresearch/backups/initial-setup.tar.gz` first. Then delete the `.everresearch/` folder.

## License

EverResearch is released under the [Apache 2.0 License](LICENSE). Included third-party components retain their respective licenses.
