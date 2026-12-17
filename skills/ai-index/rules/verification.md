# Verification

Run `python3 -B tools/verify.py`. It tests the alignment on a throwaway home and validates a plugin built from the Qin Unity pack on this computer. After an install add `--installed`.

Check a hook or loading change in a real Claude Code start with an isolated `CLAUDE_CONFIG_DIR`: `claude -p hi --output-format stream-json --verbose` lists the loaded Skills in its `init` event, even without a login.
