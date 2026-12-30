# Retrospective: cloud-api-client

> Written: 2026-12-30 (after verify passed)
> Commit range: `8199e5e..9f1980b`
> Worktree: /Users/javimb/.herdr/worktrees/salicru-equinox-ha/cloud-api-client (branch cloud-api-client)

---

## 0. Evidence

- **Commit range**: `8199e5e..9f1980b` (16 commits)
- **Diff size**: +1237 / -1 across 11 files
- **Tasks done**: 26/26 (`grep -cE '^\s*- \[x\]' plan.md` → 26)
- **Active hours**: ~2.5h
- **Subagent dispatches**: 15 (5 implementers + 5 task reviewers + 1 final review + 1 fix wave + 1 fix correction + 1 re-review + 1 blocked/retry)
- **New external dependencies**: test-only — `pytest`, `pytest-asyncio`, `aioresponses`, `pytest-aioresponses`, `aiohttp<3.14` (in `requirements_test.txt`); runtime `manifest.json` `requirements` stays `[]`. Licenses: MIT (pytest, aiohttp), Apache-2.0 (pytest-asyncio, aioresponses, pytest-aioresponses).
- **Bugs encountered post-merge**: none (pre-merge)
- **OpenSpec validate state at archive**: pass (`openspec validate --all` → 2/2 valid)
- **Test coverage signal**: 19 pytest tests passing

Commit chain (chronological):

```
7f97ac4  chore: add python gitignore
13e54c7  docs(openspec): add cloud-api-client change artifacts
04d9b56  feat(api): add error hierarchy and JWT exp decode
78c48e7  chore(plan): check off Task 1
21661d4  fix(test): pin aiohttp<3.14 and add pytest-aioresponses fixture
826bdd4  feat(api): add NextAuth login flow
e127476  chore(plan): check off Task 2
2cd5e6c  feat(api): add get_real_time and get_plant with auth headers
b04574e  chore(plan): check off Task 3
24c61c7  feat(api): reuse session and re-login on token expiry
2cefc7b  docs(plan): fix Task 4 test mocks to require repeat=True
e36654e  chore(plan): check off Task 4
85dae1a  feat(api): map failures to typed errors and never log secrets
75a0d77  chore(plan): check off Task 5
638d399  fix(api): wire login path into the typed error contract
9f1980b  docs(openspec): reconcile 401 mapping (401→AuthError, 403/404→PlantError)
```

---

## 1. Wins

- [evidence: api.py `_request`/`_login` + `test_no_secrets_in_logs_or_errors`] The typed error contract is realized end-to-end and the no-secret guarantee is pinned by a test that asserts neither the password nor the `raw-token` appears in logs or exception text.
- [evidence: commits 04d9b56 … 85dae1a, one `feat(api)` per task] Strict RED→GREEN→checkoff per task, with a fresh implementer + reviewer each — isolated context kept each task small and reviewable.
- [evidence: Task 2 BLOCKED report] The `aioresponses`/`aiohttp 3.14` incompatibility was surfaced honestly and fixed with released packages (`pytest-aioresponses` + `aiohttp<3.14`) rather than a fragile vendor shim.
- [evidence: commit 2cefc7b] The `repeat=True` mock defect was caught by the implementer mid-plan and rectified in both the code and the plan artifact.
- [evidence: commit 638d399] The whole-branch final review caught a contract gap the task reviews missed — login-path network/5xx failures escaping raw or mislabeled as "invalid auth" — and it was fixed in one wave with scoped re-review.

## 2. Misses

