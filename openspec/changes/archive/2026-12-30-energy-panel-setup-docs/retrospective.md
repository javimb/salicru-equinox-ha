# Retrospective: energy-panel-setup-docs

> Written: 2026-12-30 (after verify passed)
> Commit range: `313fc3d..0818508` (plus verify/retrospective/learnings/PR/archive commits)
> Worktree: /Users/javimb/.t3/worktrees/salicru-equinox-ha/t3-b7214897-4a3a4e779d17d5d7 (branch `t3/energy-panel-setup-docs`)

---

## 0. Evidence

> Quantitative baseline data — subsequent Wins / Misses bullets reference these, avoiding repeated [evidence: ...] per line.

- **Commit range**: `313fc3d..0818508` (4 commits before verify/retrospective/learnings/PR/archive)
- **Diff size**: +539 / -12 across 8 files at `0818508` (README, delta spec, 5 change artifacts, batch ledger)
- **Tasks done**: 7/7 checkboxes (`grep -cE '^\s*- \[x\]' plan.md` → 7; unchecked → 0; Tasks 1 and 2 complete)
- **Active hours**: ~0.3h
- **Subagent dispatches**: 5 (Task 1 implementer, Task 1 reviewer, Task 2 implementer, Task 2 reviewer, final whole-branch reviewer)
- **New external dependencies**: none (`manifest.json` `requirements` stays `[]`)
- **Bugs encountered post-merge**: none (not merged/pushed yet)
- **OpenSpec validate state at archive**: pass (`openspec validate --all --strict --json` → 8/8 valid at verify; archive sync pending)
- **Test coverage signal**: 155 pytest tests passing (unchanged; docs only, no new tests)

Commit chain (chronological):

```
313fc3d Merge pull request #15 from javimb/t3/upgrade-openspec-superpowers-schema (base)
1cc7da8 docs(openspec): add energy-panel-setup-docs change and batch artifacts
873080b docs(readme): expand Energy panel setup with power sensors
ea760a1 chore(plan): check off Task 1
0818508 chore(plan): check off Task 2
```

---

## 1. Wins

- [evidence: `README.md:140-175`; Task 1 review; final review] The Energy panel setup section is now UI-ordered (grid connection, solar production, home consumption, cost tracking, after setup/troubleshooting) with exact HA 2026.12 English field names, ES names in parentheses, the `grid_power` sign convention (Standard), the No-power-sensor Now-tab example, the `solar + grid = consumption` sanity check, and both required HA docs links.
- [evidence: `README.md:103,105,109,110,120`] Entity-table notes mark `plant_power`/`grid_power` as power-slot sensors, note `daily_consumption`/`plant_demand` as optional home-meter sources, and clarify `inverter_power` is per inverter; the outdated "no slot" statement is gone (grep clean).
- [evidence: `README.md:241-246`; Task 2 verifier] Spanish summary mirrors the power-sensor mapping and home-meter recommendation without contradicting the English guidance.
- [evidence: `specs/release-docs/spec.md`; `openspec validate --all --strict --json`] Delta spec modifies the existing requirement while preserving its existing scenario name and adds focused requirements for power sensors/Now tab, home consumption, cost tracking, HA docs links, and troubleshooting; validation 8/8 valid.
- [evidence: `873080b`, `ea760a1`, `0818508`; Task 1/Task 2 reports] Docs-only `No new test` exemption held: pytest 155 passed unchanged, HA docs URLs returned HTTP 200, placeholder-only cost data verified, one `chore(plan)` checkoff commit per task.
- [evidence: Task 1 review, Task 2 review, final whole-branch review] Both task reviews and the final whole-branch review approved with no Critical/Important findings; zero fix-loop rounds needed.

## 2. Misses

