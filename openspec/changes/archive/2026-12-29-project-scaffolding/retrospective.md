# Retrospective: project-scaffolding

> Written: 2026-12-29 (after verify passed)
> Commit range: `29b72f2..cd22717`
> Worktree: /Users/javimb/.herdr/worktrees/salicru-equinox-ha/project-scaffolding

---

## 0. Evidence

- **Commit range**: `29b72f2..cd22717` (17 commits)
- **Diff size**: +753 / -0 lines across 24 files (plus 1 binary `brand/icon.png`)
- **Tasks done**: 25/26 (1 deferred: CI green demonstration → PR step)
- **Active hours**: ~1 h wall-clock (controller + subagents; 6 implementation tasks are pure transcription)
- **Subagent dispatches**: 14 (6 implementers, 6 task reviewers, 1 final whole-branch reviewer, 1 fix subagent)
- **New external dependencies**: none (no `requirements`; Pillow and Ruby used only as local verification tooling, not project dependencies)
- **Bugs encountered post-merge**: none (not yet merged)
- **OpenSpec validate state at archive**: pass (`openspec validate project-scaffolding --type change` → valid)
- **Test coverage signal**: n/a (no runtime logic; every task `No new test`, verified by import / JSON / YAML assertions)

Commit chain (chronological):

```
c16dd9c docs(openspec): add project-scaffolding change artifacts
071140f feat: add salicru_equinox package skeleton and constants
e8d4c0d chore(plan): check off Task 1
11f9a0a feat: add manifest and hacs metadata
f579b50 chore(plan): check off Task 2
6be8e1d feat: add translation stubs (en/es)
14fa570 docs(plan): fix Task 3 verification command (assert-in-comprehension syntax error)
9fe710f chore(plan): check off Task 3
ac7980f feat: add MIT licence, brand icon, and codeowners
15318ef chore(plan): check off Task 4
ab0de77 ci: add hassfest and HACS validation workflows
a6aab26 chore(plan): check off Task 5
0937997 docs: add skeleton README
e8fb443 chore(plan): check off Task 6
b85bcf9 docs(openspec): correct artifact wording and validate command
c7e9267 chore(plan): check off final verify (openspec validate)
cd22717 docs(openspec): add verification report
```

---

## 1. Wins

- [evidence: all 6 implementation commits 071140f..0937997] Subagent-driven development produced byte-verbatim transcription of the plan's exact file contents across all six tasks; every per-task review returned "Approved" with zero Critical/Important findings.
- [evidence: 6be8e1d + report task-3-report.md] The implementer surfaced the plan's invalid Task 3 verification command as DONE_WITH_CONCERNS with the actual `SyntaxError`, rather than silently papering over it.
- [evidence: b85bcf9] The final whole-branch review (most-capable model) caught a spec overstatement (Home Assistant "loads from the UI without error" for a no-runtime skeleton) and the invalid `openspec validate --change` flag — neither of which any per-task review caught.
- [evidence: 25/26 checkboxes] Per-task `chore(plan): check off Task N` commits kept plan.md a live progress signal throughout, so `openspec list` reflected real progress mid-implementation.
- [evidence: brand/icon.png] Programmatic PNG generation (Pillow) yielded a genuine 256×256 RGBA icon with zero fix-loop rounds.

## 2. Misses

> **Update 2026-12-29**: CI (GitHub Actions) caught three additional misses after this retro was written — see the forward-pointer below each; these were not visible to any per-task or final review and only the CI gate surfaced them.

