"""Every translation of the README follows README.md: the same shape, the current text."""

from pathlib import Path

import pytest

from .test_translations import SYNC

ROOT = Path(__file__).resolve().parent.parent
ENGLISH = (ROOT / "README.md").read_text(encoding="utf-8")
READMES = sorted((ROOT / "docs").glob("README.*.md"))
NAME = "docs/README.de.md"


def _name(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def test_every_readme_is_checked() -> None:
    """The glob finds the translations, so a broken path does not pass vacuously."""
    assert len(READMES) > 3
    assert [path.name for path in READMES] == [
        f"README.{language}.md" for language in SYNC.languages()
    ]


@pytest.mark.parametrize("path", READMES, ids=lambda path: path.stem)
def test_readme_has_the_shape_of_the_source(path: Path) -> None:
    """Headings, code blocks, images, tables, languages and markers as in README.md."""
    text = path.read_text(encoding="utf-8")

    assert SYNC.readme_structure_problems(_name(path), text, ENGLISH) == []


@pytest.mark.parametrize("path", READMES, ids=lambda path: path.stem)
def test_readme_was_made_from_the_current_english_text(path: Path) -> None:
    """A section changed in README.md and left as it was in a translation does not pass.

    After translating, record it: python3 scripts/translation_sync.py --record <file>.
    """
    text = path.read_text(encoding="utf-8")
    recorded = SYNC.load_manifest()["readme"].get(_name(path))

    assert SYNC.readme_sync_problems(_name(path), text, ENGLISH, recorded) == []


def test_record_lists_no_readme_that_is_gone() -> None:
    """The manifest names only the translations that exist."""
    assert sorted(SYNC.load_manifest()["readme"]) == [_name(path) for path in READMES]


def test_a_changed_english_section_makes_its_translations_stale() -> None:
    """The guard itself: one changed English section is reported, naming file and heading."""
    translation = (ROOT / NAME).read_text(encoding="utf-8")
    recorded = SYNC.readme_hashes(ENGLISH)
    changed = ENGLISH.replace("## Options\n\n", "## Options\n\nOne more sentence.\n\n")

    assert SYNC.readme_sync_problems(NAME, translation, ENGLISH, recorded) == []
    assert SYNC.readme_sync_problems(NAME, translation, changed, recorded) == [
        f"{NAME}: section 14 '## Optionen' (English '## Options') changed in English since"
        " it was translated"
    ]
    assert SYNC.readme_sync_problems(NAME, translation, ENGLISH, None) == [
        f"{NAME}: nothing recorded, run --record {NAME}"
    ]


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (("## Optionen", "### Optionen"), "headings"),
        (("    custom_components.aircore: debug", "    aircore: debug"), "code block 1 differs"),
        (("images/device-de.png", "images/device-en.png"), "images"),
        (("| Option |", "| Option |\n| extra |"), "table rows"),
        (("**Deutsch**", "[Deutsch](README.de.md)"), "line of languages"),
        (("<!-- ha-marketplace:exclude-end -->\n", ""), "Marketplace markers"),
        (("- **Zahl**", "**Zahl**"), "list items"),
        (
            ("Ein Gerät pro Klimaanlage:\n\n", "Ein Gerät pro Klimaanlage:\n\nNoch ein Satz.\n\n"),
            "paragraphs",
        ),
    ],
    ids=["heading", "code", "image", "table", "languages", "marker", "item", "paragraph"],
)
def test_a_readme_of_another_shape_is_reported(change: tuple[str, str], problem: str) -> None:
    """The guard itself: each kind of difference in shape is caught."""
    translation = (ROOT / NAME).read_text(encoding="utf-8")
    old, new = change
    assert old in translation

    problems = SYNC.readme_structure_problems(NAME, translation.replace(old, new, 1), ENGLISH)

    assert len(problems) == 1
    assert problem in problems[0]


def test_a_number_at_the_start_of_a_wrapped_line_is_not_an_item() -> None:
    text = "## Router\n\nThe port is TCP\n12416. The MAC is asked for too.\n\n1. one\n2. two\n"
    assert SYNC.shape(text) == [(0, 0), (1, 2)]