- 🟡 [painful | evidence: first delta spec draft; `openspec validate energy-panel-setup-docs --strict --json` error] The initial MODIFIED `README Energy panel setup` block dropped the existing scenario name `Sensor-to-slot mapping is explicit` and used requirement text over 500 characters; strict validation rejected it until the scenario name was preserved and requirements were split.
- 📌 [nit | evidence: Task 1 review, final review; `README.md:158`] Home-meter formula reads "solar + grid (− export)", which can be parsed as double-subtracting export against the signed `grid_power`; the correct formula is stated at `README.md:171`. Triaged as non-blocking, deferred.
- 📌 [nit | evidence: Task 1 review, final review; `README.md:149-153`] Section 2 solar fields do not repeat Spanish ES labels the way section 1 does; spec allows Spanish names "where useful". Triaged as cosmetic, deferred.
- 📌 [nit | evidence: Task 2 report line 192] Report arithmetic said "19 English strings + 2 Spanish labels" while its list has 18 + 2 = 20; scratch report only, no artifact impact.
- 📌 [nit | evidence: `openspec instructions apply --change energy-panel-setup-docs` pre-flight] `openspec/config.yaml` has no `operations.apply.guidance`; carried schema rules only (advisory warning, no project rules to relay).

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| Task 2 | No commit/diff produced; task review used the brief, report, and current README state instead of a `review-package` diff | Verify-only task passed all checks; the brief calls for a commit only if a check fails, and `review-package` requires a non-empty commit range |
| Task 1 | Two cosmetic minors deferred | Task review approved; fix loop handles only Critical/Important findings, and the final review triaged both as non-blocking |

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (design captured in `brainstorm.md`/`design.md`; sdd-batch overrode interactive approval gates, decisions recorded in the batch ledger) |
| superpowers:writing-plans                        | ✓ (`plan.md` micro-tasks with `No new test` markers for docs tasks) |
| superpowers:using-git-worktrees                  | ✓ (existing isolated T3 linked worktree on branch `t3/energy-panel-setup-docs`) |
| superpowers:subagent-driven-development          | ✓ (per-task implementer + reviewer, final whole-branch review; zero fix rounds) |
| (transitive) superpowers:test-driven-development | ✓ (docs-only tasks used the documented `No new test` exemption) |
| (transitive) superpowers:requesting-code-review  | ✓ (Task 1, Task 2, and final whole-branch reviews) |
| superpowers:finishing-a-development-branch       | ✓ (invoked after retrospective for PR creation; sdd-batch overrides base branch/stacking and never merges) |

### Deliberately Skipped Skills

None — every apply-phase skill was used.

## 5. Surprises

- The real HA 2026.12 Energy panel accepts power sensors for grid and solar, contradicting the historical PRD D5 and the old README "no slot" sentence; left `docs/PRD.md` and `docs/ROADMAP.md` untouched as pre-install historical docs and recorded the decision in the batch ledger.
- Strict OpenSpec validation enforces preserving existing scenario names inside MODIFIED requirement blocks, even when the requirement is rewritten; requirement-length warnings matter for clean strict validation.
- A verify-only plan task legitimately produces no commits or diff, so the SDD review-package script cannot build a range; the task review was adapted to inspect the report and artifact state directly.

## 6. Promote candidates → long-term learning

> **Filter first**: list only candidates that would have prevented a §2 Miss **or** changed a decision in this cycle **and** are likely to recur, ranked by impact.

- 📥 queued → [`openspec/learnings.md#preserve-modified-delta-scenarios`](../../../learnings.md#preserve-modified-delta-scenarios) 🟡 **Preserve existing scenario names when editing MODIFIED delta requirements** → **Promote to** AGENTS.md (workflow routing / specs)
  > **Why**: The first `energy-panel-setup-docs` delta replaced the existing `Sensor-to-slot mapping is explicit` scenario and used requirement text over 500 characters; `openspec validate --strict` rejected it until the scenario name was preserved and the requirement was split.
  > **How to apply**: Whenever drafting or editing `openspec/changes/<name>/specs/**/spec.md` MODIFIED blocks, copy every existing scenario header from `openspec/specs/<capability>/spec.md`, keep requirement descriptions under 500 characters, and run `openspec validate <change> --strict --json` before committing.
- 📥 queued → [`openspec/learnings.md#review-verify-only-tasks-without-diff`](../../../learnings.md#review-verify-only-tasks-without-diff) 📌 **Handle verify-only plan tasks without a diff package** → **Promote to** skill (subagent-driven-development / sdd-batch)
  > **Why**: Task 2 was verify-only and correctly produced no commit; `review-package` failed the empty-range guard, requiring an adapted task review against the report and artifact state.
  > **How to apply**: When a plan task is explicitly verification-only with no expected file changes, dispatch the task reviewer with the brief, report, and current artifact state instead of a diff package, and record the no-diff review in the SDD ledger.
