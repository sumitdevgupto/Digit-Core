# P6 · Review — narrow the header log to the one value the endpoint uses

Run `20260901-111606-940571` · evidence in `prepass.json`, `prepass.md`, `60-review-loop.json`

## 0 · A weakness in this review, stated first

**The change was reviewed by the agent that wrote it.** Item 28's dogfood gate
deliberately used an independent reviewer, on the reasoning that a reviewer with
its own context finds things a continuation of the author's does not. Nothing
here corrects for that; it is recorded so the findings below are read for what
they are.

## 1 · Deterministic pre-pass

Run against the **worktree**, not the repository root — the change lives only in
`.sdlc-worktrees/<run>/fork-digit-core`, and pointing the pass at the base
checkout would review the code as it was before the change.

| Gate | Status | Findings |
|---|---|---|
| gitleaks | ok | 0 |
| ast-grep | ok | 0 |

Exit 0. Scope: the two touched files, no `review_exclude` patterns, and
`empty_after_exclude: false` — so the pass really looked at something.

**A deliberate detail that this confirms.** The regression test carries a
sentinel header value, and the secret gate did not flag it, because the value is
entropy-free by construction (`HEADER-VALUE-THAT-MUST-NOT-BE-LOGGED`). A
realistic-looking token in a committed test would have been a finding in the
change that fixes a token-logging defect.

**What was NOT demonstrated:** the pass reports zero pre-existing findings, so
the hunk-narrowing that keeps a pre-existing smell from being attributed to
whoever next edits the file was exercised without being observed. There was no
such smell in these files to exclude.

## 2 · Findings, by rubric category

Every finding is graded. `block_on` is `critical, high`.

| # | Category | Finding | Severity | Disposition |
|---|---|---|---|---|
| 1 | Security | `tenantid` is caller-supplied and is interpolated into a log message unescaped, so a caller can inject line breaks and forge log lines | medium | deferred |
| 2 | Logical correctness | The line logs `tenantid` even when `multiInstance` is false, in which case the endpoint uses `stateTenantId` and ignores the header — so the value logged may not be the tenant acted on | low | deferred |
| 3 | Tests | Acceptance criterion 3 (an absent `tenantid` must not raise) was stated at P1 and had no test | low | **accepted** |

**On finding 1**, which is the one worth arguing about: log injection through a
user-controlled value is real, and it is **pre-existing and reduced** by this
change rather than introduced by it. Before, the whole header map was written,
so every header was an injection vector; now one is. Deferred rather than fixed
because escaping log arguments is a repository-wide convention decision, not a
question this change can settle on its own — and item 66's debt flow is where a
deferred finding belongs.

**On finding 3**: accepted, and acted on. An accepted finding nobody acts on
makes the disposition meaningless.

## 3 · The loop sent work back to P4, and that is recorded here rather than smoothed over

`loop.py --iterate --score 8.8` answered **CLEAN at iteration 1 of at most 5**:
*"no block_on severity is open — the loop may exit."*

It said **may**, not must. Finding 3 was accepted, so P4 was re-entered for one
test — `shortenUrl_withNoTenantIdHeader_doesNotRaise` — which drives the endpoint
with no `tenantid` header at all and asserts the call completes.

**The cost is recorded because it is the mechanism working:** changing the
implementation changed bytes that G3 had pinned, so `approve.py --verify`
reported `40-impl/` and `40-repro.md` as *changed since G3 approved it*, and G3
was re-taken. A review that can send work back must be able to invalidate the
approval of what it sent back.

The suite after the loop: **14** tests, **1** failure — the same declared
pre-existing failure, against a P0 baseline of 12 and 1.

## 4 · Rubric score

**8.8 of 10**, reported for continuity and never the gate.

| Category | Weight | Awarded | Why |
|---|---:|---:|---|
| Logical correctness | 2.5 | 2.2 | finding 2 |
| Security | 2.0 | 1.7 | finding 1, pre-existing and reduced |
| Tests | 2.0 | 1.4 | finding 3 at review time; coverage unmeasurable on changed files |
| Error handling | 1.5 | 1.5 | the statement cannot raise; the absent-header path is now covered |
| Maintainability & style | 1.0 | 1.0 | matches the file's conventions; the added comment explains a non-obvious security rationale |
| Dependency hygiene | 1.0 | 1.0 | no dependency added in any ecosystem |

## 5 · What P7 is owed

Findings 1 and 2 are open and deferred. Neither is a `block_on` severity, so
neither holds the merge gate — but both are real and are carried to `70-triage.md`
rather than closed here.
