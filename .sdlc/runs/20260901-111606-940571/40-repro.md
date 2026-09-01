# P4 · Reproduction — request headers written to the application log at INFO

Run `20260901-111606-940571` · kind `defect`, so this document is owed before G3

## How it reproduces

Call `POST /shortener` with any header set. The controller's first statement
serialises the whole bound header map to INFO, so every header the caller sent
appears in the application log — including an authorisation token, which callers
of this endpoint do send.

Nothing about the request needs to be unusual. One ordinary call reproduces it.

## Reproduced mechanically, before the fix

Regression tests: `shortenUrl_doesNotLogHeaderValuesOtherThanTenantId` and
`shortenUrl_withNoTenantIdHeader_doesNotRaise`

Run against the controller as it stood, the test fails and the failure message
is the defect itself:

```
org.opentest4j.AssertionFailedError: a header value other than tenantid reached
the log: {tenantid=statelevel.city, auth-token=HEADER-VALUE-THAT-MUST-NOT-BE-LOGGED}
==> expected: <false> but was: <true>
```

The map in that message is the log line. The token value is in it.

Run against the fixed controller, on the same unchanged command, it passes.

## How the test works, and why it is built this way

It attaches a logback `ListAppender` to the `ShortenController` logger, drives
`shortenUrl` with a header map holding both `tenantid` and an `auth-token`, and
asserts on what the logger actually received — not on the source, and not on a
mock of the logger.

The header value it looks for is a fixed, entropy-free placeholder
(`HEADER-VALUE-THAT-MUST-NOT-BE-LOGGED`). What is asserted is that the value
does **not** appear, so it has to be recognisable rather than realistic; a
realistic-looking token in a committed test is a secret-scanner finding and a
worse defect than the one being fixed.

The controller is constructed directly with a mocked `URLConverterService`, and
`multiInstance` / `stateTenantId` are set with `ReflectionTestUtils` because
they are `@Value` fields with no Spring context in this test.

## What the suite reports

| | tests | failures |
|---|---|---|
| P0 baseline, before any change | 12 | 1 |
| after this change | 14 | 1 |

The one failure is the same one in both columns:
`org.egov.UrlSorteningApplicationTest.testGetObjectMapper`, declared in the
profile's `known_failures` and measured red at P0 before this run touched
anything. The count rises by two because this run adds two tests: the regression proof,
and a second covering the absent-header criterion, which P6's review recorded as
stated and never tested.

**Stated so the evidence is not over-read:** the harness's own P5 judge treats a
red baseline plus any non-empty `known_failures` as `quarantined` without
matching the declared names against the failures that actually occurred, so its
verdict here does not by itself establish that no regression was introduced.
What establishes it is the table above — same failing test, before and after —
and the full suite output recorded with this run.

## What was NOT changed

- The endpoint contract: path, method, request body, response body and status
  codes are all untouched, which is why the ADR boundary trigger was dismissed
  rather than answered.
- The pre-existing failing test, which belongs to a different defect.
- The class's unused second logger field, which is out of scope by the design's
  own §3.
