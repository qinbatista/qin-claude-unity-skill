"""SessionStart hook: keep the Skills identical to Qin Unity, then add the routing lines.

Alignment runs in every folder when a session starts or resumes. The first start of a day also
checks GitHub. One routing line applies everywhere; Unity projects get two more facts.
Never fails the session.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack_sync

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_TOOL = PLUGIN_ROOT / "skills" / "unity-code-skill" / "scripts" / "unity_task_workspace.py"
EVERYWHERE = ("Qin Unity Skills {version} apply in every folder. For any request about Unity, Unity C#, game UI or art "
              "(拆图, 画风) or game optimization (优化), choose the matching qin-claude-unity-skill:unity-*-skill yourself; "
              "the user does not name it. Mixed work starts at unity-code-skill, before Unity's official unity:using-unity. "
              "Read {root}/claude/host.md once before the first one. Never open a Unity, Hub, Simulator or player window, "
              "not even for a screenshot: {root}/claude/background-only.md has the windowless routes.")
UNITY_PROJECT = ("Unity project detected{editor}. End every Unity change with unity-performance-skill's runtime cost review; "
                 "Unity explanations follow unity-tech-explain-skill's three-part format.")


def unity_root(event):
    start = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()).expanduser()
    for candidate in (start, *list(start.parents)[:3]):
        if (candidate / "ProjectSettings" / "ProjectVersion.txt").is_file() and (candidate / "Assets").is_dir():
            return candidate
    return None


def editor_version(root):
    try:
        for line in (root / "ProjectSettings" / "ProjectVersion.txt").read_text(encoding="utf-8").splitlines():
            if line.startswith("m_EditorVersion:"):
                return f" (Unity {line.split(':', 1)[1].strip()})"
    except OSError:
        pass
    return ""


def outstanding_runs(root):
    if not (root / "Cache").is_dir() or not WORKSPACE_TOOL.is_file():
        return None
    try:
        completed = subprocess.run([sys.executable, "-B", str(WORKSPACE_TOOL), "review", "--project", str(root)],
                                   capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
        runs = json.loads(completed.stdout or "[]") if completed.returncode == 0 else []
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    if not runs:
        return None
    names = ", ".join(str(run.get("run", "?")) for run in runs[:5] if isinstance(run, dict))
    return (f"{len(runs)} tagged Unity run(s) remain in Cache/ ({names}). Before new Unity work, close finished ones "
            "with unity_task_workspace.py per unity-code-skill/references/unity-cli.md and keep active ones.")


def main():
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        event = {}
    if not isinstance(event, dict):
        event = {}
    output = {"hookEventName": "SessionStart"}
    result = {"hookSpecificOutput": output}
    if event.get("source") in ("startup", "resume"):
        try:
            message, changed = pack_sync.start_session(PLUGIN_ROOT)
        except Exception as error:  # A broken update must never block the user's session.
            message, changed = f"Qin Unity 自动对齐出错，继续使用当前版本。原因：{error}", False
        if message:
            result["systemMessage"] = message
        if changed:
            output["reloadSkills"] = True
    version = pack_sync.read_json(PLUGIN_ROOT / pack_sync.MANIFEST) or {}
    lines = [EVERYWHERE.format(version=version.get("version", ""), root=PLUGIN_ROOT)]
    root = unity_root(event)
    if root is not None:
        lines.append(UNITY_PROJECT.format(editor=editor_version(root)))
        signal = outstanding_runs(root)
        if signal:
            lines.append(signal)
    output["additionalContext"] = "\n".join(lines)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
