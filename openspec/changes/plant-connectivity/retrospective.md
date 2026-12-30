# Retrospective: plant-connectivity

> Written: 2026-12-30 (after verify passed)
> Commit range: `add9f46..deb4825`
> Worktree: /Users/javimb/.herdr/worktrees/salicru-equinox-ha/plant-connectivity (branch plant-connectivity)

---

## 0. Evidence

- **Commit range**: `add9f46..deb4825` (5 commits, plus this verify/retrospective commit)
- **Diff size**: +771 / -6 across 11 files (implementation, tests, translations, artifacts)
- **Tasks done**: 10/10 (`grep -cE '^\s*- \[x\]' plan.md` → 10; unchecked → 0)
- **Active hours**: ~0.5h
- **Subagent dispatches**: 5 (2 implementers + 2 task reviewers + 1 final whole-branch review)
- **New external dependencies**: none (`manifest.json` `requirements` stays `[]`)
- **Bugs encountered post-merge**: none (pre-merge)
- **OpenSpec validate state at archive**: pass (`openspec validate --all --strict` → 6/6 valid)
- **Test coverage signal**: 142 pytest tests passing (126 before + 16 new binary-sensor tests across 10 functions)

Commit chain (chronological):

```
add9f46 docs(roadmap): mark change 5 implemented (base, previous change tip)
c02423a docs(openspec): add plant-connectivity change artifacts
e754ec2 feat(binary_sensor): add plant connected sensor
ccd3c29 chore(plan): check off Task 1
11895f3 feat(translations): add plant connected entity name
deb4825 chore(plan): check off Task 2
```

---

## 1. Wins

- [evidence: `binary_sensor.py`, `tests/test_binary_sensor.py`] Single `PlantConnectedBinarySensor` implements the PRD truth table exactly: `on` only when fresh timestamp + non-empty devices + every device `CONNECTED`; stale/missing timestamp and empty/missing devices report `off` while available; failed refresh becomes `unavailable`.
- [evidence: `sensor.py:29` rename + `binary_sensor.py:15`] Plant `DeviceInfo` is shared through public `plant_device_info` with no behavior change, so sensor and binary sensor platforms stay in sync and the full sensor suite remained green.
- [evidence: `tests/test_binary_sensor.py:311-319`] Translation test asserts resolved `original_name`/`friendly_name` with clean RED (fallback `Connectivity`) → GREEN evidence, closing the flat-translation risk from Change 5.
- [evidence: task + final reviews] Both task reviews and the final review approved with zero Critical/Important findings on the first pass; no fix rounds needed.
- [evidence: `binary_sensor.py:32-37`] Night/§8 scenario (`plant.status: WARNING`, devices `CONNECTED`, `hasHeartbeat: true`, no alarms) is explicitly tested to stay `on` and is not driven by `plant.status`.

## 2. Misses

- 📌 [nit | evidence: final review] `tests/test_binary_sensor.py` duplicates FakeClient/setup/unload scaffolding from `tests/test_sensor.py`; acceptable per brief but a future shared fixture would reduce drift.
- 📌 [nit | evidence: final review] Minor test polish left as-is: redundant `!= "unavailable"` assertions after `== "off"`, no explicit `isUpdated: false` case, Spanish name checked structurally only, `friendly_name` assertion is substring-based.
- 📌 [nit | evidence: Change 5 deferred] HA 2026.10 `via_device` tuple deprecation warning remains intentionally deferred (removal planned HA 2027.8); not touched by this change.

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| — | None; plan tasks executed as written | — |

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (design captured directly in brainstorm.md/design.md) |
| superpowers:writing-plans                        | ✓ |
| superpowers:using-git-worktrees                  | ✓ (worktree created at `/Users/javimb/.herdr/worktrees/salicru-equinox-ha/plant-connectivity`) |
| superpowers:subagent-driven-development          | ✓ |
| (transitive) superpowers:test-driven-development | ✓ (RED/GREEN evidence for Tasks 1–2) |
| (transitive) superpowers:requesting-code-review  | ✓ (task reviews and final whole-branch review) |
| superpowers:finishing-a-development-branch       | ✓ (PR flow, then archive) |

### Deliberately Skipped Skills

> None. All schema skills were used.

## 5. Surprises

- No new surprises; the nested `entity.binary_sensor.<key>.name` convention learned in Change 5 worked first time and the translation test confirmed it resolves via the registry.
- `plant_connected` is listed among diagnostic entities in PRD D7, but the §6 table note and this change's spec/design deliberately omit `entity_category`; flagged by final review as a product-intent observation only.

## 6. Promote candidates → long-term learning

- [x] ❌ declined 📌 **Share HA test scaffolding (FakeClient/setup/unload) via `tests/conftest.py` once a third test module needs it** → **Promote to config** (`openspec/config.yaml` → `operations.apply.guidance`)
  > **Why**: `test_binary_sensor.py` duplicated `test_sensor.py` helpers; a shared fixture would prevent drift, but two occurrences do not justify a rule yet.
  > **How to apply**: when a third HA platform test module is added, extract the shared FakeClient/entry setup helpers to `tests/conftest.py`.
