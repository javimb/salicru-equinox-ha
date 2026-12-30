# Retrospective: release-docs

> Written: 2026-12-30 (after verify passed)
> Commit range: `9aac594..d96a239`
> Worktree: /Users/javimb/.herdr/worktrees/salicru-equinox-ha/release-docs (branch release-docs)

---

## 0. Evidence

- **Commit range**: `9aac594..d96a239` (6 commits, plus this verify/retrospective commit)
- **Diff size**: +596 / -1 across 8 files (README, CHANGELOG, artifacts)
- **Tasks done**: 9/9 (`grep -cE '^\s*- \[x\]' plan.md` → 9; unchecked → 0)
- **Active hours**: ~0.5h
- **Subagent dispatches**: 7 (3 implementers + 3 task reviewers + 1 final whole-branch review)
- **New external dependencies**: none (`manifest.json` `requirements` stays `[]`)
- **Bugs encountered post-merge**: none (pre-merge)
- **OpenSpec validate state at archive**: pass (`openspec validate --all --strict` → 7/7 valid)
- **Test coverage signal**: 142 pytest tests passing (unchanged; docs/release only)

Commit chain (chronological):

```
9aac594 docs(roadmap): mark change 6 implemented (base, previous change tip)
1bbe806 docs(openspec): add release-docs change artifacts
1684c6c docs(readme): document installation, energy dashboard, and usage
48cdd5b chore(plan): check off Task 1
b943e4f docs(changelog): add 1.0.0 release entry
09ab3b5 chore(plan): check off Task 2  (annotated tag 1.0.0 -> 09ab3b5)
d96a239 chore(plan): check off Task 3
```

---

## 1. Wins

- [evidence: `README.md`; final review] README covers all PRD §7/§9 content in correct order, with entity table, staleness and night notes verified against shipped code, exact Energy panel mapping with double-counting rationale, and a valid midday zero-production automation example.
- [evidence: `README.md:113-131`] Energy panel section maps `daily_generation` → Solar production, `import_energy` → Grid consumption, `export_energy` → Grid return, explains the `daily_consumption` exclusion, and notes kW sensors have no Energy panel slot.
- [evidence: `CHANGELOG.md`] `[1.0.0] - 2026-12-30` entry accurately reflects archived specs and constraints; `requirements` stays `[]`.
- [evidence: tag `1.0.0`; CI runs 52737263250/52737263254] Annotated tag `1.0.0` matches `manifest.json` version, pushed to origin; hassfest and HACS validation both green on the release commit and tag push; 142 tests pass.
- [evidence: task + final reviews] All three task reviews and the final review approved on first pass with zero Critical/Important findings; no fix rounds needed.

## 2. Misses

- 📌 [nit | evidence: final review] `README.md:22` carries an unverified product-history aside ("Marketplace / HACS is built in since 2026.11"); requirement version itself is correct per `hacs.json`.
- 📌 [nit | evidence: final review] Minor wording/format polish left as-is: unmatched-inverter edge case simplified, optional Keep a Changelog link reference, plain `LICENSE` text instead of relative link.
- 📌 [nit | evidence: design D3] Tag `1.0.0` lives on the unmerged stacked `release-docs` branch and points at the Task 2 checkoff commit; becomes reachable once stacked PRs merge. Do not re-tag.

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| — | None; plan tasks executed as written | — |

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (design captured directly in brainstorm.md/design.md) |
| superpowers:writing-plans                        | ✓ |
| superpowers:using-git-worktrees                  | ✓ (worktree created at `/Users/javimb/.herdr/worktrees/salicru-equinox-ha/release-docs`) |
| superpowers:subagent-driven-development          | ✓ |
| (transitive) superpowers:test-driven-development | ✓ (docs/release tasks carried the documented `No new test` exemption) |
| (transitive) superpowers:requesting-code-review  | ✓ (task reviews and final whole-branch review) |
| superpowers:finishing-a-development-branch       | ✓ (PR flow, then archive) |

### Deliberately Skipped Skills

> None. All schema skills were used; TDD verification exemption applied to docs/release-only tasks per plan.

## 5. Surprises

- HA GitHub Actions hassfest and HACS workflows ran green for the push and for the tag push without local Docker action emulation; CI status was available via `gh run list` shortly after push.
- Tagging during SDD (Task 3) pins the release tag to the Task 2 checkoff commit; later verify/archive commits follow the tag, which is acceptable for the release content but worth remembering if the branch is ever rebased.

## 6. Promote candidates → long-term learning

- [x] ❌ declined 📌 **Tag stacked release branches only after all release PRs are stacked/merged; avoid re-tagging on rebase** → **Promote to config** (`openspec/config.yaml` → `operations.apply.guidance`)
  > **Why**: The `1.0.0` tag points to a commit on the unmerged `release-docs` branch; rebasing would orphan the tag.
  > **How to apply**: when a release change creates a tag in a stacked-PR workflow, create the tag on the branch tip only after all prior stacked PRs are merged, or document that the tag moves with the branch merge.
