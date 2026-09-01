# P5 · Test — engine, coverage and supply chain

Run `20260901-111606-940571` · evidence in `50-suite.json`, `50-sca.json`, `50-sca.md`

## 1 · The engine

`suite.py --execute`, exit code read directly off the runner rather than through
a pipe, per the SOP's step 3.

| Step | Verdict | Detail |
|---|---|---|
| build | **green** | 4.9s, judged against P0's own build baseline |
| test | **quarantined** | exit 1; the baseline was red and the failure is declared |
| coverage | **not-declared** | no `coverage_command`; reported as a finding, not a pass |

Overall verdict **green**, with `coverage_enforcement: advisory` stated beside it.

## 2 · What the test result does and does not establish

The suite reports **14** tests and **1** failure. The P0 baseline recorded **12**
tests and exit 1. The failing test is the same one in both:
`org.egov.UrlSorteningApplicationTest.testGetObjectMapper`, declared in the
profile's `known_failures` and red before this run touched anything. The count
rises by two because this run adds two tests. The second was added when P6's
review found an acceptance criterion stated and never tested — the review loop
sending work back to P4, which also voided G3 and had it re-taken.

**Read the `quarantined` verdict narrowly.** The engine reaches it by observing
that the baseline was red and that `known_failures` is non-empty; it does not
compare the declared name against the failures that actually occurred. The same
verdict would follow if this change had broken something. What establishes that
it did not is the before/after comparison above — same failing test, two added
tests, no other change in the report — and not the verdict itself.

## 3 · Coverage

**Unmeasurable, which is a finding rather than a pass.** The component declares
no `coverage_command`, and the engine additionally looked for a report and found
none:

> `no coverage report under fork-digit-core — looked for cobertura.xml,
> coverage.xml, jacoco.xml, jacocoTestReport.xml, lcov.dat, lcov.info`

The module's `pom.xml` carries no jacoco plugin, so there is nothing to produce
one. `coverage_enforcement` is unset and floors at `advisory`, so this is
reported and does not hold the phase. No threshold is claimed to have been met,
which is the point.

## 4 · Supply chain

`sca.py` read **36** manifests and reported **194** findings across the whole
repository: 12 critical, 73 high, 76 medium, 15 low, 18 ungraded.

**103 of them held this phase open** — the 85 blocking under
`block_on: [critical, high]` plus the 18 ungraded, which hold the loop because a
finding with no CVSS score has not been graded rather than graded low.

**Exactly one is in the module this run changes** (postgresql 42.7.11,
CVE-2026-54291), and it is in 19 other manifests as well. This run adds no
dependency in any ecosystem.

The breadth is the component model, not the change: the repository has no build
manifest at its root and 34 below it, was installed `--single-component`, and so
the gate inherits every dependency in every module. `20-scope.md` §4 records the
same effect on the impact map.

**Declared, not fixed.** 85 distinct identities are now in
`sca_known_findings`; the phase went from 103 owed to 0 owed on that account.
Each identity carries its package VERSION, so a bump stops the match and the
finding blocks again — which is when somebody should look at it properly. The
mediums and lows the proposal also drafted are deliberately NOT declared:
accepting more than the gate asks for is a larger acceptance than this change
needs.

**A harness defect was found here and is filed rather than worked around
silently.** `sca.py --propose-quarantine` drafts the entries as a YAML block
list, and the profile template documents the field with a block-list example and
tells the adopter to paste the proposal's output. `policy.profile_list` reads
only INLINE lists, so the documented shape is read as an empty declaration: the
gate keeps blocking and nothing reports that the declaration was not read. The
entries here are written inline for that reason.

**What the gate did correctly**, recorded because it is evidence too: it dropped
108 manifests and 582 findings that were duplicates inside this harness's own
worktree copies of the repository, and it recorded `mutated: []` — it did not
write to the repository it was scanning.

## 5 · Scope

No component broke that the approved design does not cover, so no
`50-scope-add.md` is owed.
