# Learnings

> Central inbox for retrospective promote candidates. Status lives here, not in the retrospective.
> Resolved entries stay in this file as history. Triage pending entries on demand with `/takt:learnings`.

## Pending

## Resolved

<a id="preserve-modified-delta-scenarios"></a>
### preserve-modified-delta-scenarios — Preserve existing scenario names when editing MODIFIED delta requirements

- **Status**: promoted
- **Resolved**: 2026-12-31 — promoted to [javimb/takt#31](https://github.com/javimb/takt/issues/31) (existing issue broadened to cover MODIFIED scenario-name preservation alongside the 500-char rule; [triage comment](https://github.com/javimb/takt/issues/31#issuecomment-8238833913))
- **Severity**: 🟡
- **Destination**: AGENTS.md
- **Origins**: [energy-panel-setup-docs](changes/archive/2026-12-30-energy-panel-setup-docs/retrospective.md) (commit `9dce767`, PR [#16](https://github.com/javimb/salicru-equinox-ha/pull/16))
- **Occurrences**: 1

> **Why**: The first `energy-panel-setup-docs` delta replaced the existing `Sensor-to-slot mapping is explicit` scenario and used requirement text over 500 characters; `openspec validate --strict` rejected it until the scenario name was preserved and the requirement was split.
> **How to apply**: Whenever drafting or editing `openspec/changes/<name>/specs/**/spec.md` MODIFIED blocks, copy every existing scenario header from `openspec/specs/<capability>/spec.md`, keep requirement descriptions under 500 characters, and run `openspec validate <change> --strict --json` before committing.

<a id="review-verify-only-tasks-without-diff"></a>
### review-verify-only-tasks-without-diff — Handle verify-only plan tasks without a diff package

- **Status**: promoted
- **Resolved**: 2026-12-31 — promoted to [javimb/takt#32](https://github.com/javimb/takt/issues/32) (new issue: no-diff review path for verify-only plan tasks)
- **Severity**: 📌
- **Destination**: skill
- **Origins**: [energy-panel-setup-docs](changes/archive/2026-12-30-energy-panel-setup-docs/retrospective.md) (commit `9dce767`, PR [#16](https://github.com/javimb/salicru-equinox-ha/pull/16))
- **Occurrences**: 1

> **Why**: Task 2 was verify-only and correctly produced no commit; `review-package` failed the empty-range guard, requiring an adapted task review against the report and artifact state.
> **How to apply**: When a plan task is explicitly verification-only with no expected file changes, dispatch the task reviewer with the brief, report, and current artifact state instead of a diff package, and record the no-diff review in the SDD ledger.
