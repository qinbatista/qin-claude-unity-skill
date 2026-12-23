# Unity MCP and the Editor channel

This pack supplies Qin's Unity engineering rules (ownership, data contracts, verification, runtime cost). Live Editor control comes from Unity's CLI or an MCP server. For Unity's engine guides see [Work with Unity's official Skill](official-unity-skill.md).

Facts below were checked on 2026-12-14 against Unity's MCP announcement (https://unity.com/blog/unity-ai-mcp-how-to-get-started, open beta) and the official plugin README (https://github.com/Unity-Technologies/unity-agent-plugin). Unity marks both as beta and changes them often: re-read those pages before relying on a command, and record the date you verified it. The `unity command` row and the plugin section were checked on 2026-12-17 against plugin `0.1.10-beta`.

## Choose the channel

| Need | Use |
| --- | --- |
| Inspect or change the live scene, GameObjects, component values, console, build settings in an open Editor | The channel the project declares. Otherwise `unity command --project-path <project>` when the project has the `com.unity.pipeline` package (Unity 6.0+), which Unity recommends over MCP for clients with a shell. Otherwise the configured Unity MCP server |
| Headless, reproducible runs: tests, imports, builds, replays, CI, anything a reviewer must re-run | Unity CLI batch mode from a tagged Cache run ([Unity CLI](../skills/unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations)) |
| Unity-authored engine guides | [Unity's official Skill](official-unity-skill.md#open-an-official-guide), when installed |
| Architecture, data ownership, asset identity, verification, runtime cost, Qin project conventions | This pack's Skills |

Project rules come first: when a project declares its own Editor bridge, MCP server or CLI workflow, use that. A batch-mode run cannot open a project that an Editor already has open; close the run you started or use the Editor channel instead.

## Unity's MCP server (AI Assistant package)

- Requirements stated by Unity: Unity 6 (6000.0) or later, the AI Assistant package, a project connected to Unity Cloud and access to Unity's AI beta. The bridge starts with the Editor, so the Editor must be running. Use it only with an Editor that the user already opened; never open one for it.
- The user does the setup in the Editor: **Edit › Project Settings › AI › Unity MCP › Integrations**, select Claude Code, **Configure**. The first connection must be accepted on the same page by the user. A manual setup points an MCP entry at Unity's relay binary with `--mcp` (macOS arm64: `~/.unity/relay/relay_mac_arm64.app/Contents/MacOS/relay_mac_arm64`).
- Unity lists tools for scene management, script editing, console access, GameObject inspection and build settings, plus project-registered custom C# tools (for example `Unity_ReadConsole`).

## Unity's Claude Code plugin

- Two install methods: the **Unity** entry in the Claude app's plugin directory, which follows the account, or `claude plugin marketplace add Unity-Technologies/unity-agent-plugin` followed by `claude plugin install unity@unity-agent-plugin`. Use one per machine. Either way its entry point is `/unity:using-unity`.
- [Work with Unity's official Skill](official-unity-skill.md) owns the split of topics and the conflict rules.
- Unity warns that its skills edit scripts, scenes and assets and that not every change can be undone from the Editor: commit or stash first.

## Community servers

Open-source servers such as `CoplayDev/unity-mcp` (MIT) also exist. Use one only when the project already declares it or the user asks; check its current version and tool list instead of assuming.

## Rules for any Editor channel

1. **Installation is the user's call.** Adding a marketplace, plugin, MCP server, Unity package or Cloud connection is an external installation: do it only on an explicit request, at the scope the user chooses (`claude mcp add --scope project` writes the shared `.mcp.json`; user scope stays private). Never weaken permission settings to make a tool run.
2. **Check what is live.** `claude mcp list` (or `/mcp`) shows connected servers; tools appear as `mcp__<server>__<tool>`. If the expected server is absent or disconnected, say so and continue with CLI batch mode or read-only file inspection.
3. **Edits keep asset identity.** Scene, Prefab and asset edits made through MCP follow [Assets](../skills/unity-assets-skill/SKILL.md#replace-an-asset-and-delete-the-old-version): preserve `.meta` GUIDs and serialized references, and save explicitly. An unsaved Editor change is not a delivered change.
4. **Evidence comes from saved state.** An MCP reply proves the Editor's in-memory state at that moment. Confirm deliverables from saved files, a fresh import or a native test run, and attribute each result to the channel that produced it.
5. **Runtime cost still applies.** Finish every Unity change with the [runtime cost review](../skills/unity-performance-skill/SKILL.md#review-every-unity-task), whatever channel made the change.
6. **Clean up.** Close Play Mode sessions, temporary scenes and objects you created, and any batch run you launched; leave the user's open Editor and its unrelated state untouched.
