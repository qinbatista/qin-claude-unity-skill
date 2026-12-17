"""Install, roll back and uninstall the Claude edition of Qin Unity.

The pack is installed as a skills-dir plugin at ``<claude home>/skills/<pack name>/``, which
Claude Code loads in place for every project as ``<pack name>@skills-dir``. ``plugin/`` holds the
Claude shell. The Skills and the version come from the installed Qin Unity pack, see
``plugin/hooks/pack_sync.py``. Receipts and backups live in ``<claude home>/qin-skill-packs/``.
Standard library only; Python 3.9+.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLUGIN_SOURCE = REPO / "plugin"
sys.path.insert(0, str(PLUGIN_SOURCE / "hooks"))
import pack_sync
from pack_sync import MARKER, NAME, PackError, locations, payload_files, read_json, remove_empty, skill_names


def find_claude():
    configured = os.environ.get("CLAUDE_BIN", "").strip()
    if configured and Path(configured).is_file():
        return configured
    found = shutil.which("claude")
    if found:
        return found
    pattern = str(Path.home() / "Library/Application Support/Claude/claude-code/*/*/claude.app/Contents/MacOS/claude")
    candidates = sorted(glob.glob(pattern), key=lambda path: [int(part) if part.isdigit() else 0 for part in Path(path).parts[-6].split(".")])
    return candidates[-1] if candidates else None


def git_revision():
    try:
        head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "plugin"], capture_output=True, text=True, timeout=10).stdout.strip()
        return {"commit": head or None, "plugin_dirty": bool(dirty)}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "plugin_dirty": None}


def conflicts(names, home):
    """Duplicate or shadowing installations that would load the same Skills twice."""
    found = []
    for skill in names:
        if (home / "skills" / skill / "SKILL.md").exists():
            found.append(f"standalone Skill {home / 'skills' / skill} duplicates {NAME}:{skill}")
    installed = read_json(home / "plugins" / "installed_plugins.json") or {}
    plugins = installed.get("plugins", installed) if isinstance(installed, dict) else {}
    for plugin_id in plugins if isinstance(plugins, dict) else []:
        if plugin_id.split("@")[0] == NAME:
            found.append(f"marketplace plugin {plugin_id} has the same name; uninstall it first (claude plugin uninstall {plugin_id})")
    return found


def install(force=False, adopt=False, home=None):
    where = locations(home=home)
    target = where["target"]
    previous = read_json(where["receipt"])
    if target.is_symlink():
        raise PackError(f"{target} is a symlink; remove it or point it elsewhere before installing")
    if target.exists() and previous is None and not (target / MARKER).is_file() and not adopt:
        raise PackError(f"{target} exists but was not installed by this tool; inspect it, then rerun with --adopt to replace it (it will be backed up)")
    duplicates = conflicts(skill_names(pack_sync.GROUP), where["home"])
    if duplicates and not force:
        raise PackError("duplicate installations found:\n  " + "\n  ".join(duplicates) + "\nresolve them or rerun with --force")
    with pack_sync.publication_lock(where):
        receipt = pack_sync.publish(PLUGIN_SOURCE, pack_sync.GROUP, home, {"checkout": str(REPO), "git": git_revision()})
    return {"status": "updated" if previous or receipt["backup"] else "installed", "name": NAME, "version": receipt["version"],
            "previous_version": (previous or {}).get("version"), "target": receipt["target"], "backup": receipt["backup"],
            "skills": receipt["skills"], "warnings": duplicates, "plugin_id": f"{NAME}@skills-dir",
            "note": "Start a new Claude Code session to load it. Later versions align automatically."}


def uninstall(purge_backups=False, home=None):
    where = locations(home=home)
    target = where["target"]
    if target.exists() and not where["receipt"].is_file() and not (target / MARKER).is_file():
        raise PackError(f"{target} was not installed by this tool; refusing to remove it")
    backup = None
    status = "not_installed"
    if target.exists():
        where["backups"].mkdir(parents=True, exist_ok=True)
        version = (read_json(target / MARKER) or {}).get("version", "unknown")
        backup = where["backups"] / f"{time.strftime('%Y%m%dT%H%M%S')}-v{version}-uninstalled"
        os.replace(target, backup)
        status = "uninstalled"
    for record in ("receipt", "daily", "lock"):
        where[record].unlink(missing_ok=True)
    if purge_backups and where["backups"].exists():
        shutil.rmtree(where["backups"])
        backup = None
    remove_empty(where["backups"].parent)
    remove_empty(where["state"])
    return {"status": status, "name": NAME, "removed": str(target), "backup": str(backup) if backup else None}


def rollback(home=None):
    """Restore the latest backup and hold it there, because the next session would align it again."""
    where = locations(home=home)
    backups = sorted(path for path in where["backups"].iterdir() if path.is_dir()) if where["backups"].is_dir() else []
    if not backups:
        raise PackError("no backup to roll back to")
    latest = backups[-1]
    if where["target"].exists():
        if not (where["target"] / MARKER).is_file():
            raise PackError(f"{where['target']} was not installed by this tool")
        shutil.rmtree(where["target"])
    os.replace(latest, where["target"])
    marker = read_json(where["target"] / MARKER) or {}
    pack_sync.write_json(where["receipt"], {**marker, "target": str(where["target"]), "restored_from": str(latest), "hold": True})
    return {"status": "rolled_back", "name": NAME, "version": marker.get("version"), "restored_from": str(latest),
            "note": "Automatic alignment is paused. Run tools/install.py to resume it."}


def status(home=None):
    """Compare the installation with both of its sources: the Qin Unity Skills and this checkout's shell."""
    where = locations(home=home)
    target = where["target"]
    marker = read_json(target / MARKER) if target.is_dir() else None
    receipt = read_json(where["receipt"]) or {}
    try:
        source = pack_sync.read_group(pack_sync.GROUP)
    except PackError as error:
        source = {"version": None, "files": {}, "error": str(error)}
    shell = [path for path in payload_files(PLUGIN_SOURCE) if path != pack_sync.MANIFEST]
    return {"name": NAME, "installed": bool(marker), "installed_version": (marker or {}).get("version"), "target": str(target),
            "qin_unity": str(pack_sync.GROUP), "qin_unity_version": source["version"], "qin_unity_problem": source.get("error"),
            "aligned": pack_sync.read_plugin(target) == source if marker else None,
            "shell_matches_checkout": all((target / path).is_file() and (target / path).read_bytes() == (PLUGIN_SOURCE / path).read_bytes()
                                          for path in shell) if marker else None,
            "automatic_alignment": "paused" if receipt.get("hold") else "on",
            "last_daily_check": read_json(where["daily"]), "checkout": str(REPO), "git": git_revision(),
            "backups": sorted(path.name for path in where["backups"].iterdir()) if where["backups"].is_dir() else [],
            "conflicts": conflicts(skill_names(target / "skills"), where["home"])}


def run(action, **kwargs):
    try:
        result = action(**kwargs)
    except PackError as error:
        print(json.dumps({"status": "refused", "reason": str(error)}, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
