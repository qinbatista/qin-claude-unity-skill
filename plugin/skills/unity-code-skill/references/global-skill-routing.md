# Unity Skill routing

Apply project rules first. For a linked game read the registered YoFaAssets task entry, matching workflow and mandatory sources.

The Skill library offers adaptable defaults. Use the approach that best solves the task and verify it against the receiving project's requirements. When the shared guidance falls short, [improve it and submit the change](contributing.md#submit-a-skill-change).

## Choose by task

Pick the result below, open its domain menu, then read the linked headings for that operation. Direct Skill calls start at their domain menu. Open [Unity Tech Explain](../../unity-tech-explain-skill/SKILL.md) whenever the user asks for a Unity explanation, including when another domain supplies the technical answer. Before finishing a Unity task, [review the affected runtime costs](../../unity-performance-skill/SKILL.md#review-every-unity-task).

| Requested result | Start here |
| --- | --- |
| Explain how a Unity Skill, concept, code path or Editor workflow works and how to use it | [Unity Tech Explain](../../unity-tech-explain-skill/SKILL.md#write-the-answer) |
| Implement, fix or review C#, gameplay ownership, Jobs, GC, SDKs or serialization | [Code](../SKILL.md) |
| Install Unity or add Windows, Android, iOS or other Build Support | [Install only required Unity packages](unity-cli.md#install-only-required-unity-packages) |
| Connect a server, change a backend endpoint or apply server-sent gameplay values | [Choose the owner for server data](so-data-controller.md#choose-the-owner-for-server-data) |
| Design ScriptableObject data, share values across Controllers or evolve a save schema | [SO contracts and old-format replay](scriptableobject-data-contracts.md#design-and-review-a-data-owner) |
| Read or assign a property on an SO, enforce UI-direct SO interaction with local persistence and rollback, or review the Gold Panner case study | [UI-direct SO rules and rollback](so-data-controller.md#ui-direct-so-interaction-local-persistence-and-server-rollback) · [SODataController modes](so-data-controller.md#choose-one-mode-per-domain) · [Gold Panner case study](so-gold-panner-case.md) · [Run the pickup walkthrough](so-data-controller.md#run-the-pickup-walkthrough) |
| Repeated whole-file writes or uploads after small gameplay edits | [Dirty LocalFile checkpoints, backup notifications and measured I/O](so-data-controller.md#batch-whole-file-saves) |
| Back up an offline-first save to an optional cloud provider | [Choose the data owner](so-data-controller.md#choose-the-owner-for-server-data), then follow [local-first cloud saves](local-first-cloud-saves.md#implement-a-local-first-save) for that save's backup. |
| Open asset review mode directly from any local Unity project, reopen its live scene website or retire obsolete UI art | [Game asset review](../../unity-game-assets-list-skill/SKILL.md#open-asset-review-mode) |
| Optimize textures, prove live use, size flipbooks at maximum zoom, check 4K art and duplicates, or verify replacements | [Texture review and optimization](../../unity-game-assets-list-skill/SKILL.md#review-and-optimize-textures) |
| Audit each asset's pixels or disk size, check in-game use, trace skill IDs, exclude test VFX or safely remove unused art | [Game Assets List audit](../../unity-game-assets-list-skill/SKILL.md#choose-an-operation) |
| Review a fresh APK, Android App Bundle or IPA, inspect an existing package, or list upcoming Player inputs and Addressables | [Game Assets List](../../unity-game-assets-list-skill/SKILL.md) |
| Place or move assets, or inspect, import or compress an image, including 2D Sprites, 3D textures and UI art | [Assets](../../unity-assets-skill/SKILL.md) |
| Edit or replace any Unity asset, including during AI updates or testing | [Replace an asset and delete the old version](../../unity-assets-skill/SKILL.md#replace-an-asset-and-delete-the-old-version) |
| Generate or crop art at the game's size, right-size a world Sprite at 1000 PPU, or resize repeatable art | [World sprites](../../unity-assets-skill/SKILL.md#choose-an-operation) · [UI artwork](../../unity-ui-skill/SKILL.md#choose-an-operation) · [Replay the image examples](../../unity-performance-skill/references/performance-cases.md#replay-the-image-optimization-examples) |
| Build or repair a UI Toolkit screen, use the common screen record, or reflow a portrait game into landscape | [Unity UI](../../unity-ui-skill/SKILL.md) for layout, artwork, localization and input |
| Adapt or test iPhone Duo outer and inner displays, cold launch, live folding or physical touch | [Unity iPhone Duo](../../unity-iphone-duo-skill/SKILL.md) |
| Author motion, fix a jittering gait or sliding foot, or change Animator, 2D rig, Spine or 3D clip playback | [Animation](../../unity-animation-skill/SKILL.md) |
| Create or verify 2D water flow, a water spell, a waterfall or fluid collisions | [Effects operations for simulated water](../../unity-effects-skill/SKILL.md#choose-an-operation) |
| Preview a star field, aurora or explicitly requested animated material study | [Effects operations for material studies](../../unity-effects-skill/SKILL.md#choose-an-operation) |
| Create a 2D Sprite Lit shader or a 3D mesh shader | [Effects shader operations](../../unity-effects-skill/SKILL.md#choose-an-operation) |
| Change particles, VFX Graph, Shader Graph, material lighting, emission, overdraw or motion inside an effect | [Effects](../../unity-effects-skill/SKILL.md) |
| Reproduce a fault, choose a runner, profile a frame or verify runtime behavior | [Testing](../../unity-testing-skill/SKILL.md) |
| Create a mobile game with frame pacing by default, restore a mobile receiver, or choose FPS tiers from thermal, memory, power or frame timing | [Mobile frame pacing](../../unity-performance-skill/SKILL.md#integrate-mobile-frame-pacing) |
| Choose a simulation or physics model, remove recurring work, reuse effects, or manage asset lifetimes | [Performance](../../unity-performance-skill/SKILL.md) |
| Diagnose CPU, GC, GPU time, texture size or an unexplained frame spike | [Optimization by cost](#optimize-by-cost) |
| Build a Player for testing, or verify a package already produced | [Build](../../unity-testing-skill/SKILL.md#test-packaging) or [inspect an existing package](../../unity-testing-skill/SKILL.md#existing-test-package) |
| Add multiplayer, voice chat, live services, purchases, ads, audio, physics, navigation, tilemaps, URP features, XR, a Web build or another engine topic without its own row | [Work with Unity's official Skill](official-unity-skill.md#official-guide-leads) |
| Configure scene lighting, a 2D or 3D system, Player Settings or release distribution | [Project settings and release](#project-settings-and-release) |

Add a second domain for an actual dependency, change or proof. Apply the asset replacement procedure whenever work in any domain supersedes an existing Unity asset. Audit any Unity image touched through Assets. Launch CLI, tests and capture tools from a [tagged project Cache workspace](unity-cli.md#unity-cli-and-recording-output-locations). [Remove task-owned files and review earlier runs](unity-cli.md#close-a-unity-task-and-recover-interrupted-runs) when finishing or recovering work. A lookup ends at the rule. A change includes prerequisites and verification at the real consumer. Follow the headings or pass a menu fragment such as `"#optimize-by-cost"` to the [section reader](#read-one-section).

## Optimize by cost

During feature implementation and whole-game audits, follow the [mobile content review](../../unity-performance-skill/SKILL.md#review-every-unity-task) for projected resolution, scene residency, reuse, atlas batching and device measurements.

Use [Unity Performance](../../unity-performance-skill/SKILL.md#choose-an-operation) for runtime code and architecture decisions. Pick the measured symptom. For a change bind the workload, target and acceptance metric, then replay under the same conditions.

| Evidence or question | Next operation |
| --- | --- |
| Slow frame with unknown cause, cold start or growth on scene reentry | Use [Testing](../../unity-testing-skill/SKILL.md#choose-an-operation) for frame pacing and memory first. Use the observed CPU, GPU, loading or residency evidence to select one owner. |
| Managed allocations, Job scheduling, recurring CPU work or unreleased leases | Use [Code](../SKILL.md#choose-an-operation) for the allocating operation, Job boundary or resource lifetime. Calibrate an allocation claim. |
| Repeated SO instances, whole-file saves, queued cloud writes or match updates | [Audit storage cost by mode](so-data-controller.md#audit-storage-cost-by-mode). Count changed and unchanged assignments separately at the file, provider or remote consumer. |
| Texture download size, GPU format, atlas residency or Crunch | Use [Assets](../../unity-assets-skill/SKILL.md#choose-an-operation) for the target format and actual consumer. Measure delivery bytes and residency separately. |
| Shader cost, transparent overdraw, particles or concurrent effect load | Use [Effects](../../unity-effects-skill/SKILL.md#choose-an-operation) for the actual renderer and matched native load. |

## Project settings and release

Select the owner of the setting in the receiving project. For scene lights, Light2D or 3D light baking, use its lighting and render-pipeline workflow. For model import, physics or 2D/3D system configuration, resolve the project's importer, system or settings owner. For Player Settings, signing, store submission and release distribution, use the declared configuration or publishing workflow. A test build has its own [packaging route](../../unity-testing-skill/SKILL.md#test-packaging).

For uncovered engine behavior use [Unity's official Skill](official-unity-skill.md#open-an-official-guide) or the documentation for the installed Unity or package version. A material shading change, Sprite import or rig task can start at its existing Effects, Assets or Animation operation.

## Read one section

Run the [reader](../scripts/read_topic.py) without arguments for the task menu or pass a menu fragment such as `"#optimize-by-cost"`. For any Skill in the menu, pass its installed name or the part between `unity-` and `-skill`. For example, `iphone-duo`, `unity-iphone-duo-skill` and `qin-claude-unity-skill:unity-iphone-duo-skill` open the same operations.

Add a quoted link from the Skill entry to read a section with its prerequisites. A bare Markdown reference lists headings. Open linked data, code or artwork directly when required. `<pack>` is the plugin's `skills` directory, i.e. `${CLAUDE_SKILL_DIR}/..` from any Skill in this pack.

```text
macOS/Linux: python3 -B "<pack>/unity-code-skill/scripts/read_topic.py" assets "references/texture-intake.md#size-new-world-art"
Windows PowerShell: py -3 -B "<pack>/unity-code-skill/scripts/read_topic.py" assets "references/texture-intake.md#size-new-world-art"
python3 -B "<pack>/unity-code-skill/scripts/read_topic.py" game-assets-list "references/asset-audit.md#check-sizes-without-launching-unity"
Scene lookup: python3 -B "<pack>/unity-code-skill/scripts/read_topic.py" game-assets-list "#find-a-scene-and-its-assets-by-id"
```

## Automatic routing in Claude Code

No global configuration is needed. Claude Code selects these Skills from their descriptions, and the pack's SessionStart hook adds one short line in Unity projects (detected by `ProjectSettings/ProjectVersion.txt`) that names this menu, the handoff to Unity's official Skill, the closing runtime cost review and the explanation format, plus any outstanding tagged Unity runs found by `unity_task_workspace.py review`. Outside Unity projects the hook prints nothing.

Manual invocation uses the plugin-qualified names, for example `/qin-claude-unity-skill:unity-code-skill`. When the general `qin-claude-skills` pack is installed, its Code and Verify Skills supply shared writing and evidence standards and its Task Analyze, Workflow and Project Memory Skills own scope, Cache, Git and memory.
