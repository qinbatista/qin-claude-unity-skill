# qin-claude-unity-skill

This repository owns the Claude Code edition of Qin's ten Unity Skills, packaged as one plugin
in `plugin/`, plus the C# checker, native examples and package tests. It is maintained
independently of the Codex edition: never read from, write to, link to or sync with
`~/.agents/skills/` or `~/.codex/`. Layout and conventions: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

- Read the [project AI index](skills/ai-index/SKILL.md) at task start and finish; update the
  affected route when a change moves ownership, files or tests.
- Edit sources here, never the installed copy under `~/.claude/skills/qin-claude-unity-skill/`.
  Install or update with `python3 -B tools/update.py`.
- Keep the [runtime cost review](plugin/skills/unity-performance-skill/SKILL.md#review-every-unity-task)
  reachable from the task menu and every Unity domain entry. Verify each optimization case on a
  representative example and keep its inputs, replay and measured result under `examples/`.
- Apply the receiving project's rules and registered workflow first; the Skills are adaptable
  defaults. For YoFaAssets-linked work, follow its documented project connection.
- At the start of a task, [check outstanding Unity runs](plugin/skills/unity-code-skill/references/unity-cli.md#close-a-unity-task-and-recover-interrupted-runs);
  launch Unity CLI and tests from a tagged Cache run and verify cleanup. Use the smallest
  affected case in the [test map](.claude/skills/testing-skill/SKILL.md).
- Write Skills, references, docs and commit messages in English; talk to the owner in Chinese.
  Follow [docs/AUTHORING.md](docs/AUTHORING.md).
- Before delivery: `python3 -B tools/verify.py` passes and the CHANGELOG has the change.
  Commit locally; create a remote or push only on the owner's explicit request.
