"""Release steps for this repository. Repo-specific, by design.

The harness knows only that a command exists, what it printed, and what it
exited with. What a version IS, and where a changelog comes from, are facts
about THIS repository - so they live here, next to `.sdlc/deploy/deploy.py`,
for the same reason.

`version` prints the release version and nothing else, because the harness
reads the last version-shaped line of stdout and anything chattier is a guess
it should not have to make. `changelog` writes the file and prints where it
went.

Neither publishes. Tagging is the harness's default `git tag -a`, and pushing
a tag is the same act as the merge click, which stays a human's.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MODULE = REPO / "core-services" / "egov-url-shortening"
CHANGELOG = REPO / "CHANGELOG.md"


def pom_version() -> str:
    """The module's declared version, from its own pom rather than a guess."""
    text = (MODULE / "pom.xml").read_text(encoding="utf-8")
    # The FIRST <version> after <artifactId>egov-url-shortening</artifactId>;
    # a pom's first <version> overall belongs to the parent.
    after = text.split("<artifactId>egov-url-shortening</artifactId>", 1)
    if len(after) < 2:
        raise SystemExit("this module's artifactId is not in its own pom")
    found = re.search(r"<version>([^<]+)</version>", after[1])
    if not found:
        raise SystemExit("no <version> follows this module's artifactId")
    return found.group(1).strip()


def bumped(current: str, level: str) -> str:
    """The release version. `-SNAPSHOT` off first: releasing a snapshot is
    releasing something that says about itself that it is not a release."""
    base = current.replace("-SNAPSHOT", "")
    parts = [int(p) for p in re.findall(r"\d+", base)[:3]] or [0]
    while len(parts) < 3:
        parts.append(0)
    major, minor, patch = parts
    if level == "major":
        major, minor, patch = major + 1, 0, 0
    elif level == "minor":
        minor, patch = minor + 1, 0
    elif level == "patch":
        patch += 1
    elif level == "release":
        pass                    # drop the snapshot suffix and nothing more
    else:
        raise SystemExit(f"unknown level {level!r} - "
                         f"major, minor, patch or release")
    return f"{major}.{minor}.{patch}"


def git(*args: str) -> str:
    proc = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=300)
    return (proc.stdout or "") if proc.returncode == 0 else ""


def changelog(version: str) -> None:
    """Everything since the last tag, or everything, said plainly."""
    last = git("describe", "--tags", "--abbrev=0").strip()
    span = f"{last}..HEAD" if last else "HEAD"
    lines = [ln for ln in git("log", "--no-merges", "--pretty=%s", span,
                              "-n", "200").splitlines() if ln.strip()]
    body = [f"## {version}", "",
            f"Since `{last}`." if last else "First tagged release.", ""]
    body += [f"- {ln}" for ln in lines] or ["- (no commits in range)"]
    body += [""]
    old = CHANGELOG.read_text(encoding="utf-8") if CHANGELOG.is_file() else ""
    CHANGELOG.write_text("\n".join(body) + "\n" + old, encoding="utf-8",
                         newline="\n")
    print(f"wrote {CHANGELOG.name}: {len(lines)} commit(s) since "
          f"{last or 'the beginning'}")


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: cut.py version <level> | cut.py changelog <version>",
              file=sys.stderr)
        return 2
    what, arg = argv[0], argv[1]
    if what == "version":
        print(bumped(pom_version(), arg))
        return 0
    if what == "changelog":
        changelog(arg)
        return 0
    print(f"unknown step {what!r}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
