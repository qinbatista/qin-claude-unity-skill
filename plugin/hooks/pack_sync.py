"""Build the Claude edition from the installed Qin Unity pack and publish it in place.

The Skills and the version are byte-for-byte those of ``~/.agents/skills/qin-unity-skills``,
the pack Codex uses. The rest of this plugin is the Claude shell. The SessionStart hook calls
``start_session`` and ``tools/install.py`` calls ``publish``. Python 3.9+, standard library only.
"""
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import date
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows: publication still swaps whole directories, without serializing sessions.
    fcntl = None

NAME = "qin-claude-unity-skill"
GROUP = Path.home() / ".agents" / "skills" / "qin-unity-skills"
UPDATER = "unity-code-skill/scripts/skill_pack_update.py"
UPDATE_INSTALLER = "Cache/skill-updates/install_skill_pack.py"
COMPANIONS = ("qin-optimization-skill", "qin-artstation-skill")
MANIFEST = ".claude-plugin/plugin.json"
MARKER = ".qin-pack.json"
KEEP_BACKUPS = 3
EXCLUDED_DIRS = {"tests", "__pycache__", ".git", "Cache", ".pytest_cache", ".mypy_cache"}
EXCLUDED_FILES = ("*.pyc", "*.pyo", ".DS_Store", "*.log")


class PackError(RuntimeError):
    """A refused or failed pack operation; the message says what to do."""


def claude_home():
    configured = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return Path(configured).expanduser() if configured else Path.home() / ".claude"


def locations(name=NAME, home=None):
    home = home or claude_home()
    state = home / "qin-skill-packs"
    return {"home": home, "target": home / "skills" / name, "state": state, "receipt": state / f"{name}.json",
            "daily": state / f"{name}.daily.json", "lock": state / f"{name}.lock",
            "backups": state / "backups" / name, "staging": state / "staging"}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def payload_files(root):
    """Relative paths of the shell files under ``root``, sorted."""
    files = []
    for directory, subdirs, names in os.walk(root):
        subdirs[:] = sorted(entry for entry in subdirs if entry not in EXCLUDED_DIRS)
        for filename in sorted(names):
            if filename == MARKER or any(fnmatch.fnmatch(filename, pattern) for pattern in EXCLUDED_FILES):
                continue
            files.append((Path(directory) / filename).relative_to(root).as_posix())
    return files


def tree_digest(root):
    digest = hashlib.sha256()
    for relative in payload_files(root):
        digest.update(relative.encode("utf-8") + b"\0" + hashlib.sha256((root / relative).read_bytes()).digest())
    return digest.hexdigest()


def skill_names(root):
    return sorted(entry.name for entry in root.iterdir() if (entry / "SKILL.md").is_file()) if root.is_dir() else []


def read_pack(skills, manifest):
    """The version and the content hash of every file in every Skill. Equal values mean identical packs."""
    version = (read_json(manifest) or {}).get("version")
    files = {}
    for name in skill_names(skills):
        for path in sorted((skills / name).rglob("*")):
            if path.name == ".DS_Store" or "__pycache__" in path.parts:
                continue
            if path.is_symlink():
                raise PackError(f"{path} is a link; Qin Unity must contain regular files")
            if path.is_file():
                files[path.relative_to(skills).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"version": version, "files": files}


def read_group(group):
    pack = read_pack(group, group / "plugin.json")
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(pack["version"])) or "unity-code-skill/SKILL.md" not in pack["files"]:
        raise PackError(f"no complete Qin Unity pack at {group}; install qin-unity-skills first")
    return pack


def read_plugin(plugin):
    return read_pack(plugin / "skills", plugin / MANIFEST)


def check_entries(plugin):
    """Claude Code drops a Skill whose frontmatter it cannot read, so refuse such a release."""
    for name in skill_names(plugin / "skills"):
        text = (plugin / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        header = re.match(r"---\n(.*?)\n---\n", text, re.S)
        if not header or not re.search(rf"^name: *[\"']?{re.escape(name)}[\"']? *$", header[1], re.M) \
                or not re.search(r"^description: *\S", header[1], re.M):
            raise PackError(f"{name}/SKILL.md has no valid name and description")


def copy_files(source, destination, files):
    for relative in files:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, target)


def build(shell, destination, group=GROUP):
    """Join the Claude shell with an exact copy of the Qin Unity Skills and version."""
    source = read_group(group)
    copy_files(shell, destination, [path for path in payload_files(shell) if not path.startswith("skills/")])
    copy_files(group, destination / "skills", source["files"])
    manifest = read_json(shell / MANIFEST)
    if not manifest or manifest.get("name") != NAME:
        raise PackError(f"{shell / MANIFEST} is not the {NAME} manifest")
    write_json(destination / MANIFEST, {**manifest, "version": source["version"]})
    if read_plugin(destination) != source or read_group(group) != source:
        raise PackError("Qin Unity changed while it was copied")
    check_entries(destination)
    return source


def prune_backups(backups):
    entries = sorted(path for path in backups.iterdir() if path.is_dir()) if backups.is_dir() else []
    for stale in entries[:-KEEP_BACKUPS]:
        shutil.rmtree(stale)


def remove_empty(path):
    try:
        path.rmdir()
    except OSError:
        pass


