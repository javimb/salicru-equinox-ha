# Retrospective: data-coordinator

> Written: 2026-12-30 (after verify passed)
> Commit range: `dbf5fb5..5d6113b`
> Worktree: /Users/javimb/.herdr/worktrees/salicru-equinox-ha/data-coordinator (branch data-coordinator)

---

## 0. Evidence

- **Commit range**: `dbf5fb5..5d6113b` (12 commits)
- **Diff size**: +1815 / -1 across 16 files (implementation + artifacts), plus this verify/retrospective commit
- **Tasks done**: 20/20 (`grep -cE '^\s*- \[x\]' plan.md` → 20; unchecked → 0)
- **Active hours**: ~2h
- **Subagent dispatches**: 13 (4 implementers + 4 task reviewers + 1 Task 1 fix + 1 Task 1 re-review + 1 final whole-branch review + 1 final fix + 1 final re-review)
- **New external dependencies**: none (`manifest.json` `requirements` stays `[]`)
- **Bugs encountered post-merge**: none (pre-merge)
- **OpenSpec validate state at archive**: pass (`openspec validate --all --strict` → 4/4 valid)
- **Test coverage signal**: 95 pytest tests passing (45 before + 50 new Change 4 tests)

Commit chain (chronological):

```
dbf5fb5 chore(plan): mark Change 3 archived in roadmap (base, previous change tip)
b79e62a docs(openspec): add data-coordinator change artifacts
34fbe65 docs(openspec): split long data-coordinator requirements
170fdba docs(openspec): clarify placeholder platform setup signature
9fb5c38 feat(coordinator): add snapshot model with defensive parsing
14feef5 fix(coordinator): reject huge integers in float parsing
a2d0d4f chore(plan): check off Task 1
0abf7a2 feat(api): add forced reauthenticate method
a7b6029 chore(plan): check off Task 2
0a65ce7 feat(coordinator): add refresh with auth escalation
0b456ed chore(plan): check off Task 3
b191e10 feat(init): wire coordinator setup, options listener and unload
5d6113b fix(coordinator): parse invertersProps from realTime payload
```

---

## 1. Wins

- [evidence: `coordinator.py` `from_payloads`; `tests/test_coordinator.py`] Defensive parsing never raises on missing, null, malformed, bool, NaN/Inf, or huge-integer values, with placeholder positions preserved for malformed collection entries.
- [evidence: `coordinator.py` `_async_update_data`; Task 3 review] All-or-nothing two-GET refresh and the auth escalation matrix (one re-login, retry both once, `ConfigEntryAuthFailed` only on reauth auth failure) match the design exactly with secret-free error paths.
- [evidence: `__init__.py`; `tests/test_init.py`] Lifecycle wiring covers first-refresh failure, platform-forward failure, platform-unload failure, options-driven interval refresh, and client shutdown/close cleanup.
- [evidence: Task 1 fix `14feef5` + final fix `5d6113b`] Review gates caught two real defects — huge-integer `OverflowError` in `_as_float` and `invertersProps` read from the wrong payload — and fixed both with tests before merge.

## 2. Misses

- 🟡 [painful | evidence: final whole-branch review Critical + `5d6113b`] Both task-level implementations and their tests placed `invertersProps` in the `plant` payload, so task reviews passed and only the final review caught the wrong-endpoint bug; cost one fix round.
- 📌 [nit | evidence: Task 3/4 reviews + ledger] Several minor polish items were deferred until the final fix round (annotation, timestamp literal, `async_refresh` initial-failure assertion, redundant assertion, direct unload call, unload-failure/forward-failure tests, `OverflowError` fallback, naive `now`), all then fixed in `5d6113b`.

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| Preflight | Placeholder platform hooks take `async_setup_entry(hass, entry, async_add_entities)` | HA 2026.10 calls platform setup with 3 args; plan/design updated before Task 4 dispatch |
| Preflight | Long requirements split into separate requirements | `openspec validate --strict` warns on requirement text over 500 chars |
| Task 1 (fix round) | `_as_float` rejects huge integers / non-numeric types without raising | Malformed payload must not make `from_payloads` raise |
| Task 4 | `tests/test_config_flow.py` fixture patches setup client | Config-flow-created entries now auto-setup and attempted real network I/O |
| Final fix | `invertersProps` moved to `realTime`; minor hardening and spec wording aligned | Final whole-branch review Critical + recommended minors |

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (design captured directly in brainstorm.md/design.md) |
| superpowers:writing-plans                        | ✓ |
| superpowers:using-git-worktrees                  | ✓ (worktree created at `/Users/javimb/.herdr/worktrees/salicru-equinox-ha/data-coordinator`) |
| superpowers:subagent-driven-development          | ✓ |
| (transitive) superpowers:test-driven-development | ✓ (RED/GREEN evidence for Tasks 1–4 and both fix rounds) |
| (transitive) superpowers:requesting-code-review  | ✓ (task reviews, fix re-review, final whole-branch review, final re-review) |
| superpowers:finishing-a-development-branch       | ✓ (PR flow, then archive) |

### Deliberately Skipped Skills

> None. All schema skills were used.

## 5. Surprises

- API field ownership matters across payloads: `realTime` carries `invertersProps` (not `plant`), and because both test fixtures were authored in one place, both the implementation and its tests shared the same wrong assumption until the final review compared against the spec/PRD.
- Home Assistant 2026.10 entity-platform setup passes `async_add_entities` as a third argument, so placeholder platform hooks must accept all three args.

## 6. Promote candidates → long-term learning

- [x] ❌ declined — 🟡 **Pin API field ownership to its endpoint in fixtures and task briefs** → **Promote to config** (`openspec/config.yaml` → `operations.apply.guidance`)
  > **Why**: `invertersProps` was read from the wrong payload and the test fixture duplicated the same mistake, so task reviews passed and only the final review caught it.
  > **How to apply**: when a task parses fields from a specific API endpoint, copy the endpoint→field mapping from the PRD/spec into the task brief and fixtures, and assert cross-payload fields are ignored.
