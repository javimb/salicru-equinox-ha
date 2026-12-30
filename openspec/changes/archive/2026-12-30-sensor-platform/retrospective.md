# Retrospective: sensor-platform

> Written: 2026-12-30 (after verify passed)
> Commit range: `42660d6..20635f6`
> Worktree: /Users/javimb/.herdr/worktrees/salicru-equinox-ha/sensor-platform (branch sensor-platform)

---

## 0. Evidence

- **Commit range**: `42660d6..20635f6` (13 commits, plus this verify/retrospective commit)
- **Diff size**: +1866 / -6 across 10 files (implementation + artifacts), plus this verify/retrospective commit
- **Tasks done**: 18/18 (`grep -cE '^\s*- \[x\]' plan.md` → 18; unchecked → 0)
- **Active hours**: ~1.5h
- **Subagent dispatches**: 13 (4 implementers + 4 task reviewers + 1 Task 3 fix + 1 Task 3 re-review + 1 final review + 1 final fix + 1 final re-review)
- **New external dependencies**: none (`manifest.json` `requirements` stays `[]`)
- **Bugs encountered post-merge**: none (pre-merge)
- **OpenSpec validate state at archive**: pass (`openspec validate --all --strict` → 5/5 valid)
- **Test coverage signal**: 126 pytest tests passing (95 before + 31 new sensor tests; 3 test functions added in final fix)

Commit chain (chronological):

```
42660d6 docs(roadmap): mark change 4 implemented (base, previous change tip)
6fb579e docs(openspec): add sensor-platform change artifacts
08dfae7 feat(sensor): add plant measurement and energy sensors
39f8077 chore(plan): check off Task 1
b04e254 feat(sensor): add diagnostic plant sensors
17d39d5 chore(plan): check off Task 2
dc6da7c feat(sensor): add inverter power sensors and sub-devices
a5a6a77 fix(sensor): read inverter power from latest coordinator snapshot
86759f9 chore(plan): check off Task 3
b56d1eb feat(translations): add sensor entity names
db8246d chore(plan): check off Task 4
c667051 fix(sensor): nest entity names and clear unmatched inverter values
20635f6 docs(openspec): clarify unmatched inverter sensor behavior
```

---

## 1. Wins

- [evidence: `sensor.py`; `tests/test_sensor.py`] The full PRD §6 catalog is exposed with exact units, `device_class`, `state_class`, precision, diagnostic category, and live values sourced on every read from the coordinator snapshot.
- [evidence: `tests/test_sensor.py`] Availability truth table is covered end-to-end: failed refresh makes everything unavailable; stale/missing timestamp hides measurement/energy + `last_update` while diagnostics stay available.
- [evidence: `sensor.py` `_match_inverter_props`; tests] Inverter matching follows the PRD fallback chain (serialNumber then index, skip unmatched) with correct sub-device metadata, `via_device`, `serialNumber` attribute, and live refresh updates.
- [evidence: Task 3 review + `a5a6a77`, final review + `c667051`] Review gates caught two real issues: the inverter sensor cached setup-time props, and unmatched props fell back to stale values; both fixed with tests before merge.
- [evidence: final review + `c667051`] Translation-resolution test now proves HA resolves actual entity names, not merely that JSON keys exist.

## 2. Misses

- 🟡 [painful | evidence: final review Critical + `c667051`] Translation task wrote flat `entity.sensor.<key>` strings and verified only key symmetry, so all entity names fell back to HA generic class names until the final review caught the missing `.name` nesting.
- 🟡 [painful | evidence: Task 3 review Important + `a5a6a77`] `SalicruInverterPowerSensor` cached matched props at setup and ignored later coordinator snapshots; required a fix round and a live-refresh test.
- 📌 [nit | evidence: final review + `c667051`] `_props` initially fell back to initial props when a later snapshot no longer matched, keeping available sensors on stale values; now reports `unknown` and omits the attribute.
- 📌 [nit | evidence: ledger] Deferred minors remain: deprecated `via_device` warning (HA 2027.8), duplicate serials collapse identity, inverter identity frozen at setup, power precision assertion matches HA inferred default.

## 3. Plan deviations

| Plan task | What changed | Why |
| --------- | ------------ | --- |
| Task 3 (fix round) | Inverter sensor stores inverter+index and resolves props from live `coordinator.data` | Entities are created once at setup; cached props froze values after refresh |
| Final fix | Nested `entity.sensor.<key>.name` in en/es and added resolved-name/catalog tests | HA ignores flat translation strings; tests must pin resolved names |
| Final fix | Unmatched-after-refresh inverter sensor renders `unknown`, omits `serialNumber`; spec/design clarified | Avoid stale fallback on fresh snapshots |
| Verify | `last_update` test asserts no `state_class`; alarms test asserts exact encoding | Optional review minors |

## 4. Skill / workflow compliance

| Skill                                            | Used |
| ------------------------------------------------ | ---- |
| superpowers:brainstorming                        | ✓ (design captured directly in brainstorm.md/design.md) |
| superpowers:writing-plans                        | ✓ |
| superpowers:using-git-worktrees                  | ✓ (worktree created at `/Users/javimb/.herdr/worktrees/salicru-equinox-ha/sensor-platform`) |
| superpowers:subagent-driven-development          | ✓ |
| (transitive) superpowers:test-driven-development | ✓ (RED/GREEN evidence for Tasks 1–3 and both fix rounds) |
| (transitive) superpowers:requesting-code-review  | ✓ (task reviews, fix re-review, final whole-branch review, final re-review) |
| superpowers:finishing-a-development-branch       | ✓ (PR flow, then archive) |

### Deliberately Skipped Skills

> None. All schema skills were used.

## 5. Surprises

- Home Assistant entity translations need nested `{"name": "..."}` objects under `entity.sensor.<key>`; a flat string map passes JSON/key checks but silently yields generic fallback names and wrong entity IDs.
- HA 2026.x stores `suggested_display_precision` in entity registry options rather than state attributes, and `device_registry.async_get_device` is replaced by `async_get_device_by_identifier`.
- `via_device` tuple in `DeviceInfo` is deprecated in HA 2026.10 (removal planned 2027.8); `via_device_id` is the future-safe key.

## 6. Promote candidates → long-term learning

- [x] ❌ declined — 🟡 **HA entity translations use nested `.name` keys, and tests must assert resolved entity names** → **Promote to config** (`openspec/config.yaml` → `operations.apply.guidance`)
  > **Why**: Flat `entity.sensor.<key>: "..."` strings passed key-structure checks but HA ignored them, producing generic names and wrong entity IDs until the final review caught it.
  > **How to apply**: when a task adds HA entity translations, require `{"name": "..."}` nesting and a test asserting registry `original_name`/friendly names resolve in at least one locale.
