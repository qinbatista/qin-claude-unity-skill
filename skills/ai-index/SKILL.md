---
name: ai-index
description: Route qin-claude-unity-skill maintenance work to the public Unity Skills, their comparison, and maintained checks.
---

# qin-claude-unity-skill AI index

Use [Catalog](modules/catalog.md) for the task menu and distribution. Change an operation in its domain Skill, then compare the bare and plugin-qualified Skill names (`unity-code-skill`, `/qin-claude-unity-skill:unity-code-skill`) to that same section.

This index is source-only maintainer guidance; the installed payload is `plugin/`. Follow the root startup guidance, then select the owning module in [index.json](index.json). Open the matching Skill and only the references needed for the change.

- [Repository and delivery](rules/repository.md)
- [Structure and ownership](rules/structure.md)
- [Verification](rules/verification.md)
- [Cache owners and lifecycle](cache/README.md)

Update the affected route and verify it with the [repository test map](../../.claude/skills/testing-skill/SKILL.md) before delivery.
