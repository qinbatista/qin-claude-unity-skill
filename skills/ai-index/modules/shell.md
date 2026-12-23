# Claude shell

[host.md](../../../plugin/claude/host.md) is the entry that the hook names in every session. It links the Unity MCP and official Unity guides. `tests/test_links.py` resolves their links against a built plugin, and `tests/test_official_unity.py` compares the routes with the installed official plugin.

[window_guard.py](../../../plugin/hooks/window_guard.py) enforces [background-only.md](../../../plugin/claude/background-only.md). Add each new visible route, and each false refusal, as a case in `tests/test_window_guard.py`. After a change to [HeadlessCapture.cs](../../../plugin/claude/headless/HeadlessCapture.cs) replay it with `-batchmode` in a Built-in and a URP project, compare known pixels in the PNG and sample the process for on-screen windows.
