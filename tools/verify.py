"""Run every maintained check for this pack and print one line per suite.

Usage:
  python3 tools/verify.py              # source checks: tests and validation of a plugin built from Qin Unity
  python3 tools/verify.py --installed  # also check the installed copy: alignment, shell drift and the hook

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
from packlib import pack_sync

REPO = packlib.REPO
RAN = re.compile(r"^Ran (\d+) tests?", re.M)
SKIPPED = re.compile(r"skipped=(\d+)")


def run(command, cwd=REPO, env=None, timeout=900, text=None):
    merged = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **(env or {}))
    try:
        done = subprocess.run(command, cwd=cwd, env=merged, capture_output=True, text=True, timeout=timeout, input=text)
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def check_tests():
    code, output = run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(REPO / "tests")])
    count, skipped = RAN.search(output), SKIPPED.search(output)
    detail = f"{count.group(1) if count else '?'} tests" + (f", {skipped.group(1)} skipped" if skipped else "")
    return ("PASS" if code == 0 else "FAIL"), detail, output


def check_validate():
    claude = packlib.find_claude()
    if not claude:
        return "SKIP", "claude binary not found (set CLAUDE_BIN)", ""
    with tempfile.TemporaryDirectory(prefix="qin-unity-") as temporary:
        plugin = Path(temporary) / "plugin"
        try:
            version = pack_sync.build(packlib.PLUGIN_SOURCE, plugin)["version"]
        except pack_sync.PackError as error:
            return "FAIL", "cannot build the plugin", str(error)
        code, output = run([str(claude), "plugin", "validate", str(plugin)], timeout=120)
    return ("PASS" if code == 0 else "FAIL"), f"claude plugin validate, built {version}", output


def check_installed():
    state = packlib.status()
    problems = [message for failed, message in (
        (not state["installed"], "not installed (run tools/install.py)"),
        (state["aligned"] is False, f"Qin Unity is {state['qin_unity_version']}, installed {state['installed_version']}, or the files differ"),
        (state["shell_matches_checkout"] is False, "the installed shell differs from this checkout (run tools/install.py)"),
        (state["automatic_alignment"] != "on", "automatic alignment is paused"),
        (bool(state["conflicts"]), f"conflicts: {state['conflicts']}")) if failed]
    return ("FAIL" if problems else "PASS"), f"{state['name']} {state['installed_version']} equals Qin Unity {state['qin_unity_version']}", "\n".join(problems)


def check_installed_hook():
    target = Path(packlib.status()["target"])
    with tempfile.TemporaryDirectory(prefix="qin-hook-") as cwd:
        # "clear" adds the routing context without an update, so this check changes nothing.
        event = json.dumps({"hook_event_name": "SessionStart", "source": "clear", "cwd": cwd})
        code, output = run([sys.executable, "-B", str(target / "hooks/session_start.py")], cwd=cwd, text=event,
                           env={"CLAUDE_PROJECT_DIR": cwd}, timeout=30)
    try:
        context = json.loads(output)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError, TypeError):
        return "FAIL", "hook output is not SessionStart JSON", output
    return ("PASS" if code == 0 else "FAIL"), f"hook emits {len(context)} chars of context in any folder", output


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--installed", action="store_true", help="also verify the installed copy")
    parser.add_argument("--verbose", action="store_true", help="print output of passing suites too")
    args = parser.parse_args()
    checks = [("tests", check_tests), ("validate", check_validate)]
    if args.installed:
        checks += [("installed", check_installed), ("installed-hook", check_installed_hook)]
    failed = 0
    for name, check in checks:
        status, detail, output = check()
        failed += status == "FAIL"
        print(f"{status:4}  {name:16} {detail}")
        if output and (status == "FAIL" or args.verbose):
            print("      " + "\n      ".join(output.strip().splitlines()[-40:]))
    print(f"\n{len(checks) - failed}/{len(checks)} suites without failures")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
