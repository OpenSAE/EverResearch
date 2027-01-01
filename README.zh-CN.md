<div align="center">

# EverResearch

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![PyPI](https://img.shields.io/pypi/v/ever-research?label=PyPI&logo=python&logoColor=white)](https://pypi.org/project/ever-research/)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Compatible-blue)](plugins/agent-plugin/)
[![Skills.sh](https://img.shields.io/badge/Skills.sh-16%20skills-171717?logo=vercel&logoColor=white)](https://skills.sh/opensae/everresearch)
[![Checks](https://github.com/OpenSAE/EverResearch/actions/workflows/install-smoke.yml/badge.svg)](https://github.com/OpenSAE/EverResearch/actions/workflows/install-smoke.yml)
[![npm installer](https://img.shields.io/badge/npm-Installer-CB3837?logo=npm&logoColor=white)](plugins/installer/)

[English](README.md)

</div>

**面向 AI 代理的科研工作空间**

EverResearch 帮助 AI 代理理解科研代码、开发可复用组件、运行与验证实验，并记录研究发现。你可以沿用现有的代码仓库、运行环境和计算资源。

![EverResearch 将科研项目整理为可复用的组件](src/assets/pictures/banner.png)

## 核心能力

- **理解项目。** 用交互式结构图梳理论文思路，或从训练命令追踪到具体实现。
- **整理已有仓库。** 预览调整方案，梳理依赖，验证原有命令能否正常运行。
- **扩展科研流程。** 添加数据集、模型变体、任务和配置，复用已有的训练与评估代码。
- **验证运行条件。** 核对环境、输入和实际生效的参数，执行项目自带的检查。
- **复现实验。** 将配置与结果一起保存，记录改动、失败原因和下一步要验证的想法。
- **跨代理协作。** 让不同代理维护同一个项目，既可连接共享安装，也可离线维护。

<a id="install"></a>

## 快速开始

| 平台 | 安装指南 |
| --- | --- |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/codex-color.svg" alt="" width="18" height="18"> Codex | [Codex 插件](plugins/codex-plugin/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/claude-color.svg" alt="" width="18" height="18"> Claude Code、Cowork 和网页版 | [Claude 插件](plugins/claude-plugin/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/cursor.svg" alt="" width="18" height="18"> Cursor | [Cursor 插件](plugins/cursor-plugin/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/githubcopilot.svg" alt="" width="18" height="18"> GitHub Copilot CLI | [安装指南](plugins/agent-plugin/#install-in-github-copilot-cli) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/gemini-color.svg" alt="" width="18" height="18"> Gemini CLI | [Gemini 扩展](plugins/gemini-extension/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/qwen-color.svg" alt="" width="18" height="18"> Qwen Code | [安装指南](plugins/agent-plugin/#install-in-qwen-code) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/deepseek-color.svg" alt="" width="18" height="18"> DeepSeek Harness | [DeepSeek 插件](plugins/deepseek/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/opencode.svg" alt="" width="18" height="18"> OpenCode | [OpenCode 插件](plugins/opencode/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/openclaw-color.svg" alt="" width="18" height="18"> OpenClaw | [OpenClaw 插件](plugins/openclaw/) |
| <img src="https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@1.106.0/icons/vercel.svg" alt="" width="18" height="18"> Skills CLI | [安装指南](plugins/agent-plugin/#install-with-the-skills-cli) · [Skills.sh](https://skills.sh/opensae/everresearch) |

**终端。** 使用 Python 3.11–3.13，从 GitHub Releases 安装公开的 wheel。

```sh
uv tool install --upgrade https://github.com/OpenSAE/EverResearch/releases/download/v0.4.0/ever_research-0.4.0-py3-none-any.whl
rh --version
rh doctor
```

离线安装包可从 [GitHub Releases](https://github.com/OpenSAE/EverResearch/releases/latest) 下载。

### 先做只读预览

将 `./MyProject` 换成你的项目路径。下面的命令会报告当前结构和调整建议。在持续集成中，可以用 `--strict` 判断检查是否通过，用 `--json` 获取结构化结果。

```sh
rh projects project check ./MyProject --onboarding
```

查看方案后，运行 `rh projects setup-maintenance ./MyProject --online` 注册项目。首次接入会写入维护文件并[备份部分原始文件](src/harness/projects/README.md#online-and-offline-maintenance)。新项目如需独立离线维护，可省略 `--online`。

## 可以交给代理的任务

| 目标 | 示例指令 |
| --- | --- |
| 理解仓库 | 画出训练入口、数据加载器和模型之间的关系，标出每一步对应的源码。 |
| 接入项目 | 提出目录调整方案和验证步骤，等我确认后再改。 |
| 开发模型 | 增加一个模型变体，保留原始模型作为基线。 |
| 添加数据 | 把这个数据集接入训练和评估流程，检查不同数据划分之间有没有重叠。 |
| 运行基线 | 检查环境和配置，然后运行基线实验。 |
| 复现结果 | 用保存的配置重跑基线，对比各项指标。 |
| 分析实验 | 在同一数据划分下，哪次运行的验证分数最高？列出有差异的参数。 |
| 积累知识 | 记录这次实验的证据、失败尝试和下一个待验证的假设。 |

## 工作原理

代理读取项目的 `AGENTS.md`，通过维护入口登记操作并核对结果，再按任务选用对应的技能。代码、运行命令和实验结果都保留在项目中。下面是一种典型布局。

```text
MyProject/
├── base/           # 共享代码和运行入口
├── datasets/       # 数据加载与预处理
├── models/         # 模型和变体
├── tasks/          # 训练、评估与分析
├── conf/           # 实验配置
├── experiment/     # 运行记录和结果
├── scripts/        # 独立工具
├── tests/          # 项目测试
└── doc/            # 研究笔记和项目文档
```

## 科研工作流程

以验证一个新模型变体为例。

1. **建立基线。** 运行原始命令，记录数据划分、指标和参数。
2. **控制变量。** 把变体接入同一个任务，保持评估设置一致。
3. **验证运行。** 执行项目预检。原生结果使用项目自带的读取工具，EverResearch 格式的记录可用 `rh projects experiment check ./MyProject` 检查保存的文件。
4. **复核证据。** 在同一数据划分上比较分数，关联运行记录，写下待解决的问题。报告结果前，用关键配置再跑一次。

如需宿主环境强制执行操作限制，请在独立代理环境中配置 `rh guard`。受管科研运行需要支持 Landlock ABI 3 或更高版本的 Linux 和已批准的运行策略。详见[操作与恢复说明](src/harness/projects/operations.md)。

## 科研技能

代理会按任务选用 16 项技能中的一项或多项。跨组件工作由 `maintain-project` 协调。

| 任务 | 技能 |
| --- | --- |
| 接入项目、核对环境 | [`maintain-project`](.agents/skills/maintain-project/SKILL.md) · [`maintain-env`](.agents/skills/maintain-env/SKILL.md) |
| 追踪共享代码、依赖与入口 | [`maintain-base`](.agents/skills/maintain-base/SKILL.md) · [`maintain-code`](.agents/skills/maintain-code/SKILL.md) |
| 开发组件、配置任务 | [`maintain-dataset`](.agents/skills/maintain-dataset/SKILL.md) · [`maintain-model`](.agents/skills/maintain-model/SKILL.md) · [`maintain-task`](.agents/skills/maintain-task/SKILL.md) · [`maintain-conf`](.agents/skills/maintain-conf/SKILL.md) |
| 运行实验、保存研究发现 | [`maintain-experiment`](.agents/skills/maintain-experiment/SKILL.md) · [`maintain-knowledge`](.agents/skills/maintain-knowledge/SKILL.md) |
| 生成论文和代码的交互式结构图 | [`extract-structure`](.agents/skills/extract-structure/SKILL.md) |
| 管理仓库、数据集和 Spaces | [`maintain-github`](.agents/skills/maintain-github/SKILL.md) · [`maintain-huggingface`](.agents/skills/maintain-huggingface/SKILL.md) |
| 维护测试与文档、临时探索、评估技能 | [`maintain-optional`](.agents/skills/maintain-optional/SKILL.md) · [`maintain-tmp`](.agents/skills/maintain-tmp/SKILL.md) · [`maintain-skill`](.agents/skills/maintain-skill/SKILL.md) |

## 使用示例

### SAM2 整理前后

对照[上游仓库](https://github.com/facebookresearch/sam2)和 [SAM2 模板](src/harness/projects/templates/sam2/)。模板将上游实现保留在 `third_party/`，并分别组织数据适配器、模型设置和任务。下表两列独立列举部分路径。

| 上游 SAM2 | EverResearch 模板 |
| --- | --- |
| `sam2/` | `base/` |
| `training/` | `conf/` |
| `sav_dataset/` | `datasets/` |
| `checkpoints/` | `models/` |
| `tools/` | `tasks/` |
| `notebooks/` | `scripts/` |
| | `third_party/` |

### ExtractStructure

让代理画出《Attention Is All You Need》中注意力机制与编码器、解码器之间的联系。[这项技能](.agents/skills/extract-structure/SKILL.md)会生成交互式结构图，下图是结果截图。

![论文结构图](.agents/skills/extract-structure/assets/screenshots/attention-paper-structure.png)

<a id="research-projects"></a>

## 项目模板

浏览 21 个[项目模板和维护记录](src/harness/projects/templates/README.md)。各项目所需的数据、权重与硬件请参阅对应的项目说明。

| 项目 | 研究方向 |
| --- | --- |
| [CUB-200](src/harness/projects/templates/cub/) | 细粒度图像分类 |
| [Depth Anything 3](src/harness/projects/templates/depth_anything_3/) | 深度估计 |
| [FastVLM](src/harness/projects/templates/fastvlm/) | 高效视觉语言推理 |
| [FlagEmbedding](src/harness/projects/templates/flag_embedding/) | 文本向量与检索 |
| [LightEval](src/harness/projects/templates/light_eval/) | 语言模型评估 |
| [LLMLingua](src/harness/projects/templates/llmlingua/) | 提示词压缩 |
| [RF-DETR](src/harness/projects/templates/rf_detr/) | 目标检测 |
| [SAM2](src/harness/projects/templates/sam2/) | 图像和视频分割 |
| [VGGT](src/harness/projects/templates/vggt/) | 三维视觉几何 |
| [CogVideoX](src/harness/projects/templates/cogvideox/) | 文本、图像和视频条件下的视频生成 |
| [CoTracker3](src/harness/projects/templates/cotracker/) | 视频点跟踪与评测 |
| [Depth Anything V2](src/harness/projects/templates/depth_anything_v2/) | 相对与公制深度、点云和基准评测 |
| [DINOv2](src/harness/projects/templates/dinov2/) | 自监督视觉特征与密集预测 |
| [LeRobot](src/harness/projects/templates/lerobot/) | 机器人模仿学习、仿真与策略服务 |
| [Whisper](src/harness/projects/templates/whisper/) | 语音识别、翻译和时间戳 |
| [NanoChat](src/harness/projects/templates/nanochat/) | 分词器训练与语言模型预训练 |
| [TRL](src/harness/projects/templates/trl/) | 语言模型微调、偏好优化与强化学习 |
| [Reasoning Gym](src/harness/projects/templates/reasoning_gym/) | 可自动判分的推理任务与语言模型评测 |
| [Ai2 Safety Eval](src/harness/projects/templates/ai2_safety_eval/) | 模型安全分类与拒答评测 |
| [MathVista](src/harness/projects/templates/math_vista/) | 视觉数学推理、本地生成与评分 |
| [AgentFlow](src/harness/projects/templates/agentflow/) | 工具辅助推理、响应回放和 Flow-GRPO 训练预检 |

训练示例见 [CUB-200](src/harness/projects/templates/cub/)，也可从 [GitHub Releases](https://github.com/OpenSAE/EverResearch/releases/latest) 下载 BirdStudy。

## 文档与贡献

- [代理插件](plugins/) · [命令行与 npm 安装器](plugins/installer/) · [源码构建与可选 MCP 集成](src/harness/utils/release/README.md)
- [项目指南](src/harness/projects/README.md) · [操作与恢复](src/harness/projects/operations.md)
- [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md) · [引用信息](CITATION.cff) · [GitHub Issues](https://github.com/OpenSAE/EverResearch/issues)

<a id="卸载"></a>

[升级或卸载 EverResearch](src/harness/projects/installation.zh-CN.md)

## 后续计划

我们计划支持并排比较实验设置与结果，结合更多真实仓库改进接入报告，并持续测试不同代理的安装流程。

## 许可证

EverResearch 使用 [Apache 2.0 许可证](LICENSE)。第三方组件保留各自的许可证。
