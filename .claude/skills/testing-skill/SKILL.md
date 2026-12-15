---
name: testing-skill
description: Select and maintain focused tests for the public Unity Skills, catalog, routing, and the standalone C# source checker.
---

# Project testing

For a change to a Skill entry, exercise both catalog discovery and the selected operation link. A valid manifest can still point readers to the wrong procedure.

Use the smallest maintained case that can establish the change. Launch tests through the [tagged Cache workspace](../../../plugin/skills/unity-code-skill/references/unity-cli.md#unity-cli-and-recording-output-locations). Use absolute source and runner paths when the working directory changes.

## Choose a test

- [Catalog and routing](references/test-cases.md#catalog-and-routing)
- [Unity CLI and C# checks](references/test-cases.md#unity-cli-and-c-checks)
- [Build inputs and archives](references/test-cases.md#build-inputs-and-archives)
- [Asset imports and UI](references/test-cases.md#asset-imports-and-ui)
- [Runtime costs and frame pacing](references/test-cases.md#runtime-costs-and-frame-pacing)
- [Shaders, particles and water](references/test-cases.md#shaders-particles-and-water)
- [Storage and lifecycle](references/test-cases.md#storage-and-lifecycle)
- [Charge Pulse and Job State Batches](references/test-cases.md#charge-pulse-and-job-state-batches)

## Run focused checks

The suites need only Python 3.9 or newer and its standard library; image cases skip without Pillow 10.1 or newer. `plugin/` is the installed payload, so a package change runs the catalog and routing suites against it directly from the tagged workspace (see the [repository rules](../../../skills/ai-index/rules/repository.md)). Substitute the absolute checkout path for `<repo>`. On Windows replace `python3` with `py -3`.

~~~text
python3 -B -m unittest discover -s "<repo>/.claude/skills/testing-skill/tests" -p test_skill_catalog.py
python3 -B -m unittest discover -s "<repo>/.claude/skills/testing-skill/tests" -p test_topic_routing.py
~~~

For another suite, select its filename with `-p`, or use `-p "test_*.py"` for all of them. The standalone C# checker uses `-s "<repo>/plugin/skills/unity-code-skill/tests"`.

Run the [C# writing regression](references/csharp-writing-regression.md) for Level 2 Skill-behavior verification. Its four independent prompts exercise frame admission, texture ownership, Job slots and a warmed filter against the existing Charge Pulse assertions.

For checker changes, run its CLI on representative source and a tracked diff. For package changes, read back the built or installed package. Run the native example for changes to its behavior or assets.

## Run the mobile frame pacing replay

[Verify installation, preserve an existing pacing owner and exercise all four tiers](references/native-replays.md#run-the-mobile-frame-pacing-replay).

## Run the foundation fixture

[Run the Editor cases for ScriptableObjects, local and remote storage, and Singleton lifetime](references/native-replays.md#run-the-foundation-fixture).

## Run the native wallet replay

[Verify cold restoration in an IL2CPP iOS Simulator player](references/native-replays.md#run-the-native-wallet-replay).

## Run the SO device probe

[Check the installed storage template with a physical iPhone and hosted services](references/native-replays.md#run-the-so-device-probe).

## Run the asset replacement cases

[Check PNG identity and retirement of a superseded animation](references/native-replays.md#run-the-asset-replacement-cases).

## Run the texture optimizer

Run `test_asset_audit.py` with Pillow 10.1 or newer. Use the [optimizer](../../../plugin/skills/unity-game-assets-list-skill/references/texture-optimization.md) with a disposable Git-backed Unity 6 project and approved art. Include a 2048-square 8 × 8 sheet with independent cells and a non-sprite sRGB importer without mipmaps or NPOT scaling. Check the documented square burst, a second limiting axis and a covered camera slot that becomes visible on departure. Require independent import, exact GUID and metadata readback and the correct per-cell dimensions. Keep private art in the isolated run.

In the Android import replay on Unity 6000.7.0f1, the two source sheets totaled 6,350,907 bytes. At the 181-pixel peak the two 1536-square RGBA32 imports retained 192 pixels per cell. Using the two-level RGB error limit yielded 2,569,075 source bytes. These measurements describe the isolated inputs. Separately, the two saved game inventories counted 627 and 625 Main paths and a reduction of 4,722,233 source bytes including two retired fallbacks. Keep these comparisons separate.

## Run the image sizing fixture

[Measure sprite sizing, atlas packing and UI Toolkit rendering](references/native-replays.md#run-the-image-sizing-fixture).

## Hosted file acceptance

[Verify a live Cloud Save file round trip in an isolated profile](references/native-replays.md#hosted-file-acceptance).

## Mobile archive comparison

[Compare two same-format mobile builds and reconcile compressed bytes](references/native-replays.md#mobile-archive-comparison).
