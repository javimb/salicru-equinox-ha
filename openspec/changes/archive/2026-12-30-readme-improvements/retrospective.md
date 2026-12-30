# Retrospective: readme-improvements

> Written: 2026-12-30 (after verify passed)
> Commit range: `328c23c..1f11fc3` (plus verify/retrospective/archive commits)
> Worktree: /Users/javimb/.t3/worktrees/salicru-equinox-ha/t3-f62575b3-b2f4f946df0572f1 (branch `t3/readme-improvements`)

---

## 0. Evidence

- **Commit range**: `328c23c..1f11fc3` (6 commits before verify/retrospective/archive commits)
- **Diff size**: +424 / -95 across 7 files at `1f11fc3` (README, 6 change artifact files) before verify/retrospective/archive
- **Tasks done**: 5/5 (`grep -cE '^\s*- \[x\]' plan.md` → 5; unchecked → 0)
- **Active hours**: ~0.4h
- **Subagent dispatches**: 7 (Task 1 implementer, Task 1 reviewer, Task 2 implementer, Task 2 reviewer, final whole-branch reviewer, final fix implementer, scoped re-reviewer)
- **New external dependencies**: none (`manifest.json` `requirements` stays `[]`)
- **Bugs encountered post-merge**: none (not merged/pushed)
- **OpenSpec validate state at archive**: pass (`openspec validate --all --strict` → 8/8 valid before archive)
- **Test coverage signal**: 142 pytest tests passing (unchanged; docs only)

Commit chain (chronological):

```
328c23c Merge pull request #9 from javimb/release-docs (base)
72be3ee docs(openspec): add readme-improvements change artifacts
e6fc2fe docs(readme): make README visual with HA badge and linked author
0da47c8 chore(plan): check off Task 1
5804cb2 docs(readme): escape badge URL query separators
84b8c12 chore(plan): check off Task 2
1f11fc3 docs(readme): state cloud cadence once and align badge snippet
```

---

## 1. Wins

- [evidence: `README.md:1-17`; Task 1 review; final review] Header delivers the exact requested title, linked author `[Javi Imbernón](https://github.com/javimb)`, MIT license, shields.io badge row, and the official `my.home-assistant.io` Marketplace badge with valid alt text and `&amp;`-escaped href.
- [evidence: `README.md:23-28`, `100-141`, `165-194`; Task 1 review] GitHub-native visual upgrades (Mermaid flow, emoji headings, horizontal rules, tables, well-formed `<details>` blocks) with preserved entity/staleness/automation content.
- [evidence: `README.md:36`, `88-92`, `218-231`; final review] Disclaimer and read-only/cadence scope each stated once in the English body; Spanish section kept compact.
- [evidence: Task 2 report; final review] Redirect URL and badge SVG return HTTP 200; all shields.io badge URLs return HTTP 200; pytest 142 passed; `openspec validate --all --strict` 8/8 valid.
- [evidence: `openspec/changes/readme-improvements/plan.md`; checkoff commits `0da47c8`, `84b8c12`] Both plan tasks reviewed and checked off per task, one `chore(plan)` commit each.

## 2. Misses

- 🟡 [painful | evidence: final review finding; fix commit `1f11fc3`] The plan brief's Step 1.2 asked for `~5 minutes` in the "How it works" paragraph, contradicting design D3 and the new delta spec ("state ... once in the main English body"); the final whole-branch review caught the duplicated cadence and one fix round was needed.
- 📌 [nit | evidence: re-review Out-of-Scope] `plan.md:52` still describes the How-it-works paragraph as including "cloud polling ~5 minutes" even after the README removed it; plan text is a historical record and low impact.
- 📌 [nit | evidence: Task 1 review] The badge `href` initially used raw `&`; polished to `&amp;` in Task 2 (`5804cb2`) and mirrored in design/plan snippets (`1f11fc3`).

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| Task 2 | Assigned the Task 1 minor `&amp;` href escaping fix in the same task | Reviewer minor finding; folded into the verification task instead of a separate task |
| Task 1 | `README.md:30` omitted the `~5 minutes` clause requested in plan Step 2 | Delta spec and design D3 require the cadence statement once in "Monitoring, not real-time control" |

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (design captured in brainstorm.md/design.md) |
| superpowers:writing-plans                        | ✓ (plan.md micro-tasks) |
| superpowers:using-git-worktrees                  | ✓ (existing isolated T3 worktree branch `t3/readme-improvements` used) |
| superpowers:subagent-driven-development          | ✓ (per-task implementer + reviewer, final whole-branch review, one fix wave + scoped re-review) |
| (transitive) superpowers:test-driven-development | ✓ (docs-only tasks carried the documented `No new test` exemption) |
| (transitive) superpowers:requesting-code-review  | ✓ (Task 1, Task 2, final whole-branch, and fix re-review) |
| superpowers:finishing-a-development-branch       | ✗ (PR/push step skipped — see below) |

### Deliberately Skipped Skills

- **superpowers:finishing-a-development-branch**
  - **What was skipped**: the PR creation / push step at the end of the apply flow.
  - **Why this cycle**: the work executes in a T3-managed local worktree branch (`t3/readme-improvements`) with no upstream branch, and the user requested the workflow through `implement` and `archive` without asking for a push or PR; pushing to a shared branch or creating a PR is a side-effecting action the SDD skill says to ask before doing.
  - **How to prevent recurrence**: `AGENTS.md trigger` — add a judgment rule that changes running on T3 worktree branches without a remote upstream stop after local commits + archive unless the user asks for a PR/push, and note "PR skipped (local worktree branch)" in verify.md and retrospective.md.

## 5. Surprises

- The final reviewer independently verified external HTTP 200 for the Marketplace redirect, badge SVG, and shields.io badge URLs, going beyond the brief's checks.
- The main correctness risk was not markup or links but the plan's own wording re-introducing redundancy that the new spec forbids; review ergo not just implementer adherence is what caught it.

## 6. Promote candidates → long-term learning

(none).
