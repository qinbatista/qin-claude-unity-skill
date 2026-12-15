"""Run every maintained check for this pack and print one line per suite.

Usage:
  python3 tools/verify.py              # source checks: pack tests, Skill tests, repo tests, plugin validation
  python3 tools/verify.py --installed  # also check the installed copy: drift, receipt and hook smoke test
  python3 tools/verify.py --list       # list the suites without running them

Exit status is non-zero when any suite fails. Suites that need an unavailable tool are reported as SKIP.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import packlib

REPO = packlib.REPO
RAN = re.compile(r"^Ran (\d+) tests?", re.M)
SKIPPED = re.compile(r"skipped=(\d+)")


def unittest_suites():
    suites = [("pack", REPO / "tests")]
    for root in (REPO / "plugin" / "skills", REPO / ".claude" / "skills"):
        if root.is_dir():
            suites += [(f"{root.parent.name}/{path.parent.name}", path)
                       for path in sorted(root.glob("*/tests")) if any(path.glob("test_*.py"))]
    return suites


def run(command, cwd=REPO, env=None, timeout=900):
    merged = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **(env or {}))
    try:
        done = subprocess.run(command, cwd=cwd, env=merged, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def check_unittest(name, path):
    code, output = run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(path), "-p", "test_*.py"])
    count = RAN.search(output)
    skipped = SKIPPED.search(output)
    detail = f"{count.group(1) if count else '?'} tests" + (f", {skipped.group(1)} skipped" if skipped else "")
    return ("PASS" if code == 0 else "FAIL"), detail, output


def check_registry():
    script = REPO / ".claude" / "skills" / "testing-skill" / "scripts" / "audit_registry.py"
    if not script.is_file():
        return "SKIP", "no registry auditor", ""
    code, output = run([sys.executable, "-B", str(script), "--project-root", str(REPO)])
    return ("PASS" if code == 0 else "FAIL"), "test registry", output


def check_validate():
    claude = packlib.find_claude()
    if not claude:
        return "SKIP", "claude binary not found (set CLAUDE_BIN)", ""
    code, output = run([str(claude), "plugin", "validate", str(REPO / "plugin")], timeout=120)
    warnings = output.count("⚠") or output.lower().count("warning")
    return ("PASS" if code == 0 else "FAIL"), f"claude plugin validate ({warnings} warning lines)", output


def check_installed():
    state = packlib.status()
    problems = []
    if not state["installed"]:
        problems.append("not installed")
    else:
        if not state["installed_matches_source"]:
            problems.append("installed copy differs from source (run tools/update.py)")
        if state["installed_modified_since_install"]:
            problems.append("installed copy was edited after install")
    if state["conflicts"]:
        problems.append(f"conflicts: {state['conflicts']}")
    detail = f"{state['name']} {state['installed_version']} at {state['target']}"
    return ("FAIL" if problems else "PASS"), detail, "\n".join(problems)


def check_installed_hook():
    target = Path(packlib.status()["target"])
    hook = target / "hooks" / "session_start.py"
    if not hook.is_file():
        return "SKIP", "installed pack has no SessionStart hook", ""
    with tempfile.TemporaryDirectory(prefix="qin-hook-") as cwd:
        # A minimal Unity layout, so scope-limited hooks (Unity pack) also produce output.
        (Path(cwd) / "Assets").mkdir()
        (Path(cwd) / "ProjectSettings").mkdir()
        (Path(cwd) / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.0f1\n")
        event = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": cwd,
                            "session_id": "verify"})
        env = {"CLAUDE_PLUGIN_ROOT": str(target), "CLAUDE_PROJECT_DIR": cwd}
        merged = dict(os.environ, **env)
        done = subprocess.run([sys.executable, "-B", str(hook)], input=event, capture_output=True, text=True,
                              cwd=cwd, env=merged, timeout=30)
    if done.returncode != 0:
        return "FAIL", "hook exited non-zero", done.stderr
    if not done.stdout.strip():
        return "PASS", "hook silent outside its scope", ""
    try:
        context = json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError, TypeError):
        return "FAIL", "hook output is not SessionStart JSON", done.stdout
    return "PASS", f"hook emits {len(context)} chars of context", ""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--installed", action="store_true", help="also verify the installed copy")
    parser.add_argument("--list", action="store_true", help="list suites only")
    parser.add_argument("--verbose", action="store_true", help="print output of passing suites too")
    args = parser.parse_args()

    checks = [(name, lambda n=name, p=path: check_unittest(n, p)) for name, path in unittest_suites()]
    checks += [("registry", check_registry), ("validate", check_validate)]
    if args.installed:
        checks += [("installed", check_installed), ("installed-hook", check_installed_hook)]
    if args.list:
        print("\n".join(name for name, _ in checks))
        return 0

    failed = 0
    for name, check in checks:
        status, detail, output = check()
        failed += status == "FAIL"
        print(f"{status:4}  {name:40} {detail}")
        if output and (status == "FAIL" or args.verbose):
            print("      " + "\n      ".join(output.strip().splitlines()[-40:]))
    print(f"\n{len(checks) - failed}/{len(checks)} suites without failures")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
