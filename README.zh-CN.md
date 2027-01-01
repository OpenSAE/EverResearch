[English](README.md) · 中文

# EverResearch

EverResearch 让你的 AI 代理理解和维护科研项目。它能自动整理代码，使其易于复用，并持续维护。你可以把更多精力用来探索科研想法。

![EverResearch 将科研项目整理为可复用的组件](src/assets/pictures/banner.png)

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

## 升级到 0.4.0

已有项目运行 `rh projects setup-maintenance <项目路径>` 刷新入口，核对维护模式和保留的自定义文件。代理通过项目入口备案操作、读取历史产物并核对结果。需要宿主强制执行时，在独立代理环境配置 `rh guard`。受管科研运行需要支持 Landlock ABI 3 或更高版本的 Linux 和经批准的运行配置。详见[操作与恢复说明](src/harness/projects/operations.md)。

## 三个常用场景

| 目标 | 怎么问代理 | 你会得到什么 |
| --- | --- | --- |
| 接入项目 | “给这个项目做个整理方案，等我确认再改。” | 路径调整方案和验证步骤。 |
| 添加数据集或模型 | “把这个数据集或模型接到现有训练流程。” | 可复用的组件和对应配置。 |
| 复现实验 | “用保存的配置重跑基线，并比较结果。” | 一份新实验记录和指标对比。 |

运行 `rh projects project check ./MyProject --onboarding` 可查看只读接入预览。脚本和持续集成可用 `--strict` 判断是否通过，或用 `--json` 获取机器可读结果。

运行 `rh projects setup-maintenance ./MyProject --online` 接入项目。首次接入会[在本地备份项目文件](src/harness/projects/README.md#online-and-offline-maintenance)。Git 工作区的结构检查覆盖已跟踪文件和未忽略的新文件。已有结果使用项目自己的读取入口，采用 EverResearch 格式的运行记录用 `rh projects experiment check ./MyProject` 检查。

## 科研工作怎么用

- **运行之前**检查本次配置，并执行项目原有的预检。
- **运行之后**跟实验结果一起保存实际生效的配置，再用 `rh projects experiment check ./MyProject` 检查记录。
- **每周回顾**请代理找出最近的实验，说明你关注的指标在哪份配置下最好。
- **投稿之前**用保存的配置复现关键结果，逐项核对输出。

[完整技能库](.agents/skills/)覆盖项目、代码、数据集、模型、任务、配置、实验和知识维护，也支持 GitHub 发布和 Hugging Face 数据集与 Space 操作。

## 已整理的项目

EverResearch 可以整理大多数开源 AI 项目。我们已在二十个科研项目模板上测试过这套流程，涵盖计算机视觉、多模态学习、检索、语言模型评估以及其他机器学习任务。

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

[模板目录与各项目维护记录](src/harness/projects/templates/README.md)。

完整训练示例 BirdStudy 可从 [GitHub Releases](https://github.com/OpenSAE/EverResearch/releases/latest) 下载。[英文 README 的 SAM2 对比](README.md#research-projects)展示了上游和整理后的目录用途。

## 卸载

1. 运行 `uv tool uninstall ever-research` 卸载终端工具。
2. 在代理里移除插件。Claude Code 中运行 `/plugin uninstall ever-research@ever-research`，其他代理在各自的插件或扩展管理里移除。
3. 删除默认缓存目录：
   - Linux：`~/.cache/researchharness`
   - macOS：`~/Library/Caches/researchharness`
   - Windows：`%LOCALAPPDATA%\researchharness\researchharness\Cache` 和 `%LOCALAPPDATA%\researchharness\plugin-runtime`
4. 对每个接入过的项目，完成下面三步：
   - 在 `AGENTS.md` 中删除每个从 `<!-- everresearch:… -->` 到对应 `<!-- /everresearch:… -->` 的段落。旧段落使用 `researchharness` 前缀。保留文件中的其他内容。
   - 在 `.gitignore` 中删除 EverResearch 添加的 `# EverResearch …` 注释和 `/.everresearch/…` 条目。
   - 如果需要原始文件，先从 `.everresearch/backups/initial-setup.tar.gz` 中取出，再删除 `.everresearch/` 文件夹。

## 接下来

我们会改进实验设置和结果的并排对比，收集更多真实仓库来改善接入报告，并持续验证各代理的安装路径。欢迎在 [GitHub Issues](https://github.com/OpenSAE/EverResearch/issues)分享实验室里最想解决的问题。

[项目维护指南](src/harness/projects/README.md) · [贡献说明](CONTRIBUTING.md) · [更新记录](CHANGELOG.md) · [引用信息](CITATION.cff) · [许可证](LICENSE)
