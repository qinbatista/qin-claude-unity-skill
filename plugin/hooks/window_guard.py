"""PreToolUse hook: refuse a tool call that would open a Unity window or take focus.

Unity work runs in the background on this computer. The shared Skills state the rule in prose, and
sessions still launched a visible Editor for screenshots. This hook enforces it and names the
windowless route. It reads shell commands, the scripts they run and C# written for a test run.
Python 3.9+, standard library only. An internal error falls back to a coarse check.
"""
import json
import os
import plistlib
import re
import sys
from pathlib import Path

GUIDE = Path(__file__).resolve().parent.parent / "claude" / "background-only.md"
RELEVANT = re.compile(r"unity|simulator|xcode|emulator|\.app\b|\.sh\b|\.py\b|\.zsh\b|\.command\b|SetCustomRenderingResolution"
                      r"|-projectPath|-executeMethod", re.I)
# These only read or print their arguments, or act on a running process.
READERS = {"grep", "egrep", "fgrep", "rg", "ls", "cat", "head", "tail", "sed", "awk", "echo", "printf", "find", "pgrep", "pkill",
           "kill", "killall", "ps", "file", "strings", "otool", "codesign", "stat", "du", "wc", "test", "[", "[[", "which", "whereis",
           "cp", "mv", "rm", "ln", "mkdir", "chmod", "git", "gh", "diff", "for", "case", "select", "defaults", "plutil", "lipo", "nm", "shasum", "md5", "man"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
INTERPRETERS = SHELLS | {"python", "python3", "py", "node", "ruby", "perl", "osascript"}
KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "time", "nohup", "exec", "command", "builtin", "env",
            "sudo", "nice", "caffeinate", "done", "fi", "noglob"}
ASSIGNMENT = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.S)
BATCH = re.compile(r"-batchmode\b", re.I)
EDITOR_ARGUMENT = re.compile(r"(^|\s)-(projectPath|executeMethod|runTests|createProject|openfile|buildTarget|importPackage)\b", re.I)
EDITOR_BINARY = re.compile(r"(MacOS/Unity|Editor/Unity(\.exe)?)$")
WINDOW_API = re.compile(r"PlayModeWindow\s*\.\s*Set\w+|EditorWindow\s*\.\s*(GetWindow|CreateWindow)|ExecuteMenuItem\s*\(\s*\"Window/|ShowGameView")
MAX_SCRIPT = 400_000

EDITOR = "This starts a visible Unity Editor. Pass -batchmode literally on this command line."
COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
CODE = ("This C# opens a Game or Editor window that takes focus even under -batchmode. "
        "Use HeadlessCapture.SetResolution in Play Mode instead of PlayModeWindow.")


class Blocked(Exception):
    pass


def check_csharp(text):
    if WINDOW_API.search(COMMENT.sub("", text)):
        raise Blocked(CODE)


def split_heredocs(text):
    """Return the shell text without here-document bodies, and (opening line, body) pairs."""
    kept, bodies, lines, index = [], [], text.split("\n"), 0
    while index < len(lines):
        line = lines[index]
        kept.append(line)
        index += 1
        for match in re.finditer(r"(?<!<)<<(-?)\s*(['\"]?)([\w.-]+)\2", line):
            body = []
            while index < len(lines) and (lines[index].lstrip("\t") if match[1] else lines[index]) != match[3]:
                body.append(lines[index])
                index += 1
            index += 1
            bodies.append((line, "\n".join(body)))
    return "\n".join(kept), bodies


def closing(text, start):
    """The index after the parenthesis that closes the one opened just before start."""
    depth, quote = 1, ""
    for index in range(start, len(text)):
        char = text[index]
        if quote:
            quote = "" if char == quote and text[index - 1] != "\\" else quote
        elif char in "'\"":
            quote = char
        elif char in "()":
            depth += 1 if char == "(" else -1
            if not depth:
                return index + 1
    return len(text)


def commands(text, variables):
    """Yield the word lists of every simple command, with variables assigned earlier in the text expanded."""
    word, words, quote, index, nested, started = "", [], "", 0, [], False

    def value(name):
        return variables.get(name, os.environ.get(name, "${" + name + "}"))

    def flush():
        nonlocal word, started
        if started:
            words.append(word)
        word, started = "", False

    def finish():
        nonlocal words
        flush()
        done, words = words, []
        for entry in done:
            match = ASSIGNMENT.match(entry)
            if not match and entry not in ("export", "local", "typeset", "readonly", "declare"):
                break
            if match:
                variables[match[1]] = match[2]
        return done

    while index < len(text):
        char, following = text[index], text[index + 1:index + 2]
        if quote == "'":
            if char == "'":
                quote = ""
            else:
                word += char
        elif char == "\\":
            if following != "\n":
                word, started = word + following, True
            index += 1
        elif char == "$" and following == "(" or char == "`":
            end = closing(text, index + 2) if char == "$" else (text.find("`", index + 1) + 1 or len(text))
            nested.append(text[index + (2 if char == "$" else 1):end - 1])
            word, started, index = word + "$()", True, end - 1
        elif char == "$" and (match := re.compile(r"\{(\w+)\}|([A-Za-z_]\w*)").match(text, index + 1)):
            word, started, index = word + value(match[1] or match[2]), True, match.end() - 1
        elif quote:
            if char == '"':
                quote = ""
            else:
                word += char
        elif char in "'\"":
            quote, started = char, True
        elif char in " \t\r":
            flush()
        elif char == "#" and not started:
            end = text.find("\n", index)
            index = len(text) if end < 0 else end - 1
        elif char in ";\n|()" or char == "&" and following != ">" and not word.endswith((">", "<")):
            yield finish()
        else:
            word, started = word + char, True
        index += 1
    yield finish()
    for inner in nested:
        yield from commands(inner, variables)