def publish(shell, group=GROUP, home=None, details=None):
    """Build beside the installation, then swap it in. Any failure leaves the previous version in place."""
    where = locations(home=home)
    target = where["target"]
    previous = read_json(target / MARKER) or read_json(where["receipt"]) or {}
    stamp = time.strftime("%Y%m%dT%H%M%S")
    staging = where["staging"] / f"{NAME}-{os.getpid()}-{stamp}"
    backup, swapped = None, False
    try:
        staging.mkdir(parents=True)
        source = build(shell, staging, group)
        marker = {"name": NAME, "version": source["version"], "checkout": previous.get("checkout"), "git": previous.get("git"),
                  **(details or {}), "upstream": str(group), "digest": tree_digest(staging), "installed_at": stamp}
        write_json(staging / MARKER, marker)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            where["backups"].mkdir(parents=True, exist_ok=True)
            backup = where["backups"] / f"{stamp}-v{previous.get('version', 'unknown')}"
            while backup.exists():
                backup = backup.with_name(backup.name + "+")
            os.replace(target, backup)
        os.replace(staging, target)
        swapped = True
        if read_plugin(target) != source:
            raise PackError("the installed copy does not match Qin Unity")
    except (OSError, PackError) as error:
        if swapped:
            shutil.rmtree(target)
        if backup is not None and backup.exists():
            os.replace(backup, target)
        raise PackError(str(error)) from error
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        remove_empty(where["staging"])
    prune_backups(where["backups"])
    receipt = {**marker, "target": str(target), "backup": str(backup) if backup else None,
               "files": len(source["files"]), "skills": skill_names(target / "skills")}
    write_json(where["receipt"], receipt)
    return receipt


@contextmanager
def publication_lock(where, seconds=90):
    """Serialize sessions that start together. The system releases the lock if a session dies."""
    where["state"].mkdir(parents=True, exist_ok=True)
    with open(where["lock"], "a", encoding="utf-8") as stream:
        deadline = time.monotonic() + seconds
        while fcntl:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise PackError("another Claude session is still updating Qin Unity") from None
                time.sleep(0.1)
        yield


def installer_lock(group):
    """The directory that the Qin installer and both companion launchers use as their lock."""
    return group.parent / f".{group.name}.install-lock"


def update_group(group):
    """Run Qin Unity's own daily GitHub check. Codex and Claude share its once-a-day record."""
    if not (group / UPDATE_INSTALLER).is_file():
        raise PackError("Qin Unity automatic updates are not enabled on this computer")
    event = json.dumps({"hook_event_name": "SessionStart", "source": "startup"})
    done = subprocess.run([sys.executable, "-IB", str(group / UPDATER), "session"], input=event,
                          capture_output=True, text=True, timeout=80)
    if done.returncode or done.stdout.strip():
        raise PackError((done.stderr.strip() or done.stdout.strip()).splitlines()[-1])


def update_companion(root, lock):
    """Fast-forward a clean main. Local edits, other branches and unpushed commits stay untouched."""
    def git(*arguments, check=True):
        return subprocess.run(["git", "--no-optional-locks", "-C", str(root), *arguments], check=check, text=True,
                              capture_output=True, timeout=20, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))

    def clean_main():
        return git("branch", "--show-current").stdout.strip() == "main" and not git("status", "--porcelain").stdout.strip()

    if not (root / ".git").is_dir() or not clean_main():
        return
    git("fetch", "--quiet", "--no-tags", "origin", "refs/heads/main")
    tip = git("rev-parse", "FETCH_HEAD").stdout.strip()
    if git("merge-base", "--is-ancestor", tip, "HEAD", check=False).returncode == 0:
        return
    if git("merge-base", "--is-ancestor", "HEAD", tip, check=False).returncode:
        raise PackError("local and GitHub commits have diverged")
    try:
        lock.mkdir()
    except FileExistsError:
        return
    try:
        if clean_main():
            git("merge", "--quiet", "--ff-only", tip)
    finally:
        lock.rmdir()


def refresh_sources(group):
    """The once-a-day network step. One failed source never blocks the others."""
    failures = []
    steps = [("Qin Unity", lambda: update_group(group))]
    steps += [(name, lambda root=group / "Cache" / f"remote-{name}": update_companion(root, installer_lock(group)))
              for name in COMPANIONS]
    for name, step in steps:
        try:
            step()
        except subprocess.CalledProcessError as error:
            failures.append(f"{name}: {(error.stderr or str(error)).strip().splitlines()[-1]}")
        except (OSError, PackError, subprocess.SubprocessError) as error:
            failures.append(f"{name}: {error}")
    return failures


def start_session(plugin, group=None, home=None):
    """Align this installation. Return a message for the user and whether the Skills changed."""
    group = group or GROUP
    where = locations(home=home)
    if Path(plugin).resolve() != where["target"].resolve() or not (where["target"] / MARKER).is_file():
        return None, False
    if (read_json(where["receipt"]) or {}).get("hold"):
        return None, False
    before = read_plugin(where["target"])
    failures = []
    try:
        with publication_lock(where):
            today = date.today().isoformat()
            if (read_json(where["daily"]) or {}).get("day") != today:
                # Record the attempt first, so an offline day costs one attempt instead of one per session.
                write_json(where["daily"], {"day": today, "result": "started"})
                failures = refresh_sources(group)
                write_json(where["daily"], {"day": today, "result": "; ".join(failures) or "ok"})
            if read_plugin(where["target"]) != read_group(group):
                deadline = time.monotonic() + 15
                while installer_lock(group).exists():
                    if time.monotonic() >= deadline:
                        raise PackError(f"another operation holds {installer_lock(group)}")
                    time.sleep(0.25)
                publish(where["target"], group, home)
    except (OSError, PackError) as error:
        failures.append(str(error))
    after = read_plugin(where["target"])
    changed = after != before
    lines = []
    if changed:
        lines.append(f"Qin Unity 已自动对齐：{before['version']} → {after['version']}，"
                     f"{len(skill_names(where['target'] / 'skills'))} 个 Skill，与 Codex 版一致。")
    if failures:
        lines.append(f"Qin Unity 自动更新未全部完成，当前使用 {after['version']}。原因：{'；'.join(failures)}")
    return "\n".join(lines) or None, changed
