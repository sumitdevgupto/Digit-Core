# P1 · Requirements — request headers written to the application log at INFO

Run `20260901-111606-940571` · kind `defect` · derived from `00-intake.md`

## 1 · Cause, derived here rather than supplied

The intake reported a symptom only: INFO-level output contains a full dump of
inbound request headers, unlabelled. Reading the endpoint gives the cause.

`ShortenController.shortenUrl` binds the entire header map
(`@RequestHeader Map<String,String> headers`) and, as its first statement,
calls `log.info(headers.toString())`. The map is written whole, with no message
text saying what the line is.

**The endpoint uses exactly one header.** `tenantid` is read once, and only when
`is.environment.multi.instance` is true. Every other header — including
whatever authorisation token the caller sent — is logged and never used.

So the defect is a *breadth* defect, not a logging-level one: the line captures
everything in order to record one thing.

## 2 · Clarify sweep

Asked across the fixed taxonomy; the unambiguous ones are marked as such rather
than left silent.

| Area | Question | Answer |
|---|---|---|
| Scope | Remove the line, demote it, or narrow it? | **Narrow it** — log `tenantid` only, at INFO. Owner's ruling, 2026-09-01 |
| Scope (out) | The class declares both `@Slf4j`'s `log` and an explicit `LOGGER` field; only `log` is used here | **Out of scope.** A separate tidiness question, and widening this run to reach it would put an unrelated edit inside a security fix |
| Data shape | What may the line contain? | The `tenantid` value and a fixed label. Nothing else from the header map |
| Error behaviour | What if `tenantid` is absent? | Unchanged. The existing `INVALID_TENANTID` refusal already covers the multi-instance path; the log line must not itself throw when the header is missing |
| Performance | Impact? | Strictly less work than today — one map lookup instead of serialising the whole map |
| Tenancy / isolation | Does this change tenant behaviour? | No. `tenantid` resolution is untouched |
| Configuration | Anything new to tune? | No. No new property, no new dependency |

## 3 · Options

No option here adds a dependency, so the SPDX column is *none added* throughout
and performance differences are immaterial (one map lookup versus one map
serialisation per request).

| # | Option | Dependencies (SPDX) | Performance | Verdict |
|---|---|---|---|---|
| A | **Log `tenantid` only, at INFO, labelled** | none added | strictly less work than today | **Recommended and chosen** |
| B | Demote the whole dump to DEBUG | none added | same as today when DEBUG is on | Rejected: the values stay one log-level flag away from being written. A fix that a configuration change undoes is not a fix |
| C | Remove the line entirely | none added | least work | Rejected on balance: it is the cleanest security outcome but discards the request traceability the line was evidently added for, and nothing requires that loss |

**Recommendation, in one line:** take A — it removes the exposure completely
while keeping the one value the endpoint actually operates on.

## 4 · Acceptance criteria (EARS)

Each is individually verifiable at P11.

1. **WHEN** a request is received at `POST /shortener`, **THE SYSTEM SHALL NOT**
   write the value of any request header other than `tenantid` to the
   application log.
2. **WHEN** a request is received at `POST /shortener`, **THE SYSTEM SHALL**
   write one log line at INFO that names what it is reporting and carries the
   `tenantid` value.
3. **WHEN** a request arrives with no `tenantid` header, **THE SYSTEM SHALL**
   complete the log statement without raising, leaving the existing
   `INVALID_TENANTID` behaviour unchanged.
4. **WHEN** the module's test suite is run after the change, **THE SYSTEM
   SHALL** report at least the 12 tests the P0 baseline recorded, with no
   failure other than the one declared pre-existing in the profile's
   `known_failures`.

   *Corrected during P4.* As first written this said the suite must report the
   same number, 12. Criterion 5 obliges this run to ADD a regression test, so
   the two could not both hold — the suite reports 13. The floor is what was
   meant: no test disappears, and no new failure appears.
5. **WHEN** the change is reviewed, **THE SYSTEM SHALL** carry a regression test
   that fails against the unfixed controller and passes against the fixed one.

## 5 · Standards that apply

Read from `.sdlc/profile.yml` and the repository's own documents, not from the
task text.

- `gate_profile: team` — G1 through G5 all halt, and G3 is per diff.
- `review.block_on: [critical, high]` — the review loop may not exit with a
  finding at either severity open.
- `coverage_enforcement` is unset and floors at **advisory**; the module
  declares no coverage command and has no jacoco plugin, so changed-file
  coverage here is **unmeasurable** and is a finding rather than a gate.
- `known_failures` declares
  `org.egov.UrlSorteningApplicationTest.testGetObjectMapper`, measured red at
  P0 before any change was made.
- This run's kind is `defect`, so it owes `40-repro.md` naming the regression
  tests, and each name must appear in the change itself.