def bundle_kind(path):
    """'unity' for the Editor, Hub, Simulator or Xcode, 'player' for a built Unity game, otherwise None."""
    path = Path(path)
    if re.fullmatch(r"(Unity|Unity Hub|Simulator|Xcode\S*)(\.app)?", path.name, re.I):
        return "unity"
    if path.suffix == ".app":
        if (path / "Contents/Resources/Data/boot.config").is_file():
            return "player"
        try:
            name = plistlib.loads((path / "Contents/Info.plist").read_bytes()).get("CFBundleIdentifier", "")
        except (OSError, ValueError, plistlib.InvalidFileException):
            return None
        return "unity" if name.startswith("com.unity3d.") else None
    return None


def check_unity_cli(arguments):
    line = " ".join(arguments)
    names = [entry for entry in arguments if not entry.startswith("-")]
    first, second = (names + ["", ""])[:2]
    if "-h" in arguments or "--help" in arguments:
        return
    if (first == "open" or (first in ("projects", "p") and second == "open")) and not re.search(r"--?batchmode\b", line):
        raise Blocked("`unity open` shows the Editor. Use `unity open <project> --batchmode`, or `unity run`, `test` or `build`.")
    if "--focus" in arguments:
        raise Blocked("--focus brings the Editor to the front. Run the same command without it.")
    if first in ("projects", "p") and second == "audit":
        raise Blocked("`unity projects audit` opens Project Auditor in the visible Editor.")
    if first == "build" and second == "run":
        raise Blocked("`unity build run` shows the built player. Start its binary with -batchmode, or serve WebGL to the built-in browser.")
    if first == "docs" or (first in ("auth", "a") and second == "login" and "--client-id" not in line):
        raise Blocked(f"`unity {first}` opens the user's web browser. Read the page with a web tool, or ask the user to sign in.")


def check_open(arguments, cwd):
    line = " ".join(arguments)
    if BATCH.search(line):
        return
    before = arguments[:arguments.index("--args")] if "--args" in arguments else arguments
    for index, entry in enumerate(before):
        previous = before[index - 1] if index else ""
        if previous == "-b" and re.match(r"com\.unity3d\.|com\.apple\.(iphonesimulator|dt\.Xcode)", entry, re.I):
            raise Blocked(f"`open -b {entry}` shows a window. -g and -j do not prevent it.")
        if entry.startswith("-"):
            continue
        if re.search(r"\.(unity|xcodeproj|xcworkspace|slnx?|unitypackage)/?$", entry) or entry.startswith("unityhub:"):
            raise Blocked(f"`open {entry}` shows an Editor window.")
        if bundle_kind(cwd / os.path.expanduser(entry)):
            raise Blocked(f"`open` shows {Path(entry).name} on the desktop. -g and -j do not keep it hidden. "
                          "For an iOS simulator use `xcrun simctl` or the iOS Simulator tool.")


def check_code(text):
    """Python, Node and similar text: a visible Editor launch, or AppleScript that raises Unity."""
    launches = re.search(r"MacOS/Unity\b(?! Hub)", text) and EDITOR_ARGUMENT.search(text.replace('"', " ").replace("'", " "))
    if launches and not BATCH.search(text):
        raise Blocked(EDITOR)
    if re.search(r"['\"]open['\"]\s*,[^\n]*(Unity|Simulator)(\.app|['\"])", text) and not BATCH.search(text):
        raise Blocked("This opens Unity or Simulator on the desktop.")


def check_applescript(text):
    if re.search(r"\b(Unity|Simulator|Xcode)\b", text) and re.search(r"\b(activate|launch|open|reopen|frontmost|keystroke|click)\b", text):
        raise Blocked("This AppleScript brings Unity, Simulator or Xcode to the front.")


def check_script(path, cwd, depth):
    path = cwd / os.path.expanduser(path)
    try:
        if depth > 2 or not path.is_file() or path.stat().st_size > MAX_SCRIPT:
            return
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return
    first = text.split("\n", 1)[0]
    if path.suffix in (".sh", ".bash", ".zsh", ".command") or (first.startswith("#!") and re.search(r"\b(ba|z|da|k)?sh\b", first)):
        check_shell(text, cwd, depth + 1)
    elif path.suffix in (".py", ".js", ".cjs", ".mjs", ".rb", ".pl") or first.startswith("#!"):
        check_code(text)