- 🟡 [painful | evidence: plan.md Task 3 Step 3, fixed in 14fa570] The plan's Task 3 verification one-liner was invalid Python (`assert` inside a list comprehension) — a latent plan defect that only surfaced when the implementer ran it.
- 🟡 [painful | evidence: `.github/workflows/hassfest.yaml`, fixed in 2bf6176] The plan specified `home-assistant/actions/hassfest@main`, but that repo's default branch is `master` — hassfest could not resolve the action until fixed to `@master`.
- 🟡 [painful | evidence: `manifest.json`, fixed post-PR] The manifest's keys were not sorted (`domain`, `name`, then alphabetical), which hassfest rejects.
- 🟡 [painful | evidence: `translations/en.json` + `es.json`, fixed post-PR] The spec/plan required "empty `config`/`options`/`entity` keys", but hassfest requires `config.step` and `options.step` content — the empty-keys wording was wrong.
- 🟡 [painful | evidence: HACS validation run] HACS repo-metadata checks (description, license, topics) fail until the GitHub repo has a description/topics and the LICENSE lands in the default branch (merge).
- 🟡 [painful | evidence: spec.md "Integration is discoverable", fixed in b85bcf9] The spec's discoverability scenario claimed Home Assistant "loads the integration from the UI without error", which a `config_flow: true` manifest with no ConfigFlow/setup entry cannot satisfy — an overclaim caught only at final review.
- 📌 [nit | evidence: plan.md §Final verification, fixed in b85bcf9] The plan's final-verification command used the invalid `openspec validate --change` flag.
- 📌 [nit | evidence: untracked `custom_components/salicru_equinox/__pycache__/`] The repo has no `.gitignore`, so `__pycache__` from the verification import appeared as untracked noise (out of scope; deferred).

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| Task 3 Step 3 | Verification command corrected to `assert all(...)` | Plan's `assert`-in-comprehension is invalid Python (SyntaxError) |
| Task 5 Step 3 | YAML verified with Ruby's parser instead of pyyaml | `pyyaml` not installed; Ruby gives a real parse (stronger than the plan's visual fallback) |
| spec "Integration is discoverable" | Scenario reworded "loads from UI without error" → "discover and install from UI" | A no-runtime skeleton cannot be loaded by HA; the change delivers discovery/install only |

No scope additions; all six tasks delivered exactly the planned files.

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (planning phase — brainstorm.md produced before apply) |
| superpowers:writing-plans                        | ✓ (planning phase — plan.md produced before apply) |
| superpowers:using-git-worktrees                  | ✓ (detected pre-existing linked worktree; no new worktree needed) |
| superpowers:subagent-driven-development          | ✓ (6 tasks + task reviews + final review) |
| (transitive) superpowers:test-driven-development | ✓ (all tasks `No new test`; schema rule correctly substituted named verification commands for RED-GREEN-REFACTOR) |
| (transitive) superpowers:requesting-code-review  | ✓ (task reviewers + final whole-branch reviewer) |
| superpowers:finishing-a-development-branch       | ✓ (invoked immediately after this retrospective, apply step 5) |

### Deliberately Skipped Skills

> None — all apply-phase skills were used. TDD's RED-GREEN-REFACTOR was legitimately not exercised because every task is marked `No new test`, which the schema's own rule substitutes with the task's named verification command.

## 5. Surprises

- Pillow was available in the environment (unexpected for a stdlib-first expectation), simplifying the PNG generation.
- `pyyaml` was NOT available, contrary to the plan's `import yaml` assumption, forcing a Ruby fallback.
- Two plan verification commands were latently invalid (Task 3 Python syntax; final-verify `--change` flag) and surfaced only during execution.
- The spec's runtime-load wording overclaimed what a no-runtime packaging skeleton can deliver — a scope/contract drift invisible to per-task review.

## 6. Promote candidates → long-term learning

- [x] ❌ declined 🟡 **Plan verification commands must be runnable as written** → **Promote to AGENTS.md**
  > **Why**: two plan verification commands were invalid (Task 3 `assert`-in-comprehension; final-verify `openspec validate --change`), each costing a mid-cycle ruling or a final-review round.
  > **How to apply**: when writing a plan, actually execute each Step's verification command once (or lint it) before marking the plan artifact done.

- [x] ❌ declined 🟡 **Spec scenarios must claim only the change's deliverable scope** → **Promote to AGENTS.md**
  > **Why**: the discoverability scenario claimed Home Assistant "loads from the UI without error" for a skeleton with no runtime — an overclaim only the final review caught.
  > **How to apply**: when writing a spec scenario, phrase the THEN clause to match what this change actually delivers (discovery/install), deferring runtime behavior to the change that adds it.

- [x] ❌ declined 📌 **Add a Python `.gitignore` to new repos** → **Promote to config**
  > **Why**: no `.gitignore` meant `__pycache__/` from the verification import appeared as untracked noise.
  > **How to apply**: when scaffolding a Python repo/integration, add a minimal `.gitignore` covering `__pycache__/` and `*.py[cod]`.
