"""SessionStart hook for qin-claude-unity-skill.

Prints nothing outside Unity projects. In a Unity project it adds one routing
line and reports outstanding tagged Unity runs. Never fails the session.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_TOOL = PLUGIN_ROOT / "skills" / "unity-code-skill" / "scripts" / "unity_task_workspace.py"
ROUTING = ("Unity project detected{version}. For Unity work use the qin-claude-unity-skill Skills "
           "(mixed or unfamiliar work starts at unity-code-skill's task menu) before Unity's official unity:using-unity; "
           "open that one for engine topics this pack lacks, per unity-code-skill/references/official-unity-skill.md, "
           "and keep this pack's rules on conflict. End every Unity change with "
           "unity-performance-skill's runtime cost review; Unity explanations follow unity-tech-explain-skill's three-part format.")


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
    root = unity_root(event)
    if root is None:
        return
    lines = [ROUTING.format(version=editor_version(root))]
    signal = outstanding_runs(root)
    if signal:
        lines.append(signal)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}))


if __name__ == "__main__":
    main()