def check_words(words, cwd, depth):
    while words and (words[0] in KEYWORDS or ASSIGNMENT.match(words[0])):
        words = words[1:]
    if not words:
        return
    name = os.path.basename(words[0])
    if name in READERS:
        return
    line = " ".join(words)
    for index, entry in enumerate(words):
        rest = words[index + 1:]
        if EDITOR_BINARY.search(entry) and (index == 0 or EDITOR_ARGUMENT.search(" ".join(rest))):
            if not BATCH.search(line) and not re.search(r"(^|\s)-{1,2}(version|h|help)\b", " ".join(rest)):
                raise Blocked(EDITOR)
            return
        launched = re.match(r"(.+\.app)/Contents/MacOS/[^/]+$", entry)
        if launched and bundle_kind(cwd / launched[1]) and not BATCH.search(line):
            raise Blocked(f"This shows {os.path.basename(launched[1])}. Start it with -batchmode, which still renders with the GPU.")
        base = os.path.basename(entry)
        if base == "unity_cli_daily.py" or (base == "unity" and (index == 0 or words[index - 1] in ("--", "exec"))):
            return check_unity_cli(rest)
        if base == "emulator" and re.search(r"(^|\s)(-avd\s|@)", " ".join(rest)) and "-no-window" not in rest:
            raise Blocked("The Android emulator opens a window. Add -no-window.")
        if base == "open" and (index == 0 or words[index - 1] in ("--", "exec")):
            return check_open(rest, cwd)
    if words[0].startswith("$") and EDITOR_ARGUMENT.search(line) and not BATCH.search(line):
        raise Blocked(EDITOR)
    if name == "osascript":
        return check_applescript(line)
    interpreter = re.sub(r"[\d.]+$", "", name) in INTERPRETERS or name in INTERPRETERS
    for index, entry in enumerate(words):
        if interpreter and index and re.fullmatch(r"-\w*[ce]", words[index - 1]):
            check_shell(entry, cwd, depth + 1) if name in SHELLS else check_code(entry)
        elif index == 0 or re.search(r"\.(sh|bash|zsh|command|py|c?js|mjs|rb|pl)$", entry) or (interpreter and index == 1):
            check_script(entry, cwd, depth)


def check_shell(text, cwd, depth=0):
    if depth > 3:
        return
    text, bodies = split_heredocs(text)
    for opening, body in bodies:
        if re.search(r"\.cs\b", opening):
            check_csharp(body)
        if re.search(r"\bosascript\b", opening):
            check_applescript(body)
        elif re.search(r"\.(sh|bash|zsh|command)\b", opening) or re.match(r"\s*(\S*/)?(ba|z|da|k)?sh\b", opening):
            check_shell(body, cwd, depth + 1)
        elif re.search(r"\b(python[\d.]*|node|ruby|perl)\b|>\s*\S+\.(py|c?js|mjs)\b", opening):
            check_code(body)
    for words in commands(text, {}):
        if len(words) == 2 and words[0] == "cd" and "$" not in words[1]:
            cwd = cwd / os.path.expanduser(words[1])
        check_words(words, cwd, depth)


def check(event):
    tool, data = event.get("tool_name") or "", event.get("tool_input") or {}
    if tool in ("Write", "Edit"):
        # A project's own Editor tools may open windows. Code written for a test run may not.
        path = str(data.get("file_path", ""))
        if path.endswith(".cs") and re.search(r"/Cache/temp-|/scratchpad/|^/(private/)?tmp/", path):
            check_csharp(str(data.get("content") or data.get("new_string") or ""))
        return
    if tool.endswith("open_application"):
        name = " ".join(str(entry) for entry in data.values())
        if re.search(r"\bunity|com\.unity3d|simulator\b", name, re.I):
            raise Blocked("This brings Unity or Simulator to the front.")
        return
    command = data.get("command")
    if not isinstance(command, str) or not RELEVANT.search(command) and not re.search(r"(^|[\s;&|])\.{0,2}/\S+", command):
        return
    try:
        check_shell(command, Path(data.get("cwd") or event.get("cwd") or os.getcwd()))
    except Blocked:
        raise
    except Exception:  # Unusual shell syntax must not disable the rule or the user's work.
        check_code(command)


def main():
    try:
        event = json.loads(sys.stdin.read() or "{}")
        check(event if isinstance(event, dict) else {})
    except Blocked as reason:
        text = (f"{reason} The user forbids opening any window for Unity work, because it takes over the desktop. "
                f"Do not retry with another visible launch. Windowless testing, screenshots and video: {GUIDE}")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": text}}))
    except Exception:
        pass


if __name__ == "__main__":
    main()
