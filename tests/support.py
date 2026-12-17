"""Shared helpers for the pack regression tests (standard library only)."""
import atexit
import json
import re
import shutil
import sys
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLUGIN = REPO / "plugin"
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(PLUGIN / "hooks"))

import pack_sync

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^ {0,3}(```|~~~)")


@lru_cache(maxsize=None)
def built_plugin():
    """The complete plugin, built from this shell and the Qin Unity pack on this computer."""
    try:
        pack_sync.read_group(pack_sync.GROUP)
    except pack_sync.PackError as error:
        raise unittest.SkipTest(str(error))
    root = Path(tempfile.mkdtemp(prefix="qin-unity-build-")).resolve()
    atexit.register(shutil.rmtree, root, True)
    pack_sync.build(PLUGIN, root / "plugin")
    return root / "plugin"


def fake_group(root, version="1.0.0", skills=("unity-code-skill", "unity-ui-skill")):
    """A minimal installed Qin Unity pack with an updater that counts its calls."""
    group = Path(root) / ".agents" / "skills" / "qin-unity-skills"
    for name in skills:
        folder = group / name
        (folder / "agents").mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Test Skill {name}.\n---\n\n# {version}\n", encoding="utf-8")
        (folder / "agents" / "openai.yaml").write_text("interface: {}\n", encoding="utf-8")
    (group / "plugin.json").write_text(json.dumps({"name": "qin-unity-skills", "version": version}), encoding="utf-8")
    updater = group / pack_sync.UPDATER
    updater.parent.mkdir(parents=True, exist_ok=True)
    updater.write_text(FAKE_UPDATER, encoding="utf-8")
    installer = group / pack_sync.UPDATE_INSTALLER
    installer.parent.mkdir(parents=True, exist_ok=True)
    installer.touch()
    return group


FAKE_UPDATER = '''import json, pathlib, sys
group = pathlib.Path(__file__).resolve().parents[2]
event = json.load(sys.stdin)
assert sys.argv[1:] == ["session"] and event["hook_event_name"] == "SessionStart"
calls = group / "Cache/calls"
calls.write_text(str(int(calls.read_text()) + 1 if calls.exists() else 1))
action = group / "Cache/action"
if action.exists():
    text = action.read_text()
    if text == "fail":
        print(json.dumps({"systemMessage": "failed"}))
        print("no network", file=sys.stderr)
    else:
        manifest = group / "plugin.json"
        manifest.write_text(json.dumps({"name": "qin-unity-skills", "version": text}))
'''


def frontmatter(path):
    """Parse the simple YAML subset used by the Skills: scalars and folded (>-) blocks."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError(f"{path}: missing frontmatter")
    fields, key, folded = {}, None, []
    for line in match.group(1).split("\n"):
        if line.startswith("  ") and key:
            folded.append(line.strip())
            fields[key] = " ".join(folded)
            continue
        name, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"{path}: cannot parse frontmatter line {line!r}")
        key, folded = name.strip(), []
        value = value.strip()
        fields[key] = "" if value in (">-", ">", "|", "|-") else value.strip('"')
    return fields, text[match.end():]


def slug(heading):
    text = re.sub(r"[`*_]|\[([^\]]*)\]\([^)]*\)", r"\1", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors(path):
    found, in_fence = set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
        elif not in_fence and line.startswith("#"):
            found.add(slug(line.lstrip("#")))
        found.update(re.findall(r"<a (?:name|id)=\"([^\"]+)\"", line))
    return found


def markdown_links(path):
    """Yield (line number, target) for Markdown links outside fenced code blocks and inline code."""
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
            yield number, target
