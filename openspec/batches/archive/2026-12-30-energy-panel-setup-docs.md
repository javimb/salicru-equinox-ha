# Batch: 2026-12-30-energy-panel-setup-docs

## Source

- **Source**: https://github.com/javimb/salicru-equinox-ha/issues/14
- **Type**: github-issues
- **Adapter**: `gh issue view 14 --json number,title,body,comments,labels,milestone,state,url`
- **Retrieved**: 2026-12-30T17:23:29Z
- **Batch ID**: `2026-12-30-energy-panel-setup-docs` (date = batch start date)

## Manifest

| Name | Source ref | Depends on | Base branch | Status | PR |
| ---- | ---------- | ---------- | ----------- | ------ | -- |
| `energy-panel-setup-docs` | https://github.com/javimb/salicru-equinox-ha/issues/14 | — | `main` | completed | https://github.com/javimb/salicru-equinox-ha/pull/16 |

Status values: `pending`, `in-progress`, `completed`, `blocked`, `skipped`.

## Decisions

| # | Change | Decision | Rationale | Alternatives considered | Impact / reversibility | Location | Risk |
| - | ------ | -------- | --------- | ---------------------- | ---------------------- | -------- | ---- |
| 1 | batch | One issue maps to one OpenSpec change `energy-panel-setup-docs` | The single docs issue has one coherent scope: rewrite README Energy panel setup | Split grid/solar vs home meter vs cost tracking into separate changes | Low; single docs change | `openspec/changes/energy-panel-setup-docs/` | low |
| 2 | batch | First change branch `t3/energy-panel-setup-docs` based on `main` | First (and only) manifest item; default stacking base | Branch from another feature branch | Low; branch can be recreated | `t3/energy-panel-setup-docs` | low |
| 3 | energy-panel-setup-docs | Optional screenshots skipped | No HA runtime assets or screenshot tooling in the repo; README is text/Mermaid; issue marks screenshots optional | Adding binary screenshots under `docs/` | Low; screenshots can be added in a later PR | `README.md` | low |
| 4 | energy-panel-setup-docs | Cost examples use placeholders instead of concrete tariffs | Issue acceptance criteria forbid user-specific data (no tariffs/plant names/invoices) | Show a sample numeric tariff | Low; docs wording only | `README.md` | low |
| 5 | energy-panel-setup-docs | Delta spec modifies `release-docs` Energy panel requirement and adds focused requirements for power measurement/Now tab, home consumption/cost tracking, and setup troubleshooting | Keeps spec-to-README traceability per new section without creating an unrelated capability | Create a new `energy-panel-docs` capability | Low; spec sync at archive | `openspec/changes/energy-panel-setup-docs/specs/release-docs/spec.md` | low |
| 6 | energy-panel-setup-docs | Update the compact Spanish Energy panel bullet to include power measurement | Existing README promises a Spanish summary mirroring setup; leaving it stale would contradict the new English guidance | Full Spanish translation of every new section | Low; docs wording only | `README.md` | low |
| 7 | energy-panel-setup-docs | Split the delta into short requirements and preserve the existing `Sensor-to-slot mapping is explicit` scenario name | `openspec validate --strict` requires MODIFIED blocks to keep existing scenario names and warns on requirement text over 500 characters; splitting keeps each requirement testable | One long MODIFIED requirement with all new content | Low; spec-only, synced at archive | `openspec/changes/energy-panel-setup-docs/specs/release-docs/spec.md` | low |
| 8 | energy-panel-setup-docs | Leave `docs/PRD.md` and `docs/ROADMAP.md` untouched | They are pre-install historical planning docs; issue #14 scopes the change to README and the spec delta | Update PRD D5 / §7 wording | Low; can be corrected later if desired | — | low |
| 9 | energy-panel-setup-docs | Task 1 review approved; two cosmetic minors deferred | Task 1 review found no Critical/Important findings; fix loop handles only Critical/Important; final review triaged both as non-blocking | Fix minors before merge | Low; README.md:158 wording and README.md:149-153 ES label symmetry | `README.md` | low |
| 10 | energy-panel-setup-docs | Task 2 verify-only review approved without a diff package; one scratch-report minor deferred | Task 2 produced no commit/diff (all checks passed); `review-package` needs a non-empty range, so the reviewer inspected the brief, report, and README state; arithmetic nit is only in `.superpowers` scratch report | Force an empty commit for a diff | Low; no artifact impact | Task 2 report (scratch deleted) | low |
| 11 | energy-panel-setup-docs | Final whole-branch review approved; zero fix rounds; all 3 deferred minors can stay deferred | No Critical/Important findings; verification evidence (pytest 155, strict validate 8/8, HA docs links HTTP 200) consistent with diff | Run a fix wave on cosmetic nits | Low; minors recorded for the record | `README.md:149-153,158`; Task 1/Task 2 reviews | low |

Risk flags: `low` or `high` (high-impact calls must be easy to spot).

## Write-back log

- `energy-panel-setup-docs` → GitHub issue #14 (posted one status comment with PR #16 link and outcome; issue left OPEN, not auto-closed)

## Blocked items

<!--
- **`<change>`**: <blocker>. Partial state: <branch/worktree>. Skipped dependents: <names or none>.
-->

None.

## Final summary

- **Completed**: `energy-panel-setup-docs`
- **Blocked**: none
- **Skipped**: none
- **PR stack**: https://github.com/javimb/salicru-equinox-ha/pull/16 (base `main`; single change, no dependent layers)
- **Queued learnings**: `preserve-modified-delta-scenarios` (🟡 AGENTS.md) and `review-verify-only-tasks-without-diff` (📌 skill) in `openspec/learnings.md`; no dedupe merges
- **Suggested review/merge order**: review and merge PR #16; the batch never merges PRs
