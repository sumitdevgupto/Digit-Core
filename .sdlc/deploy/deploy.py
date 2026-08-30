"""Deploy egov-url-shortening to the local runtime. Repo-specific, by design.

This is the adopter's own `deploy_command`, so it lives in the adopter's tree -
the harness knows only that a command exists and what its exit code meant.

It is a REAL deployment, not a simulation: the service's properties are packaged
INTO the jar, so a configuration change is only deployed once the artifact is
rebuilt and the running process is replaced by one running the new artifact.
Anything less would report a config change as deployed while the old bytes kept
serving, which is the failure this whole phase exists to make visible.

Postgres, Redis and Kafka come from `docker-compose.yml` beside this file and
are the runtime deployed INTO. They are not restarted: replacing the datastore
on every config change would make the deploy destructive for no reason.
"""
from __future__ import annotations

import json
import os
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


def stop() -> None:
    """Replace the running process, or there is nothing new serving."""
    if not PIDFILE.is_file():
        say("stop: nothing recorded as running")
        return
    pid = PIDFILE.read_text(encoding="utf-8").strip()
    if pid.isdigit():
        cmd = (["taskkill", "/PID", pid, "/T", "/F"] if os.name == "nt"
               else ["kill", "-9", pid])
        subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        say(f"stop: replaced pid {pid}")
    PIDFILE.unlink(missing_ok=True)


def start(jar: Path) -> int:
    LOG.write_text("", encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as out:
        proc = subprocess.Popen(["java", "-jar", str(jar), *ARGS],
                                cwd=str(HERE), stdout=out, stderr=subprocess.STDOUT)
    PIDFILE.write_text(str(proc.pid), encoding="utf-8")
    say(f"start: pid {proc.pid}")
    return proc.pid


def wait_healthy(seconds: int = 120) -> bool:
    """Deployed means SERVING, not started. A process that is up and failing
    its own health check has not been deployed successfully."""
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(HEALTH, timeout=5) as resp:
                if resp.status == 200:
                    body = json.loads(resp.read().decode("utf-8"))
                    if str(body.get("status", "")).upper() == "UP":
                        say(f"health: UP after "
                            f"{seconds - int(deadline - time.time())}s")
                        return True
        except (urllib.error.URLError, OSError, ValueError, json.JSONDecodeError):
            pass
        time.sleep(3)
    say(f"health: still not UP after {seconds}s")
    return False


def main() -> int:
    jar = build()
    stop()
    start(jar)
    if not wait_healthy():
        say("deploy: FAILED - the new build is not serving")
        return 1
    say("deploy: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
