# P3 · Design — narrow the header log to the one value the endpoint uses

Run `20260901-111606-940571` · approved scope in `20-scope.md` · G1 taken

## 1 · Change set

One component (`fork-digit-core`, the synthesised single component), two files.

### `core-services/egov-url-shortening/src/main/java/org/egov/url/shortening/controller/ShortenController.java`

Replace the first statement of `shortenUrl`, which today serialises the whole
bound header map:

- **Remove** the unlabelled full-map INFO line.
- **Add** a labelled INFO line carrying only the `tenantid` value read from the
  same map. It must not throw when the header is absent — the map lookup
  returns null and the existing `INVALID_TENANTID` refusal below is unchanged
  and still owns that case.

No signature change, no new field, no new dependency, no property. The method's
behaviour after the log statement is untouched.

### `core-services/egov-url-shortening/src/test/java/org/egov/url/shortening/controller/ShortenControllerTest.java`

Add one regression test (named in §2 and in `40-repro.md`).

**Order:** test first, so it is seen to fail against the unfixed controller, then
the controller change.

## 2 · Test plan

The module declares no coverage command and its pom carries no jacoco plugin, so
changed-file coverage is **unmeasurable** here and `coverage_enforcement` floors
at advisory. The plan therefore targets *behaviour*, and says so rather than
quoting a threshold it cannot measure against.

One test, named rather than described:

- **`shortenUrl_doesNotLogHeaderValuesOtherThanTenantId`** — drives `shortenUrl`
  with a header map containing both `tenantid` and an `auth-token` carrying a
  recognisable value, captures the logger output, and asserts the captured log
  does **not** contain the `auth-token` value while it **does** contain the
  `tenantid` value.

It fails against the unfixed controller because today's statement writes the
whole map, so the token value appears. It passes against the fixed one.

**Not planned, deliberately:** a test that the method still returns a shortened
URL. `ShortenControllerTest` already covers that path, and duplicating it here
would add a test that passes before and after — documentation, not defence.

## 3 · ADR triggers

`adr.py --target <repo> --run <id> --check` was run and its answer is recorded
in §5 below rather than summarised. The trigger is the tool's reading of what
the named files declare in the graph, not this document's reading of itself.

## 4 · Rejected alternatives

Carried from `10-requirements.md` so the design records what it did not do:

- **Demote the whole dump to DEBUG.** Rejected: the values remain one log-level
  change away from being written, so a configuration change undoes the fix.
- **Delete the line outright.** Rejected on balance: cleanest security outcome,
  but it discards the request traceability the line was evidently there for, and
  nothing requires that loss.

## 5 · What the ADR check answered

Recorded verbatim after this document's change set was written, per the SOP's
rule that the trigger is not the author's own reading:

`adr.py --check` fired ONE trigger and it is recorded here verbatim:

> `[boundary] ShortenController.java — changes a contract another component
> reaches across — the shape of a call, a topic or a published spec`
> `…:41 declares DG_EXPOSES → ep:/egov-url-shortening/shortener`
> `…:67 declares DG_EXPOSES → ep:/egov-url-shortening/{}`

**Dismissed, with the reason recorded in the run's dismissal log rather than
only here:** the change is confined to a log statement inside `shortenUrl`. No
element of the exposed contract moves — path, HTTP method, request body,
response body and status codes are all unchanged — and both `DG_EXPOSES`
declarations are untouched. The trigger is file-granular: it fires on what the
FILE declares, not on what this edit alters, so it fires for any change to a
controller.

No `30-adr-*.md` is owed. Re-running `adr.py --check` after the dismissal exits
0 with nothing outstanding.

**Also reported by the check, and recorded because it is a fact about this
document rather than about the change:** three backticked names in §1–§4 —
`20-scope.md`, `40-repro.md`, `10-requirements.md` — are read as file names and
not found in the workspace. They are this run's own sibling artifacts. The check
counts them and carries on; nothing is owed on their account.
