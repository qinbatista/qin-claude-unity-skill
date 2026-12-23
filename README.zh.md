# qin-claude-unity-skill

[English](README.md)

秦的 Unity Skills（Claude Code 版）。Skill 内容和版本号与 Codex 使用的 [qin-unity-skills](https://github.com/qinbatista/qin-unity-skills) 完全相同。本仓库只有 Claude 外壳，负责安装和自动对齐。

## 安装

1. 先按 [qin-unity-skills 的 README](https://github.com/qinbatista/qin-unity-skills#readme) 安装原版并开启每日更新，位置是 `~/.agents/skills/qin-unity-skills/`。
2. 克隆本仓库后运行：

```bash
python3 -B tools/install.py
```

插件安装到 `~/.claude/skills/qin-claude-unity-skill/`，在所有目录中生效。直接用自然语言提 Unity 需求即可，不需要提 Skill 的名字。安装器不修改 `settings.json`、`CLAUDE.md` 或 Codex 的配置。

## 不开窗口

Unity 工作全部在后台运行。钩子会拒绝打开编辑器、Hub、模拟器或打包程序窗口的调用。[background-only.md](plugin/claude/background-only.md) 为每种需求给出无窗口做法，包括 Play Mode 截图和录像。

## 自动对齐

| 时机 | 动作 |
| --- | --- |
| 每天第一次启动会话 | 用原版自带的更新器检查 GitHub，Codex 和 Claude 共用这一次检查。优化和拆图两个子项目的 `main` 没有本地改动时快进到最新。 |
| 每次启动或恢复会话 | 按版本号和每个文件的内容与原版比对，有差异立即安装，当次会话就能用。 |
| 检查失败或新版本不可用 | 继续使用上一个版本，并在会话中显示原因。下次启动会重试对齐，GitHub 第二天再查。 |

只有更新或失败时才会显示一条提示。最近三个版本保留在 `~/.claude/qin-skill-packs/backups/`。

## 维护

| 命令 | 用途 |
| --- | --- |
| `python3 -B tools/status.py` | 查看两边版本、内容是否一致和最近一次每日检查 |
| `python3 -B tools/install.py` | 安装本仓库的外壳并立即对齐 |
| `python3 -B tools/rollback.py` | 恢复上一版并暂停对齐，重新安装后恢复 |
| `python3 -B tools/uninstall.py` | 卸载并保留备份 |
| `python3 -B tools/verify.py --installed` | 运行测试并检查已安装的版本 |
