# qin-claude-unity-skill

秦的 Unity Skills（Claude Code 版）。整套打包为一个插件，安装一次即可在本机所有项目中使用。完整说明与示例见英文版 [README.md](README.md)。

| Skill | 用途 |
| --- | --- |
| [unity-code-skill](plugin/skills/unity-code-skill/SKILL.md) | Unity C# 架构与编码规范、ScriptableObject 数据与存档、Controller/Manager 数据归属、Jobs、SDK 与服务端集成、Editor 工具、Unity CLI 与 Unity MCP；混合类 Unity 任务的入口菜单 |
| [unity-ui-skill](plugin/skills/unity-ui-skill/SKILL.md) | UI Toolkit（UXML/USS/C#）界面制作、安全区、横竖屏与折叠屏适配、本地化、按钮与触控、整套 UI 验证 |
| [unity-animation-skill](plugin/skills/unity-animation-skill/SKILL.md) | Animator、过渡、Blend Tree、动画事件、2D 骨骼、步态与曲线、Spine 迁移 |
| [unity-effects-skill](plugin/skills/unity-effects-skill/SKILL.md) | 粒子、VFX Graph、Shader Graph/HLSL、材质动画、2D 水体与法术特效 |
| [unity-assets-skill](plugin/skills/unity-assets-skill/SKILL.md) | 资源导入、移动、替换（保留 GUID）、Sprite PPU、图集、贴图压缩格式 |
| [unity-game-assets-list-skill](plugin/skills/unity-game-assets-list-skill/SKILL.md) | 游戏资源分析与可视化网站、重复与超大贴图、Addressables、APK/AAB/IPA 包体审查 |
| [unity-performance-skill](plugin/skills/unity-performance-skill/SKILL.md) | 内存、GC、CPU、GPU、贴图驻留、物理、对象池、移动端帧率；每次 Unity 改动交付前的运行时成本评估 |
| [unity-testing-skill](plugin/skills/unity-testing-skill/SKILL.md) | Edit Mode / Play Mode / Player / 真机与模拟器测试，崩溃、卡顿、内存增长复现，测试包构建 |
| [unity-iphone-duo-skill](plugin/skills/unity-iphone-duo-skill/SKILL.md) | iPhone Duo 折叠屏：旋转、折叠、冷启动、窗口几何与真机触控 |
| [unity-tech-explain-skill](plugin/skills/unity-tech-explain-skill/SKILL.md) | Unity 技术讲解（简短说明 / 具体代码 / 详细说明和步骤） |

## 安装与维护

```bash
python3 -B tools/install.py
```

安装到 `~/.claude/skills/qin-claude-unity-skill/`，以插件 `qin-claude-unity-skill@skills-dir` 在所有项目中加载。在 Unity 项目中，SessionStart hook 只输出一行路由提示并报告未关闭的 Unity 测试运行；在非 Unity 项目中完全静默。更新 `tools/update.py`，状态 `tools/status.py`，回滚 `tools/rollback.py`，卸载 `tools/uninstall.py`，验证 `tools/verify.py [--installed]`。安装器不修改 `settings.json`、`CLAUDE.md` 或任何 Codex 目录。

建议同时安装通用包 `qin-claude-skills`（任务分析、Git、临时文件、知识库、验证）。

### 从 GitHub 安装

不需要本地仓库，Claude Code 可以直接从本仓库安装：

```bash
claude plugin marketplace add qinbatista/qin-claude-unity-skill
claude plugin install qin-claude-unity-skill@qin-claude-unity-skill
```

更新：先 `claude plugin marketplace update qin-claude-unity-skill`，再 `claude plugin update qin-claude-unity-skill@qin-claude-unity-skill`。
同一台电脑只用一种方式安装：GitHub 安装和 `tools/install.py` 安装同时存在会让 Skill 加载两次，`tools/status.py` 会报告冲突。

## 使用

自然语言自动触发，例如“优化 Unity 内存”“用 UI Toolkit 做一个设置界面”“检查这段 Unity C#”；也可手动调用 `/qin-claude-unity-skill:<skill>`。需要连接 Unity Editor 时，参见 [Unity MCP 与 Editor 通道](plugin/skills/unity-code-skill/references/unity-mcp.md)。装有 Unity 官方插件 `unity` 时，本包没有覆盖的引擎主题（联机、内购、广告、音频、物理、导航、URP、XR 等）交给官方指南，分工与冲突规则见 [official-unity-skill.md](plugin/skills/unity-code-skill/references/official-unity-skill.md)（是否安装由用户决定）。

## 仓库文档

[CLAUDE.md](CLAUDE.md) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/AUTHORING.md](docs/AUTHORING.md) · [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) · [docs/UPGRADE.md](docs/UPGRADE.md) · [docs/CODEX_PARITY.md](docs/CODEX_PARITY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md)
