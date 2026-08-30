# P9 — Deploy plan

**Run** `20260830-014302-872321` · **kind** deploy-change · **gate** G5

## 1 · What is being deployed

One line of environment configuration, already committed on
`sdlc/20260830-014302-872321`:

| File | Change |
|---|---|
| `core-services/egov-url-shortening/src/main/resources/application.properties` | `kafka.consumer.config.session_timeout` 15000 → 30000 |

`git diff --stat` against the base: **1 file, 1 insertion, 1 deletion.** No
production code, no dependency, no schema.

## 2 · Where it is being deployed

**A local runtime on this machine.** It is a real deployment — a rebuilt
artifact replacing a running process — and it is **not production**, which is
why item 52's DORA measures stay null rather than counting this.

| Component | What it is |
|---|---|
| service | `egov-url-shortening` 2.9.3-SNAPSHOT, `java -jar`, port 8091 |
| postgres | `postgres:16-alpine`, host port 55432, schema migrated by Flyway |
| redis | `redis:7-alpine`, host port 56379 |
| kafka | `apache/kafka:3.8.0` (KRaft), port 9092 |

Host ports 55432/56379 are deliberate: 5432 and 6379 on this machine belong to
an unrelated project, and taking them would have been a deploy that broke
somebody else's work.

## 3 · What the deploy command actually does

`python .sdlc/deploy/deploy.py`, and the sequence matters:

1. **Rebuilds the jar.** The changed property is packaged *inside* the
   artifact, so this is not a runtime toggle. Skipping the rebuild would report
   a config change as deployed while the old bytes carried on serving.
2. **Replaces the running process** — stops the recorded pid, starts the new
   artifact.
3. **Waits for health.** `deployed` means *serving*: a process that is up and
   failing its own health check has not been deployed successfully.

The datastores are **not** restarted. Replacing the datastore on a config change
would be destructive for no reason.

## 4 · How to undo it

`git revert 048136b` on the branch, then run the same deploy command. The
rollback path is the deploy path, which is the property worth having — an undo
that uses different machinery is an undo nobody has tested.

The datastore is untouched by this change, so there is no data to migrate back.

## 5 · What G5 is being asked to approve

**That this build, of this change, may be deployed to this local runtime now.**

The cost is a rebuild (~30s) and a brief restart of a service nothing else
depends on. Approving it does not approve future deploys: G5 is the one gate
that is taken afresh every time, because every deploy has its own bill.

## 6 · What is verified afterwards, and what is not

`http://localhost:8091/egov-url-shortening/actuator/health` must return
`{"status":"UP"}` — the deploy command itself waits for that and fails if it
does not come.

**P10 is NOT active on this profile**, because no probes are configured. So
post-deploy verification is exactly the health check above and nothing more:
no smoke test, no rollback automation. That is a limit of this run, stated here
rather than discovered later.
