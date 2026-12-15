# Contribute to qin-claude-unity-skill

This pack is a shared library of Unity methods and defaults. Apply the receiving project's requirements and choose the approach that solves the task best. If you find a better approach while working, use it in the current task and verify the affected behavior.

When the gap is in the shared guidance, anyone using the library may revise the owning `SKILL.md` or reference as part of that work. Edit the source checkout of this pack, not the installed copy under `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/qin-claude-unity-skill/`, which the installer replaces. Report suggestions or reproducible problems without a patch to the pack owner.

## Submit a Skill change

For improvements found during regular work, local debugging or testing, record the Skill revision, environment, and steps that exposed the gap. Update the owning source under `plugin/skills/<skill>/` and rerun the smallest affected case from the repository test map (source repository `.claude/skills/testing-skill/SKILL.md`). `plugin/` is the installed payload itself, so there is no generated mirror to refresh; reinstall with the repository's `tools/install.py` when the installed copy must be exercised. Test local Skill edits from a disposable project or package copy. Keep receiving-project customizations with that project and keep private files and scratch output out of the change.

In the commit message, name the affected Skill and the problem its current guidance leaves unresolved. Explain what changed, why the approach addresses the gap, and why it belongs in the shared library. Include a focused example or reproduction and the verification results.

### Commit locally

Commit the verified change to the current local branch. The repository has no remote yet, so delivery ends with the local commit. Do not add a remote, push or open a pull request unless the user explicitly asks. Honor explicit local-only requests even after a remote exists.

### Push or open a PR on request

Only when a remote exists and the user explicitly asks to share the change:

1. Confirm the push destination and whether the authenticated account owns that remote. When the user asks for direct delivery to a remote they own, integrate the current upstream default branch, push without force and read back the landed commit. Then release the merged task worktree and remove its local branch, remote branch, and tracking ref where present.
2. Otherwise create a fresh topic branch from the current upstream default branch, push it to your fork or a branch you may write, and open one PR against the upstream default branch. Reuse the open PR for the same head repository, branch, and base. Verify the PR and its exact head commit, then leave it for review.
3. For an uncertain submission, look up the exact remote branch or PR before retrying. For a permission rejection, preserve the local commit and report the blocker.
