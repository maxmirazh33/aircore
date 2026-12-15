"""The changelog describes the version that is about to be released."""

import json
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "release_notes.py"


def _notes(version: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), version], capture_output=True, text=True, check=False
    )


def test_current_version_is_described() -> None:
    """A version bump without a section in the changelog does not pass."""
    manifest = json.loads((ROOT / "custom_components/aircore/manifest.json").read_text())

    result = _notes(manifest["version"])

    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("### ")


def test_project_version_matches_the_manifest() -> None:
    """A release bumps the version in pyproject.toml together with manifest.json."""
    manifest = json.loads((ROOT / "custom_components/aircore/manifest.json").read_text())
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())

    assert project["project"]["version"] == manifest["version"]


def test_notes_stop_at_the_next_version() -> None:
    """The description of one release does not run into the previous one."""
    result = _notes("1.0.6")

    assert result.returncode == 0
    assert "compressor sensors no longer go empty" in result.stdout
    assert "## " not in result.stdout.replace("### ", "")
    assert "A reply that answers another request" not in result.stdout


def test_unknown_version_fails() -> None:
    """Asking for a version the changelog does not know is an error, not empty notes."""
    result = _notes("0.0.0")

    assert result.returncode == 1
    assert "0.0.0" in result.stderr
