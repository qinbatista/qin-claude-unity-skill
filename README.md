# qin-claude-unity-skill

Qin's Unity Skills for [Claude Code](https://code.claude.com/docs), packaged as one plugin and installed once for every project on the machine. Chinese: [README.zh.md](README.zh.md).

For Unity UI Toolkit screen adaptation, use the [web guide](https://qinbatista.github.io/qin-unity-skills/), [blank per-screen record](plugin/skills/unity-ui-skill/references/screen-adaptation-record.md) and [Gold Panner casebook](plugin/skills/unity-ui-skill/references/gold-panner.md). The casebook follows a portrait game through both Duo cover rotations, an unfolded window, a separating hinge and a return to the original page.

One [Unity task menu](plugin/skills/unity-code-skill/references/global-skill-routing.md#choose-by-task) routes to the Skills in this pack. Start there or invoke `/qin-claude-unity-skill:unity-code-skill` for mixed or unfamiliar Unity work. A known domain can start at its own Skill. Each operation links to its rules and verification. The [section reader](plugin/skills/unity-code-skill/references/global-skill-routing.md#read-one-section) can return just those headings. Install the general pack `qin-claude-skills` alongside it for task execution, Git, scratch management, memory and verification.

[Unity Tech Explain](plugin/skills/unity-tech-explain-skill/SKILL.md) starts at the field, component or Inspector control the user touches. Its three unnumbered sections show the usual call, the result in play and the next relevant step. It applies across Unity domains. See the [ScriptableObject storage walkthrough](plugin/skills/unity-tech-explain-skill/references/scriptableobject-storage.md) and [automatic routing in Claude Code](plugin/skills/unity-code-skill/references/global-skill-routing.md#automatic-routing-in-claude-code).

Every Unity task ends with a [runtime cost review](plugin/skills/unity-performance-skill/SKILL.md#review-every-unity-task). For example, a coin can follow the player within pickup range while the CPU owns its reward. A burst of decorative sparks can share an effect emitter. Unity Performance explains how to choose those designs and test the busiest frame, overlapping events and teardown. The installed [optimization casebook](plugin/skills/unity-performance-skill/references/performance-cases.md) includes a native replay command. Use it to select cases and add receiving-game regressions for costs uncovered during ordinary feature work. The [verified Unity replay](examples/performance-cases/Verification.json) records the Editor, packages, fixture hash and individual case outcomes.

For 2D water flow and water spells, [choose a water simulation](plugin/skills/unity-effects-skill/references/fluid-mixer.md#choose-the-water-simulation). The [water matrix](plugin/skills/unity-effects-skill/references/water-scenario-matrix.md) runs 37 native subjects across 34 composer profiles, including gates and reservoirs, overhead currents, interactive casts and input extremes. The [named template library](plugin/skills/unity-effects-skill/references/water-template-library.md) authors each recorded subject and preserves both five-metre rain editions. The [matrix receipt](examples/fluid-mixer/ScenarioMatrix.json) binds the 37 movies to both native capture trees and records the authoring sweep. For a top-view moving vessel, [fit the solved surface to the bowl rim](plugin/skills/unity-effects-skill/references/bowl-projection.md) and validate the dry exterior in the real gameplay camera. The [16 original recipes](plugin/skills/unity-effects-skill/references/water-recipes-2d.md) include their inputs, contacts and game-camera steps. The [native runner](plugin/skills/unity-effects-skill/references/fluid-mixer.md#reproduce-twice-from-the-installed-skill) exports each subject as a full-rate film. The [side-view replays](examples/fluid-mixer/SideView.json) cover the seven starting forms, a hit-triggered curtain and a continuously fed waterfall. [Author a channel prefab](plugin/skills/unity-effects-skill/references/channel-water.md#author-another-water-body) for rivers, shoreline advance and return, or water sloshing inside a basin. [Generate rain, a ledge drip or a fountain from a parameter brief](plugin/skills/unity-effects-skill/references/fluid-mixer.md#author-a-water-effect-from-parameters). The [generation receipt](examples/fluid-mixer/SideWaterGeneration.json) records the native physics, authored asset identities and films. The two native receivers verify depth-invariant framing and match the solver states across the renderer change.

For side-view rain over a riverbed, [replay the five-metre cloudburst](plugin/skills/unity-effects-skill/references/wide-cloudburst.md). For rain seen from above, [stage a shower on a woodland pool](plugin/skills/unity-effects-skill/references/rain-on-water.md). The [woodland film](plugin/skills/unity-effects-skill/assets/rain-study-preview.mp4) and its [wave measurements](examples/fluid-mixer/RainStudy.json) follow an isolated first drop through a dense shower and settling water.

For phase-animated material studies, the [2D water, sky and spell catalog](plugin/skills/unity-effects-skill/references/flow-sky-2d.md) pairs 24 editable surfaces with an XY prefab, an optional URP Shader Graph and a per-subject graphics replay. Watch the [chaptered film](plugin/skills/unity-effects-skill/assets/flow-sky-2d.mp4) or use the [numbered frame index](examples/flow-sky-2d/Subjects.jpg) and [native results](examples/flow-sky-2d/Replay.json).

For particle effects, [design one VFX Graph](plugin/skills/unity-effects-skill/references/graph-and-shader.md#design-one-vfx-graph) from its particle budget, forces, contacts and output. [Import five editable examples or watch their three independent creations](examples/particle-graphs/README.md). The rain graph includes falling drops and contact-triggered spray in one component.

## Install

Requirements: Claude Code 2.1 or newer, Python 3.9+. Details: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

```bash
python3 -B tools/install.py
```

The installer copies `plugin/` to `~/.claude/skills/qin-claude-unity-skill/` (or under `$CLAUDE_CONFIG_DIR`). Claude Code loads it in every project as the plugin `qin-claude-unity-skill@skills-dir` from the next session. In a Unity project its SessionStart hook adds one routing line and reports outstanding tagged Unity runs; elsewhere it stays silent. The installer keeps receipts and backups in `~/.claude/qin-skill-packs/`, refuses to overwrite a folder it does not own, reports duplicate Skills and never edits `settings.json`, `CLAUDE.md` or any Codex directory.

### Install from GitHub

Without a local checkout, Claude Code can install the pack straight from this repository:

```bash
claude plugin marketplace add qinbatista/qin-claude-unity-skill
claude plugin install qin-claude-unity-skill@qin-claude-unity-skill
```

Update with `claude plugin marketplace update qin-claude-unity-skill` followed by `claude plugin update qin-claude-unity-skill@qin-claude-unity-skill`.
Use one method per machine: a GitHub install and a `tools/install.py` install of the same pack would
load its Skills twice, and `tools/status.py` reports that as a conflict.

| Task | Command |
| --- | --- |
| Update from this checkout | `python3 -B tools/update.py` (`--pull` fast-forwards the checkout first) |
| Status, drift, conflicts | `python3 -B tools/status.py` |
| Roll back | `python3 -B tools/rollback.py` |
| Uninstall | `python3 -B tools/uninstall.py` (`--purge-backups` also removes backups and receipt) |
| Verify source and install | `python3 -B tools/verify.py [--installed]` |

Skills trigger from natural language ("优化 Unity 内存", "用 UI Toolkit 做一个设置界面", "检查这段 Unity C#") or directly as `/qin-claude-unity-skill:<skill>`. For a live Editor connection, see [Unity MCP and the Editor channel](plugin/skills/unity-code-skill/references/unity-mcp.md). With Unity's official `unity` plugin installed, [its guides cover the engine topics this pack leaves out](plugin/skills/unity-code-skill/references/official-unity-skill.md).

## Contribute changes

This repository is maintained locally by its owner; see [CONTRIBUTING.md](CONTRIBUTING.md) and the [contribution workflow](plugin/skills/unity-code-skill/references/contributing.md#submit-a-skill-change). Explain what the existing guidance leaves unresolved, why the new approach is worth sharing, and how you verified it.

## Examples

The [illustrated image optimization replay](examples/image-optimization/README.md) shows one ground tile across two platforms, oak trees with adjustable trunks, compact UI artwork at several sizes, a real target import and a packed Sprite Atlas. Open the Unity captures beside the source pieces, or [reproduce every image case from the installed pack](plugin/skills/unity-performance-skill/references/performance-cases.md#replay-the-image-optimization-examples).

The [Charge Pulse sample](examples/charge-pulse/README.md) follows one button press through gameplay code, UI, animation and an effect. Start with the [project structure](examples/charge-pulse/CASEBOOK.md#project-structure) or open any of the 52 cases.

> Read this Unity project's rules and use the matching Skills to repair a Charge button that admits a second request while its animation is playing. Verify the actual input and replay path.

In Charge Pulse, follow the button binding to the controller that admits the request. The Play Mode case `NativeButtonPlaysTheEffectAndRecyclesForAnotherPulse` checks duplicate requests during playback and submits the button again after recycling. With both packs installed, the general Skills cover task scope, scratch and delivery, and the Unity Skills cover the controller, UI, animation and native test. [Native test](examples/charge-pulse/Assets/Editor/Tests/ChargePulseTests.cs) · [Four repeatable C# writing prompts](.claude/skills/testing-skill/references/csharp-writing-regression.md)

The [Job State Batches sample](examples/job-state-batches/README.md) contains five Unity scenes and native tests for Job-owned movement, completed-state events and Controller-owned presentation.

For a reusable gameplay foundation, the [Singleton Manager](plugin/skills/unity-code-skill/references/unity-game-code-structure-design.md#singleton-managers) owns one runtime [ScriptableObject with a local save file](plugin/skills/unity-code-skill/references/unity-lifecycle-and-serialization.md#scriptableobject-local-files). Both references include the C# base and a working consumer.

The [SODataController template](plugin/skills/unity-code-skill/references/so-data-controller.md) ships as `script/SODataController/` with five storage modes and one optional wrapper per service under `Proviers/`. Copy the Skill's `assets/script` into the receiving project's `Assets` as described in the [setup and runnable walkthrough](plugin/skills/unity-code-skill/assets/script/SODataController/Usage.md). The [pickup](plugin/skills/unity-code-skill/assets/script/SODataController/Examples/Pickups/PickupController.cs) assigns `value = 5`. Its Editor demo shows the request, acknowledgement and restored value in execution order.

| Skill | What to inspect |
| --- | --- |
| [Unity Code](plugin/skills/unity-code-skill/SKILL.md) | [C# style and runtime ownership](examples/charge-pulse/CASEBOOK.md#unity-code) · [Charge controller](examples/charge-pulse/Assets/Scripts/ChargePulse/ChargePulseController.cs) |
| [Game Assets List](plugin/skills/unity-game-assets-list-skill/SKILL.md) | [Build an offline package gallery](plugin/skills/unity-game-assets-list-skill/SKILL.md#inspect-a-package) · [Gold Panner Release 78](plugin/skills/unity-game-assets-list-skill/references/gold-panner.md) |
| [Unity Assets](plugin/skills/unity-assets-skill/SKILL.md) | [Prefab placement, asset moves and imports](examples/charge-pulse/CASEBOOK.md#unity-assets) · [1,000 PPU, tiled ground and adjustable trees](plugin/skills/unity-assets-skill/references/texture-intake.md#build-resizable-world-sprites) |
| [Unity UI](plugin/skills/unity-ui-skill/SKILL.md) | [Resizable buttons and panels](plugin/skills/unity-ui-skill/references/artwork-intake.md#resize-buttons-and-panels) · [Screen layout configuration](plugin/skills/unity-ui-skill/assets/screen-layouts.json) · [Five responsive layouts](examples/charge-pulse/README.md#responsive-ui-cases) · [Toolkit and Canvas input and localization](examples/charge-pulse/CASEBOOK.md#unity-ui) |
| [Unity iPhone Duo](plugin/skills/unity-iphone-duo-skill/SKILL.md) | [Device sequence](plugin/skills/unity-iphone-duo-skill/SKILL.md#run-the-device-sequence) · [Regression cases and lesson recording](plugin/skills/unity-iphone-duo-skill/references/regression-and-lessons.md) |
| [Unity Animation](plugin/skills/unity-animation-skill/SKILL.md) | [Clips, transitions, Blend Trees and rigs](examples/charge-pulse/CASEBOOK.md#unity-animation) |
| [Unity Effects](plugin/skills/unity-effects-skill/SKILL.md) | [Particles, shaders, Graph bindings and replay](examples/charge-pulse/CASEBOOK.md#unity-effects) |
| [Unity Performance](plugin/skills/unity-performance-skill/SKILL.md) | [C# hot paths, pooling and asset lifetimes](plugin/skills/unity-performance-skill/references/runtime-code.md) · [Simulation, physics and visual effects in 2D](plugin/skills/unity-performance-skill/references/simulation-and-effects.md) · [Before-and-after measurement](plugin/skills/unity-performance-skill/references/measure-and-verify.md) |
| [Unity Testing](plugin/skills/unity-testing-skill/SKILL.md) | [Native tests and evidence checks](examples/charge-pulse/CASEBOOK.md#unity-testing-and-repository-skills) · [Run the cases](examples/charge-pulse/CASEBOOK.md#run-the-cases) |
| [Unity Tech Explain](plugin/skills/unity-tech-explain-skill/SKILL.md) | [ScriptableObject storage from reward to restart](plugin/skills/unity-tech-explain-skill/references/scriptableobject-storage.md) |

<details>
<summary>All 52 cases by name</summary>

- **Code** [C01 Explicit type and result ownership](examples/charge-pulse/CASEBOOK.md#c01) · [C02 Empty wrapper, recursion and call layout](examples/charge-pulse/CASEBOOK.md#c02) · [C03 Input, state and callbacks](examples/charge-pulse/CASEBOOK.md#c03) · [C04 Continuous frame work](examples/charge-pulse/CASEBOOK.md#c04) · [C05 Fixed-step physics and late presentation](examples/charge-pulse/CASEBOOK.md#c05) · [C06 Deadline and cancellation](examples/charge-pulse/CASEBOOK.md#c06) · [C07 Job and slot ownership](examples/charge-pulse/CASEBOOK.md#c07) · [C08 Managed allocation](examples/charge-pulse/CASEBOOK.md#c08) · [C09 Pool capacity and material ownership](examples/charge-pulse/CASEBOOK.md#c09) · [C10 Async lifecycle](examples/charge-pulse/CASEBOOK.md#c10) · [C11 C# content escaping](examples/charge-pulse/CASEBOOK.md#c11) · [C12 Addressables and late arrivals](examples/charge-pulse/CASEBOOK.md#c12) · [C13 Durable provider side effect](examples/charge-pulse/CASEBOOK.md#c13) · [C14 Authored and runtime data](examples/charge-pulse/CASEBOOK.md#c14)
- **Assets** [A01 Prefab and scene ownership](examples/charge-pulse/CASEBOOK.md#a01) · [A02 File move and serialized consumers](examples/charge-pulse/CASEBOOK.md#a02) · [A03 Dynamic loading](examples/charge-pulse/CASEBOOK.md#a03) · [A04 Texture geometry](examples/charge-pulse/CASEBOOK.md#a04) · [A05 Data texture and alpha](examples/charge-pulse/CASEBOOK.md#a05) · [A06 Native assembly placement](examples/charge-pulse/CASEBOOK.md#a06) · [A07 Serialized name migration](examples/charge-pulse/CASEBOOK.md#a07)
- **UI** [U01 Native host and semantic tree](examples/charge-pulse/CASEBOOK.md#u01) · [U02 Geometry and hit area](examples/charge-pulse/CASEBOOK.md#u02) · [U03 Insets and localization](examples/charge-pulse/CASEBOOK.md#u03) · [U04 Destination, modal input and recovery](examples/charge-pulse/CASEBOOK.md#u04) · [U05 Existing Canvas and sliced art](examples/charge-pulse/CASEBOOK.md#u05)
- **Animation** [M01 One-shot and exact action timing](examples/charge-pulse/CASEBOOK.md#m01) · [M02 Cancellation and stale event](examples/charge-pulse/CASEBOOK.md#m02) · [M03 Loop continuity](examples/charge-pulse/CASEBOOK.md#m03) · [M04 One-dimensional Blend Tree](examples/charge-pulse/CASEBOOK.md#m04) · [M05 Two-dimensional Blend Tree](examples/charge-pulse/CASEBOOK.md#m05) · [M06 Direct Blend Tree, Any State and overrides](examples/charge-pulse/CASEBOOK.md#m06) · [M07 Native blended pose](examples/charge-pulse/CASEBOOK.md#m07) · [M08 Two-bone native skin](examples/charge-pulse/CASEBOOK.md#m08) · [M09 GIF timestamps and paired playback](examples/charge-pulse/CASEBOOK.md#m09) · [M10 Spine inventory and parity boundary](examples/charge-pulse/CASEBOOK.md#m10)
- **Effects** [E01 Reference and dependency ownership](examples/charge-pulse/CASEBOOK.md#e01) · [E02 Particle setup and capacity](examples/charge-pulse/CASEBOOK.md#e02) · [E03 Seven phases and replay](examples/charge-pulse/CASEBOOK.md#e03) · [E04 Independent transparent coverage](examples/charge-pulse/CASEBOOK.md#e04) · [E05 Shape progression](examples/charge-pulse/CASEBOOK.md#e05) · [E06 Retraction from the current value](examples/charge-pulse/CASEBOOK.md#e06) · [E07 Shader Graph function binding](examples/charge-pulse/CASEBOOK.md#e07) · [E08 VFX Graph command binding](examples/charge-pulse/CASEBOOK.md#e08) · [E09 Material reuse and resource release](examples/charge-pulse/CASEBOOK.md#e09)
- **Testing** [T01 Scope to the actual consumer](examples/charge-pulse/CASEBOOK.md#t01) · [T02 Report integrity](examples/charge-pulse/CASEBOOK.md#t02) · [T03 Artifact identity](examples/charge-pulse/CASEBOOK.md#t03) · [T04 Cold, warm and memory scope](examples/charge-pulse/CASEBOOK.md#t04) · [T05 Asset, UI and media proof](examples/charge-pulse/CASEBOOK.md#t05) · [T06 Routing and release checks](examples/charge-pulse/CASEBOOK.md#t06) · [T07 Scene transition, disposal and reentry](examples/charge-pulse/CASEBOOK.md#t07)

</details>

To use the cases on another Unity project, start with its rules and registered workflows. The public Skills supply portable methods. Follow the [Unity CLI workflow](plugin/skills/unity-code-skill/references/unity-cli.md) for background execution and standalone CLI updates. For a YoFaAssets-linked game, see the [shared workflow map](docs/yofaassets-comparison.md).

The [project AI index](skills/ai-index/SKILL.md) and [test map](.claude/skills/testing-skill/SKILL.md) cover this repository. Maintenance: [CLAUDE.md](CLAUDE.md), [architecture](docs/ARCHITECTURE.md), [authoring guidelines](docs/AUTHORING.md), [Claude Code upgrades](docs/UPGRADE.md), [Codex parity](docs/CODEX_PARITY.md), [CHANGELOG](CHANGELOG.md).
