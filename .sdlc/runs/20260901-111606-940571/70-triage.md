# P7 · Triage — every finding, once, with a disposition

Run `20260901-111606-940571` · findings from `60-review.md` · G4 stands at this phase

## 1 · The tracker rows

Three findings were recorded at P6. All three appear here, exactly once.

| # | Finding | Severity | Status | Priority |
|---|---|---|---|---|
| 1 | `tenantid` is caller-supplied and interpolated into a log message unescaped, so a caller can inject line breaks and forge log lines | medium | **open — deferred** | next |
| 2 | The line logs `tenantid` even when `multiInstance` is false, where the endpoint uses `stateTenantId` and ignores the header | low | **open — deferred** | later |
| 3 | Acceptance criterion 3 (an absent `tenantid` must not raise) was stated at P1 and untested | low | **closed — fixed in this run** | — |

## 2 · Nothing loops back to P3

No row carries a `block_on` severity. `block_on` is `critical, high`; the open
rows are medium and low. So nothing goes back to design, and the run may present
itself at the merge gate.

**This is a statement about severity, not about importance.** Row 1 is a real
security observation and it is open.

## 3 · What is deliberately not being fixed, and why

**Row 1 — log injection through `tenantid`.** Deferred.

- The condition is **pre-existing and reduced by this change**, not introduced
  by it. Before, the whole header map was written to the log, so every header
  was an injection vector; after, one value is.
- Escaping log arguments is a repository-wide convention decision. Settling it
  inside a run scoped to one log statement would either apply a convention
  nobody agreed, or apply it in one file and nowhere else — which is worse than
  a recorded deferral, because it looks like the question was answered.
- **Agreed by:** the run's owner at G4, on this document. If that is not the
  intent, reject the gate and the row becomes a scope-add.

**Row 2 — the value logged may not be the tenant acted on.** Deferred.

- Cosmetic in effect: the line reports what the caller sent, which is true, but
  a reader may take it as the tenant the request was served under.
- Fixing it well means deciding what the line is *for* — request tracing or
  tenant attribution — which is the same conversation as row 1 and belongs with
  it rather than in a run that was asked to stop logging tokens.

**Both rows are debt, and the harness has a mechanism for that.** `debt.py`
files declared-and-accepted items back into intake as their own runs, deduped
against what is already open, so neither row depends on somebody remembering it.

## 4 · Arithmetic check

`60-review.md` records three findings. This document carries three rows. Row 3
is closed with the test that closed it named in `40-repro.md`; rows 1 and 2 are
open with reasons above. **Nothing vanished between the two documents**, which
is the check this step exists for.

## 5 · What the merge gate is being asked to approve

- One production statement changed in `ShortenController.java`, plus two added
  test methods, which take the suite from the 12 tests P0 measured to 14.
- Suite: **14** tests, **1** failure — the same failure the P0 baseline recorded
  against 12 tests, declared in `known_failures`.
- Build: green against its own baseline.
- Coverage on changed files: **unmeasurable**, and reported as a finding rather
  than a pass, because the module has no coverage command and no jacoco plugin.
- Supply chain: 103 pre-existing findings declared, none introduced by this run.
- Two open deferred findings, listed above.

**One limit the approver should have in front of them**, carried from
`50-tests.md`: the engine's `quarantined` test verdict is reached from a red
baseline plus a non-empty `known_failures`, without matching the declared name
against what actually failed. What shows this run introduced no regression is
the before-and-after comparison, not that verdict.
