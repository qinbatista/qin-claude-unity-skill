# Public Skill catalog

The root README's example directory links the public Skills and every numbered case by its stable anchor. The [Charge Pulse project structure](../../../examples/charge-pulse/CASEBOOK.md#project-structure) shows the runtime, asset, Editor and host owners. The [casebook findings](../../../examples/charge-pulse/CASEBOOK.md#findings-from-this-review) link the seven reviewed failures to their evidence.

The [C# writing regression](../../../.claude/skills/testing-skill/references/csharp-writing-regression.md) replays four scoped coding prompts and checks the generated method bodies against the native Charge Pulse assertions. The repository testing owner maintains the prompts.

The [Job State Batches sample](../../../examples/job-state-batches/README.md) owns the five standalone movement scenes, their native authoring route and [Play Mode cases](../../../examples/job-state-batches/README.md#run-the-five-cases).

The [installed task menu](../../../plugin/skills/unity-code-skill/references/global-skill-routing.md#choose-by-task) selects the operation owner and routes technical explanations to [Unity Tech Explain](unity-tech-explain.md). The [section reader](../../../plugin/skills/unity-code-skill/scripts/read_topic.py) resolves links from `plugin/skills/` in the checkout or the installed plugin's `skills/` folder. The root README catalog links the Charge button example to the native duplicate-request and replay case. Keep the [C# checker's shared helpers](unity-code.md) byte-identical to the Code pack's Git scope and quiet-process helpers. The [YoFaAssets comparison](../../../docs/yofaassets-comparison.md) maps portable guidance to registered workflows and game-owned contracts. The [repository test map](../../../.claude/skills/testing-skill/SKILL.md) checks release membership, project precedence, standalone references and the C# checker.

## UI guide website

The [guide builder](../../../docs/ui-guide/build.py) renders the three Unity UI Skill documents into the guide, Gold Panner casebook and downloadable record as a local static site; `--repo-url` optionally points links to non-page files at a public repository. Hosted Pages deployment is not provided. Change rules and examples in the Skill, and visual presentation in `docs/ui-guide/`. Verify the rendered source revision, navigation, narrow layout and downloaded record under the [test map](../../../.claude/skills/testing-skill/SKILL.md).

The [purchase environment cases](../../../plugin/skills/unity-testing-skill/references/runtime-and-artifact-evidence.md#verify-the-purchase-environment) cover the initialized backend, the first purchase on the minimum supported OS, the verified order, exact grant recovery and the active wallet after restart.

## Extend the task menu

[Protected artwork in a changing window](../../../plugin/skills/unity-ui-skill/references/screen-adaptation.md#protect-the-subject-when-the-window-changes-shape) covers projected scenic landmarks, actor registration and the painted height, containment, authored inter-slot gaps, pane-edge coverage and input of every toolbar slot. The [display capture check](../../../plugin/skills/unity-testing-skill/references/runtime-and-artifact-evidence.md#capture-the-active-display) binds screenshots to the lit panel, checks that the game window has finished activation and verifies the state reached by a physical touch.

The [portrait game UI matrix](../../../plugin/skills/unity-ui-skill/references/screen-profiles.md#portrait-game-ui-matrix) owns the reusable screen and UI-region checklist. Its [wide-window pass](../../../plugin/skills/unity-ui-skill/references/screen-profiles.md#verify-the-wide-window-of-a-portrait-game) covers tablet, unfolded and ultrawide layouts, including representative pages. Use the [combined review sheet](../../../plugin/skills/unity-ui-skill/references/screen-profiles.md#present-portrait-and-landscape-together) to show the cases from both orientations in one image. Each receiving game owns its concrete viewports, scenes, route assertions, and screenshot export.

Each domain links to the same [contribution workflow](../../../plugin/skills/unity-code-skill/references/contributing.md#submit-a-skill-change). Use the better approach in the current task. Record the gap, rationale, and verification when sharing a revision. The verified repository owner delivers directly, and contributors submit a PR.

1. Identify what the user wants to change or prove, who owns it and what counts as acceptance. Put a new operation under an existing domain when the owner fits. For example, texture format tuning belongs in Assets and profiling unknown frame spikes belongs in Testing. A distinct, implemented domain such as scene lighting can gain its own entry once it has an owner and verified procedures.
2. Keep each procedure in one reference with stable, descriptive Markdown headings. Put shared prerequisites before the first subheading and link the required verification from the operation. Add a row to the owning Skill's `Choose an operation` menu. Add or revise a top-level route only when domain selection changes. The [reader](../../../plugin/skills/unity-code-skill/scripts/read_topic.py) uses those same headings. Preserve published paths and anchors used by receiving projects.
3. For a new domain also update the discovery description, README, comparison, project index and the expected Skill count in the catalog and routing tests. Run the [catalog and routing cases](../../../.claude/skills/testing-skill/SKILL.md) against `plugin/`. Try a focused lookup, a change with its required checks and any applicable cross-domain or project-owned handoff.

[Asset replacement](../../../plugin/skills/unity-assets-skill/SKILL.md#replace-an-asset-and-delete-the-old-version) is a shared procedure that domain menus link to when their work supersedes an existing Unity asset.

The [Game Assets List domain](game-assets-list.md) owns package-backed inventory, archive reconciliation, the offline gallery and the Gold Panner example.

## Distribution

Each public Skill owns its name and discovery description in the `SKILL.md` frontmatter; Claude Code lists and selects Skills from them, so there is no separate picker metadata. Use [the catalog and routing cases](../../../.claude/skills/testing-skill/references/test-cases.md#catalog-and-routing) to check the plugin manifest, Skill metadata and both name formats (bare and `qin-claude-unity-skill:`-qualified). The repository [test menu](../../../.claude/skills/testing-skill/SKILL.md) links to the case tables and [native fixture procedures](../../../.claude/skills/testing-skill/references/native-replays.md).

The [project memory owner catalog](../../../plugin/skills/unity-code-skill/assets/project-memory-owners.json) declares the Documents-relative game checkouts used by the general memory reader. Its [identity regression](../../../.claude/skills/testing-skill/tests/test_project_memory_owners.py) covers historical and current checkout names.

The [plugin manifest](../../../plugin/.claude-plugin/plugin.json) defines the package name and version; the Skill list is the set of `plugin/skills/*/SKILL.md` folders. The [marketplace entry](../../../.claude-plugin/marketplace.json) points at `./plugin`. The [SessionStart hook](../../../plugin/hooks/session_start.py) adds the Unity routing line and lists outstanding tagged runs through `unity_task_workspace.py review`. The repository installer `tools/install.py` copies `plugin/` to `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/qin-claude-unity-skill/`; see [repository and delivery](../rules/repository.md).

The UI pack owns [per-interface admission](../../../plugin/skills/unity-ui-skill/references/screen-adaptation.md#admit-each-new-interface) and the [native evidence verifier](../../../plugin/skills/unity-ui-skill/scripts/verify_surface_matrix.py). Receivers supply production routes, device fixtures and locale registration.