- 🟡 [painful | evidence: Task 2 BLOCKED + `fix(test): pin aiohttp<3.14 …`] Pre-flight flagged Python 3.14 vs the plan's stated 3.13, but did NOT catch the deeper incompatibility: `aioresponses 0.7.9` (latest) ships no pytest fixture and is incompatible with `aiohttp 3.14`. This blocked Task 2 and needed an environment ruling mid-run.
- 🟡 [painful | evidence: commits `docs(plan): fix Task 4 test mocks …` and the `pytest.ini` `pythonpath` fix] The plan's test scaffolding had two latent defects — `pytest.ini` missing `pythonpath = .` (imports from `tests/` fail), and Task 4 mocks missing `repeat=True` (single-use mocks can't serve two calls). Both were plan-authoring assumptions that surfaced only when tests ran.
- 📌 [nit | evidence: fix-wave item 11 / revert] The final review's "redundant `return await`" comment was a false positive (`return await` is required when an async method returns the awaited result). Following it briefly produced a sync-`def`/`Awaitable` deviation, then a revert round. Small, but a review false-positive cost a correction round.

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| 1.1 | `pytest.ini` gained `pythonpath = .` | `custom_components.*` imports fail from `tests/` under pytest's default `prepend` import mode |
| 1.1 | `requirements_test.txt` gained `pytest-aioresponses` + `aiohttp<3.14` | aioresponses 0.7.9 has no pytest fixture and is incompatible with aiohttp 3.14 |
| 4.1 | Task 4 test mocks gained `repeat=True` | single-use aioresponses mocks can't serve the second `get_real_time` call |
| 4.2 | Step-2 expected-fail rationale corrected | provisional `_ensure_authenticated` already reused a truthy token (didn't log in every call) |
| 5 (post-review) | login path wired into typed contract (transport wrap + 5xx→`SalicruConnectionError`, CSRF `.get`, `User-Agent`) | final review found login outside the contract; spec routes 5xx→`SalicruConnectionError` |

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (completed earlier in the change) |
| superpowers:writing-plans                        | ✓ |
| superpowers:using-git-worktrees                  | ✓ (detected existing worktree) |
| superpowers:subagent-driven-development          | ✓ |
| (transitive) superpowers:test-driven-development | ✓ (RED/GREEN each task) |
| (transitive) superpowers:requesting-code-review  | ✓ (task reviews + final review) |
| superpowers:finishing-a-development-branch       | → next step |

### Deliberately Skipped Skills

> None. All schema skills were used.

## 5. Surprises

- `aioresponses 0.7.9` ships no pytest fixture (the fixture is a separate `pytest-aioresponses` package), and is two releases behind `aiohttp 3.14`, whose `ClientResponse.__init__` change broke it (upstream aioresponses#289, no released fix).
- `aioresponses` mocks are single-use by default (`repeat=False`); a test that calls a mocked endpoint twice needs `repeat=True`.
- A Home Assistant custom integration's `.venv` will happily resolve `aiohttp`/`aioresponses` to versions that do not work together — nothing in `requirements_test.txt` is version-pinned until the plan (or a pre-flight) pins it.

## 6. Promote candidates → long-term learning

- [ ] ⏸ deferred 🟡 **Pin `aiohttp<3.14` and add `pytest-aioresponses` whenever a test uses `aioresponses`** → **Promote to config** (`openspec/config.yaml` → `operations.apply.guidance`)
  > **Why**: aioresponses 0.7.9 (latest) ships no pytest fixture and is incompatible with aiohttp ≥3.14; an unpinned test env blocks every async test and forced a mid-run environment ruling (Task 2 BLOCKED).
  > **How to apply**: any apply subagent that touches Python test deps should receive this rule, and pre-flight should check for `aioresponses` usage.

- [x] ❌ declined 🟡 **Test authoring: mark `aioresponses` mocks `repeat=True` when a mocked endpoint is hit more than once** → **Promote to skill** (writing-plans or test-driven-development)
  > **Why**: aioresponses registers mocks single-use by default; the plan's verbatim test code for "session reuse" could not pass and needed a mid-plan correction.
  > **How to apply**: when authoring/planning tests that call the same mocked URL twice, note the single-use default and add `repeat=True` (or equivalent).

- [x] ❌ declined 📌 **`return await x` in an `async def` returning `x`'s result is required, not redundant** → **Promote to skill** (requesting-code-review rubric)
  > **Why**: a review comment flagged `return await self._request(...)` as a "redundant await"; dropping the `await` returns an un-awaited coroutine (a bug), and the follow-on workaround deviated from the spec signature — costing a revert round.
  > **How to apply**: reviewers should not flag `return await` as redundant; only bare `return <coroutine>` (which leaks an un-awaited coroutine) is the defect.
