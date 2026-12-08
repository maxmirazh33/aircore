#!/usr/bin/env python3
"""Print the section of CHANGELOG.md that describes one version.

The output is the description of the GitHub release: `release_notes.py 1.1.0 > notes.md`.
It fails when the changelog has no such section or the section is empty, so a release
cannot go out without a description.
"""

from pathlib import Path
import sys

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"


def notes(version: str, text: str) -> str:
    """Return the body of the section whose heading starts with the version."""
    body: list[str] | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            if body is not None:
                break
            if line[3:].split(" ")[0] == version:
                body = []
        elif body is not None:
            body.append(line)
    return "\n".join(body or []).strip()


def main() -> int:
    if len(sys.argv) != 2:
        sys.stderr.write("usage: release_notes.py <version>\n")
        return 2
    found = notes(sys.argv[1], CHANGELOG.read_text(encoding="utf-8"))
    if not found:
        sys.stderr.write(f"CHANGELOG.md has no description of {sys.argv[1]}\n")
        return 1
    sys.stdout.write(found + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
