# P2 · Scope — request headers written to the application log at INFO

Run `20260901-111606-940571` · pack at `pack/pack.md` (~3900 of a 4000-token budget)

## 1 · Graph freshness — stated, not assumed

`build.py --check-fresh` answers **STALE**:

> `fork-digit-core - no freshness stamps — no committed shard, or one published before stamps existed`

The SOP permits scoping over a stale graph and forbids doing it silently, so it
is recorded here. The graph predates the freshness-stamp mechanism rather than
having drifted from a known-good state; nothing below rests on a claim that it
is current.

## 2 · In scope

One file, one statement.

- `core-services/egov-url-shortening/src/main/java/org/egov/url/shortening/controller/ShortenController.java`
  — the `log.info(headers.toString())` call in `shortenUrl`.
- One regression test in the same module's existing test tree, which the run's
  kind (`defect`) obliges it to name in `40-repro.md`.

## 3 · Out of scope, and why each

- **The duplicate logger.** The class declares `@Slf4j`'s `log` and an explicit
  `LOGGER` field. Unrelated to the exposure; widening a security fix to reach it
  would make the diff harder to review for no gain.
- **Every other module in the repository.** See §4 — the impact map reaches them,
  and the reason is the component model rather than this change.
- **The pre-existing test failure.** `UrlSorteningApplicationTest.testGetObjectMapper`
  was measured red at P0 before any change and is declared in the profile's
  `known_failures`. Fixing it here would put an unrelated repair inside this run.

## 4 · What the pack reached, and the honest reading of it

Seeded from the one file above, the pack reports:

| Section | Rows | In the changed module | Elsewhere |
|---|---|---|---|
| contracts | 10 | 0 | 10 |
| direct | 172 | 3 | 169 |
| indirect | 0 | — | — |
| config | 0 | — | — |
| tests | 234 | 9 | 225 |

Plus 353 contract nodes, of which 2 sit in the changed module.

**This is not a finding about the change; it is a finding about the model, and
it was predicted before the run opened.** This repository has no build manifest
at its root and 34 below it, and it was installed with `--single-component` —
recorded in the profile's `stack_note`. The harness refuses that shape by
default precisely because of this: with one component rooted at `.`, every path
in the repository belongs to it, so the blast radius of a one-line controller
change is computed across all 34 modules.

**So roughly 98% of the map above is an artefact of the component model.** The
9 in-module tests match the 9 test classes the module actually has, which is the
cross-check that the remaining 3.8% is real.

The budget elided 332 contract nodes, 149 direct files and all 234 test ROWS
from `pack.md` to fit 4000 tokens — graph rows, not executed tests, of which
P0 measured 12 in this module — counted and stated by the pack rather than
silently dropped, but it means the rendered pack is dominated by rows that do
not concern this change.

**What would fix it** is declaring components and re-installing, which cannot be
done inside a run whose gates pin artifacts naming the current model. It is
noted for the repository's owner, not actioned here.

## 5 · Cross-run overlap — advisory

`worktree.py --overlap` reports **4 findings**, one per other live run:

- `20260829-170852-5952ea`, `20260830-014302-872321`,
  `20260830-024123-8fe6c4`, `20260830-031808-1eed9d`

Each is reported as *also working in `fork-digit-core`*, compared on the
components the profile declares because this run has not made its trees yet.

**The honest reading:** with one synthesised component, every live run shares it
by construction, so these four advisories say *four runs are open*, not *four
runs touch this controller*. None of the four has an artifact under
`core-services/egov-url-shortening`. It is advisory by design — there is no
lock, and rebase-before-merge is the real enforcement — and it is recorded here
either way, including what it does and does not establish.

## 6 · Provenance

- Freshness: `tools/graph/build.py --check-fresh`, quoted verbatim above.
- Reach: `tools/graph/pack.py --seed <component>/<relpath> --no-svg`; counts read
  from `pack/pack.json`'s own `sections`, not from the rendered markdown.
- Overlap: `tools/sdlc/worktree.py --overlap`, quoted verbatim.
- Component model: `stack_note` in `.sdlc/profile.yml`, written by the installer
  at the time `--single-component` was given.
