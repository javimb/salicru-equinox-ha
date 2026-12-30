# Retrospective: config-flows

> Written: 2026-12-30 (after verify passed)
> Commit range: `4c18419..d219049`
> Worktree: /Users/javimb/.herdr/worktrees/salicru-equinox-ha/config-flows (branch config-flows)

---

## 0. Evidence

- **Commit range**: `4c18419..d219049` (13 commits)
- **Diff size**: +1241 / -6 across 14 files (implementation + artifacts), plus this verify/retrospective commit
- **Tasks done**: 23/23 (`grep -cE '^\s*- \[x\]' plan.md` → 23; unchecked → 0)
- **Active hours**: ~1.5h
- **Subagent dispatches**: 13 (5 implementers + 5 task reviewers + 1 Task 2 fix resume + 1 scoped re-review + 1 final whole-branch review)
- **New external dependencies**: test-only — `pytest-homeassistant-custom-component==0.13.375` (MIT, pulls `homeassistant==2026.10.4`) and `habluetooth<10` (9.0.0); `aiohttp<3.14` pin removed. Runtime `manifest.json` `requirements` stays `[]`.
- **Bugs encountered post-merge**: none (pre-merge)
- **OpenSpec validate state at archive**: pass (`openspec validate --all --strict` → 3/3 valid)
- **Test coverage signal**: 45 pytest tests passing (19 API + 26 config-flow tests)

Commit chain (chronological):

```
4c18419 Merge pull request #4 from javimb/check-roadmap
507aa12 docs(openspec): add config-flows change artifacts
e8c941b docs(plan): clarify probatio schema rejection
0f1d8aa test(harness): add Home Assistant test harness
132de6c chore(plan): check off Task 1
8296a65 feat(config_flow): add user flow with connection test
097f0c7 fix(config_flow): bound connection test with timeout
ca0eebe chore(plan): check off Task 2
e714fe4 feat(config_flow): add reauth flow
d70a001 chore(plan): check off Task 3
3e3b128 feat(config_flow): add options flow for poll interval
c44cd77 chore(plan): check off Task 4
a18d94b feat(translations): add config, reauth and options strings
d219049 chore(plan): check off Task 5
```

---

## 1. Wins

- [evidence: `config_flow.py:43-50`, `tests/test_config_flow.py` timeout test] The connection test is bounded by `asyncio.timeout(15)` and a hanging-client test proves `TimeoutError → cannot_connect` with client cleanup.
- [evidence: `tests/test_config_flow.py` 26 flow tests; full suite 45 passed] TDD per task produced broad behavioral coverage: happy path, plant ID parsing, all error mappings, duplicate abort, title fallback, reauth prefill/success/failure, options default/min/max/reject.
- [evidence: `tests/conftest.py`] The `aioresponses`/`aiohttp 3.14` compatibility shim is small, documented, and keeps the existing 19 API tests green under the Home Assistant test harness.
- [evidence: Task 2 review + `097f0c7`] The reviewer caught the design-D1 timeout gap that the brief omitted, and the fix reconciled plan, spec, brief, code, and test in one round.

## 2. Misses

- 🟡 [painful | evidence: Task 2 review finding + `097f0c7`] The plan Task 2 brief omitted the connection-test timeout required by design D1, so the first implementation passed its brief while missing a binding design constraint; cost one fix round.
- 📌 [nit | evidence: Task 3/4/5 reviews + ledger] Several minor polish items remain: duplicated error mapping between user and reauth steps, two small test gaps, an unused fixture, and form re-show values not preserving submitted input.
- 📌 [nit | evidence: preflight ruling `e8c941b`] The plan's schema-invalid plant ID test wording expected a form result, while HA's flow manager raises `InvalidData`; corrected in the plan before Task 2 dispatch.

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| Preflight | Task 2 test bullet changed to expect `InvalidData` for schema rejection | HA 2026.10 flow manager raises `InvalidData` when probatio schema fails |
| Task 2 (fix round) | Added `CONNECTION_TEST_TIMEOUT = 15`, `asyncio.timeout`, timeout test, and plan/spec wording | Design D1 requires a bounded connection test; original brief omitted it |
| Task 5 | Also verified identical key structure across en/es | Reviewer/task check to catch missing translations early |

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (design captured directly in brainstorm.md/design.md) |
| superpowers:writing-plans                        | ✓ |
| superpowers:using-git-worktrees                  | ✓ (worktree created at `/Users/javimb/.herdr/worktrees/salicru-equinox-ha/config-flows`) |
| superpowers:subagent-driven-development          | ✓ |
| (transitive) superpowers:test-driven-development | ✓ (RED/GREEN evidence for Tasks 2–4) |
| (transitive) superpowers:requesting-code-review  | ✓ (task reviews, fix re-review, final review) |
| superpowers:finishing-a-development-branch       | ✓ (PR flow, then archive) |

### Deliberately Skipped Skills

> None. All schema skills were used.

## 5. Surprises

- Home Assistant 2026.10 flow schemas use `probatio`, and schema failures surface as `InvalidData` from `async_configure`, not as a re-shown form.
- `aioresponses 0.7.9` still lacks `stream_writer` support for `aiohttp 3.14`, so the test harness needs a scoped compatibility shim unless one of the packages is upgraded/pinned.

## 6. Promote candidates → long-term learning

- [x] ❌ declined — 🟡 **HA flow tests need `probatio`, `InvalidData` expectations, and the aioresponses/aiohttp shim** → **Promote to config** (`openspec/config.yaml` → `operations.apply.guidance`)
  > **Why**: Home Assistant 2026.10 replaced voluptuous flow schemas with probatio, and schema failures raise `InvalidData`; aioresponses 0.7.9 also fails under aiohttp 3.14 without the shim, which slowed validation in this cycle.
  > **How to apply**: when applying any HA custom-integration change that adds flow tests or upgrades the HA test harness, hand this rule to implementers/reviewers.

- [x] ❌ declined — 🟡 **Copy design constraints into each task brief or review lens** → **Promote to skill** (`writing-plans` / `subagent-driven-development` checklists)
  > **Why**: The Task 2 brief omitted design D1's timeout, so the implementation passed the brief but missed the design and needed a fix round.
  > **How to apply**: when a design decision names a concrete behavior that a task touches, include it in the task brief or reviewer constraints and verify it before approving the task.
