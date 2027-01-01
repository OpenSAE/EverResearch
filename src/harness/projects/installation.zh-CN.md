# 升级或卸载 EverResearch

## 升级到 0.4.0

已有项目运行 `rh projects setup-maintenance <项目路径>` 刷新入口，核对维护模式和保留的自定义文件。代理通过项目入口备案操作、读取历史产物并核对结果。需要宿主强制执行时，在独立代理环境配置 `rh guard`。受管科研运行需要支持 Landlock ABI 3 或更高版本的 Linux 和经批准的运行配置。详见[操作与恢复说明](operations.md)。

## 卸载

1. 运行 `uv tool uninstall ever-research` 卸载终端工具。
2. 在代理里移除插件。Claude Code 中运行 `/plugin uninstall ever-research@ever-research`，其他代理在各自的插件或扩展管理里移除。
3. 仅清理本次安装独占的缓存，默认位置如下：
   - Linux：`~/.cache/ever-research`
   - macOS：`~/Library/Caches/ever-research`
   - Windows：`%LOCALAPPDATA%\ever-research\ever-research\Cache` 和 `%LOCALAPPDATA%\ever-research\plugin-runtime`
4. 对每个接入过的项目，完成下面三步：
   - 在 `AGENTS.md` 中删除每个从 `<!-- everresearch:… -->` 到对应 `<!-- /everresearch:… -->` 的段落。旧段落使用 `researchharness` 前缀。保留文件中的其他内容。
   - 在 `.gitignore` 中删除 EverResearch 添加的 `# EverResearch …` 注释和 `/.everresearch/…` 条目。
   - 如果需要原始文件，先从 `.everresearch/backups/initial-setup.tar.gz` 中取出，再删除 `.everresearch/` 文件夹。

旧安装的缓存路径可能仍用 `researchharness` 代替 `ever-research`，项目文件可能位于 `.researchharness/`。删除前请检查 `RH_PLUGIN_CACHE_DIR` 和共享安装。共享资源和项目登记请按[项目卸载指南](../../../.agents/skills/maintain-project/references/uninstallation.md)处理。
