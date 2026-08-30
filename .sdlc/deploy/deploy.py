"""Deploy the service to the local runtime. Repo-specific, by design.

This is the adopter's own `deploy_command`, so it lives in the adopter's tree -
the harness knows only that a command exists and what its exit code meant.

It is a REAL deployment, not a simulation: the service's properties are packaged
INTO the jar, so a configuration change is only deployed once the artifact is
rebuilt and the running process is replaced by one running the new artifact.
Anything less would report a config change as deployed while the old bytes kept
serving, which is the failure this whole phase exists to make visible.

**Both halves of that failure happened here on the first real run, and the fixes
are the two rules below.**

**Stop what is SERVING, not what this script remembers starting.** The pid file
lives beside this script, and since P9 runs in the run's own worktree there is
one pid file per tree - so a service started from a different tree is invisible
to this one, `stop()` said "nothing recorded as running", and the new process
died on a port already in use. The port is the thing being replaced; it is what
gets asked.

**A health check that cannot say WHICH process answered is not evidence.** The
first run recorded `deployed: true` because the PREVIOUS service replied to the
probe - a green earned by the thing the deploy was supposed to replace. Health
is now UP *and* served by the pid this script started, and when ownership cannot
be determined that is said out loud rather than assumed: could-not-look is not a
pass.

Postgres, Redis and Kafka come from `docker-compose.yml` beside this file and
are the runtime deployed INTO. They are not restarted: replacing the datastore
on every config change would make the deploy destructive for no reason.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MODULE = REPO / "core-services" / "egov-url-shortening"
PORT = 8091
HEALTH = f"http://localhost:{PORT}/egov-url-shortening/actuator/health"
PIDFILE = HERE / "service.pid"
LOG = HERE / "service.log"

ARGS = [
    "--spring.datasource.url=jdbc:postgresql://localhost:55432/devdb",
    "--spring.datasource.driver-class-name=org.postgresql.Driver",
    "--spring.flyway.url=jdbc:postgresql://localhost:55432/devdb",
    "--spring.redis.host=localhost", "--spring.redis.port=56379",
    "--spring.kafka.bootstrap-servers=localhost:9092",
    f"--server.port={PORT}",
]


def say(text: str) -> None:
    print(text, flush=True)


def build() -> Path:
    """Rebuild the artifact. A config change lives inside the jar."""
    say("build: packaging the service")
    proc = subprocess.run(
        ["mvn", "-llr", "-q", "-f", str(MODULE / "pom.xml"), "-DskipTests", "package"],
        cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=1800, shell=(os.name == "nt"))
    if proc.returncode != 0:
        tail = (proc.stdout or proc.stderr or "").strip().splitlines()[-8:]
        raise SystemExit("build failed:\n  " + "\n  ".join(tail))
    jars = sorted((MODULE / "target").glob("egov-url-shortening-*.jar"))
    jars = [j for j in jars if not j.name.endswith(".original")]
    if not jars:
        raise SystemExit("build produced no jar")
    say(f"build: {jars[-1].name}")
    return jars[-1]


def listener() -> int | None:
    """The pid LISTENING on PORT, or None when that cannot be determined.

    None is could-not-look and never "nobody" - the caller must not read it as
    a free port, because acting on that is how the previous process ends up
    answering for the new one.
    """
    try:
        if os.name == "nt":
            out = subprocess.run(["netstat", "-ano", "-p", "TCP"],
                                 capture_output=True, text=True, timeout=60).stdout
            for line in (out or "").splitlines():
                bits = line.split()
                if len(bits) >= 5 and bits[3].upper() == "LISTENING" \
                        and bits[1].rsplit(":", 1)[-1] == str(PORT):
                    return int(bits[4])
            return 0
        out = subprocess.run(["lsof", f"-ti:{PORT}", "-sTCP:LISTEN"],
                             capture_output=True, text=True, timeout=60).stdout
        found = [int(x) for x in re.findall(r"\d+", out or "")]
        return found[0] if found else 0
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _kill(pid: int, why: str) -> None:
    cmd = (["taskkill", "/PID", str(pid), "/T", "/F"] if os.name == "nt"
           else ["kill", "-9", str(pid)])
    subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    say(f"stop: {why} pid {pid}")


def stop() -> None:
    """Replace whatever is SERVING, not whatever this tree remembers starting.

    The pid file is per-tree and P9 runs in the run's own worktree, so a service
    started from another tree leaves this one saying "nothing recorded as
    running" - after which the new process dies on a bound port and the old one
    keeps answering. The port is what is being replaced, so the port is asked.
    """
    recorded = ""
    if PIDFILE.is_file():
        recorded = PIDFILE.read_text(encoding="utf-8").strip()
    if recorded.isdigit():
        _kill(int(recorded), "replaced recorded")
    PIDFILE.unlink(missing_ok=True)

    for _ in range(10):
        holder = listener()
        if holder is None:
            say("stop: could not determine what holds the port")
            return
        if holder == 0:
            return
        if str(holder) != recorded:
            _kill(holder, "replaced incumbent on the port,")
        time.sleep(1)
    say(f"stop: port {PORT} is still held")


def start(jar: Path) -> subprocess.Popen:
    LOG.write_text("", encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as out:
        proc = subprocess.Popen(["java", "-jar", str(jar), *ARGS],
                                cwd=str(HERE), stdout=out, stderr=subprocess.STDOUT)
    PIDFILE.write_text(str(proc.pid), encoding="utf-8")
    say(f"start: pid {proc.pid}")
    return proc


def wait_healthy(proc: subprocess.Popen, seconds: int = 180) -> bool:
    """Deployed means THIS BUILD is serving.

    Three questions, and the first run answered only the last one. Is the
    process this script started still alive - a dead one is a failed deploy
    now, not in three minutes. Is the port held by IT - the first run recorded
    success because the process being replaced replied. And is it UP - a
    process that is up and failing its own health check has not been deployed.

    Liveness is `poll()` on the handle rather than a pid probe, because the
    portable pid probe is POSIX-only and the port this deploy loses is most
    likely lost on Windows.
    """
    pid, deadline = proc.pid, time.time() + seconds
    while time.time() < deadline:
        waited = seconds - int(deadline - time.time())
        if proc.poll() is not None:
            say(f"health: pid {pid} exited {proc.returncode} after {waited}s "
                f"- see {LOG.name}")
            return False
        holder = listener()
        if holder is None:
            say("health: cannot determine which process holds the port, so a "
                "reply proves nothing about what is serving")
            return False
        if holder and holder != pid:
            say(f"health: port {PORT} is held by pid {holder}, not the {pid} "
                f"this deploy started - a reply would be the OLD build's")
            return False
        if holder == pid:
            try:
                with urllib.request.urlopen(HEALTH, timeout=5) as resp:
                    if resp.status == 200:
                        body = json.loads(resp.read().decode("utf-8"))
                        if str(body.get("status", "")).upper() == "UP":
                            say(f"health: UP after {waited}s, served by pid {pid}")
                            return True
            except (urllib.error.URLError, OSError, ValueError,
                    json.JSONDecodeError):
                pass
        time.sleep(3)
    say(f"health: still not UP after {seconds}s")
    return False


def main() -> int:
    jar = build()
    stop()
    proc = start(jar)
    if not wait_healthy(proc):
        say("deploy: FAILED - the new build is not serving")
        return 1
    say("deploy: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
