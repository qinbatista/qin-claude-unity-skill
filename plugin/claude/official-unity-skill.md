# Work with Unity's official Skill

Unity publishes its own Claude plugin, `unity`, whose single listed Skill `unity:using-unity` indexes engine guides. Both that Skill and this pack describe themselves as the start for any Unity task. Start here: this pack owns the engineering rules and hands engine topics it does not cover to the official guides.

Checked on 2026-12-17 against plugin `0.1.10-beta` (35 guides). The plugin is a beta and its guides change between versions. When its index disagrees with the tables below, trust the index for what exists and this page for who leads.

## Open an official guide

1. Check that `unity:using-unity` is in the session's Skill list. If it is absent, continue with this pack and the Unity documentation for the project's Editor or package version, and say that the official guide was unavailable. Installing it is the user's call.
2. Invoke `unity:using-unity` with the Skill tool. Its output prints its base directory, which differs by install method and machine, so never store that path.
3. Read the one guide that matches, `references/<guide>/<guide>.md`, and only the files it names for the current step.
4. Apply the [conflict rules](#when-the-two-disagree), then finish with the [runtime cost review](../skills/unity-performance-skill/SKILL.md#review-every-unity-task).

## Official guide leads

This pack has no full procedure for these topics. Use the guide for the engine steps, and keep this pack's rules for C#, data ownership, asset identity, CLI runs and verification.

| Topic | Official guide | Rules from this pack that still apply |
| --- | --- | --- |
| Online multiplayer, voice and text chat | `build-multiplayer-game`, `setup-vivox-voice-chat` | Replicated ScriptableObject state uses [RealtimeOnline](../skills/unity-code-skill/references/so-unity-netcode.md) |
| Sign-in, leaderboards, remote config, battle pass | `build-live-game` | [Owner for server data](../skills/unity-code-skill/references/so-data-controller.md#choose-the-owner-for-server-data) |
| In-app purchases | `implement-in-app-purchases` | [Purchase and durable side effects](../skills/unity-code-skill/references/unity-service-integration.md#purchase-and-durable-side-effects) |
| Ads and mediation | `levelplay-unity-integration` | [Provider boundary](../skills/unity-code-skill/references/unity-service-integration.md#stable-boundary) |
| 2D physics, 3D collision faults, navigation | `create-2d-physics`, `fix-3d-physics-collisions`, `initialize-ai-navigation` | `unity-performance-skill` for the choice of physics model |
| Audio routing, memory and CPU | `audio-setup-mixers`, `optimize-audio` | |
| URP migration, post-processing, renderer features, custom graph nodes | `migrate-birp-to-urp`, `urp-postprocessing`, `validate-urp-render-graph-renderer-feature`, `shader-graph-create-custom-node` | `unity-effects-skill` for the shader or effect itself |
| Tile palettes, pixel-perfect cameras, sprite slicing and structure | `create-tile-palette-or-rule-tiles`, `2d-pixel-perfect`, `sprite-editor`, `sprite-segment-3x3grid` | `unity-assets-skill` for PPU, import settings and subasset IDs |
| XR, Web builds, Pixyz imports | `create-xr`, `optimize-web`, `asset-transformer-toolkit` | |
| Existing uGUI or IMGUI, TextMesh Pro | `ui-ugui`, `ui-imgui`, `optimize-text-mesh-pro` | New screens follow `unity-ui-skill` |
| Packages, Editor search, graph tools | `unity-package-management`, `generate-editor-search-query`, `build-gtk` | |
| First playable loop, art direction, polish | `craft-game-floors` | The game's own design, art and scope decisions |

## This pack leads

Start with the owner on the left; the [task menu](../skills/unity-code-skill/references/global-skill-routing.md#choose-by-task) links each Skill. Open the official guide only for an engine API, command or package step that the Skill leaves open.

| Start here | Official guide for engine detail |
| --- | --- |
| `unity-ui-skill` for screens | `ui`, `ui-uitk` |
| `unity-ui-skill`, section *Localized content* | `localize-unity-project` |
| `unity-assets-skill` for atlas grouping, padding and formats | `manage-sprite-atlas` |
| [Unity CLI](../skills/unity-code-skill/references/unity-cli.md#standalone-cli) and the [Editor channel](unity-mcp.md#choose-the-channel) | `unity-cli`, `unity-pipeline` |
| [Install Unity packages](../skills/unity-code-skill/references/unity-cli.md#install-only-required-unity-packages), then `unity-performance-skill` mobile frame pacing for a new game | `new-unity-project` |

## When the two disagree

The order is the user's request, the project's rules, this pack, then the official guide. The official guide wins on engine facts for the project's Editor version: API names, package versions, command syntax and supported settings.

| Official default | Follow instead |
| --- | --- |
| `ui` picks uGUI for a new runtime UI and leans to uGUI on mobile | Build new screens in UI Toolkit. Keep a working Canvas in uGUI. |
| `unity-cli` installs the CLI with a downloaded script when it is missing | Ask before installing the CLI itself, a CLI plugin or a project package. Editors and modules follow [install only required Unity packages](../skills/unity-code-skill/references/unity-cli.md#install-only-required-unity-packages). |
| `unity-cli` always uses the latest CLI | Use the [daily update launcher](../skills/unity-code-skill/references/unity-cli.md#standalone-cli). A pinned version stays pinned. |
| Commands run in the shell's current directory | Run from a [tagged Cache workspace](../skills/unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations) and close it. |
| Guides open an Editor with `unity open` | [Background-only operations](../skills/unity-code-skill/references/unity-cli.md#background-only-unity-operations): use batch commands or an Editor that is already running. [Work without opening a window](background-only.md) covers screenshots and video. |
| `unity-cli` stops at a clean console and takes no screenshots | A clean console is the first check. Verify the changed behavior with `unity-testing-skill`, with captures for visual work. |
| `new-unity-project` links Unity Cloud and adds anonymous accounts by default | Ask before linking Cloud, signing in, activating a license, accepting terms or adding services. |
| `manage-sprite-atlas` generates prebuild scripts | Reuse the project's atlas owner. Add a generator only when the user wants one. |
