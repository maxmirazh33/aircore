#!/usr/bin/env python3
"""Keep the translations of the interface and of the README in step with the English source.

Every translation was made from some English text. `tests/translation_sync.json` keeps a
short hash of that English text: per language and per key of the interface, per file and
per section of the README. When the English text changes and its hash no longer matches,
the translation is stale, and the check names what has to be translated again.

    python3 scripts/translation_sync.py --check
    python3 scripts/translation_sync.py --record de
    python3 scripts/translation_sync.py --record docs/README.de.md
    python3 scripts/translation_sync.py --record all

The check also compares the shape of each README with README.md: the headings and their
levels, the code blocks (the same bytes), the images, the rows of the tables, the
paragraphs and list items of every section, the line of languages at the top and the
markers that hide a part from the Marketplace.

Only the standard library is used, so the tests run it as they are.
"""

import argparse
from collections.abc import Sequence
import hashlib
import json
from pathlib import Path
import posixpath
import re
import sys
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components" / "aircore"
SOURCE = COMPONENT / "strings.json"
TRANSLATIONS = COMPONENT / "translations"
README = ROOT / "README.md"
DOCS = ROOT / "docs"
MANIFEST = ROOT / "tests" / "translation_sync.json"

ENGLISH = "en"
FENCE = "```"
MARKER = "ha-marketplace:exclude"
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)|<img\b[^>]*\bsrc=\"([^\"]+)\"")
SWITCHER_ITEM = re.compile(r"\*\*([^*]+)\*\*|\[([^\]]+)\]\(([^)\s]+)\)")
SWITCHER = re.compile(
    rf"^(?:{SWITCHER_ITEM.pattern})(?: · (?:{SWITCHER_ITEM.pattern}))+$",
)


def digest(text: str) -> str:
    """Return the short hash a translation records of its English original."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


# --- interface -----------------------------------------------------------------------


def leaves(node: Any, path: str = "") -> dict[str, str]:
    """Flatten a translation file to {"config.step.user.title": text}."""
    if isinstance(node, dict):
        flat: dict[str, str] = {}
        for key, value in node.items():
            flat.update(leaves(value, f"{path}.{key}" if path else key))
        return flat
    if not isinstance(node, str):
        raise TypeError(f"{path} is not a text")
    return {path: node}


def load_texts(path: Path) -> dict[str, str]:
    """Read a translation file as flat keys."""
    return leaves(json.loads(path.read_text(encoding="utf-8")))


def languages() -> list[str]:
    """The languages the interface is translated into, English left out."""
    return sorted(path.stem for path in TRANSLATIONS.glob("*.json") if path.stem != ENGLISH)


def interface_hashes(source: dict[str, str]) -> dict[str, str]:
    """The hash of every English text, as a translation records it."""
    return {key: digest(text) for key, text in sorted(source.items())}


def interface_problems(
    language: str, source: dict[str, str], recorded: dict[str, str] | None
) -> list[str]:
    """What in one language was translated from an English text that has changed since."""
    if recorded is None:
        return [f"interface {language}: nothing recorded, run --record {language}"]
    current = interface_hashes(source)
    problems = [
        f"interface {language}: {key} changed in English since it was translated"
        for key, value in current.items()
        if key in recorded and recorded[key] != value
    ]
    problems += [
        f"interface {language}: {key} is new in English and not recorded"
        for key in current
        if key not in recorded
    ]
    problems += [
        f"interface {language}: {key} is recorded but gone from English"
        for key in recorded
        if key not in current
    ]
    return problems


# --- README --------------------------------------------------------------------------


class Section(NamedTuple):
    """A heading with the text under it, down to the next heading of any level."""

    level: int  # 0 for the part before the first heading
    heading: str
    text: str


def outside_code(text: str) -> list[tuple[str, bool]]:
    """Each line, and whether it is outside a fenced code block (fences count as inside)."""
    lines: list[tuple[str, bool]] = []
    inside = False
    for line in text.splitlines():
        if line.startswith(FENCE):
            inside = not inside
            lines.append((line, False))
        else:
            lines.append((line, not inside))
    return lines


def sections(text: str) -> list[Section]:
    """Split a README at its headings, in order."""
    found: list[tuple[int, str, list[str]]] = [(0, "(top)", [])]
    for line, prose in outside_code(text):
        heading = re.match(r"^(#{1,6}) ", line) if prose else None
        if heading:
            found.append((len(heading.group(1)), line, []))
        found[-1][2].append(line)
    return [Section(level, heading, "\n".join(body).strip()) for level, heading, body in found]


def readme_hashes(text: str) -> list[str]:
    """The hash of every English section and its heading, as a translation records them."""
    return [f"{digest(part.text)} {part.heading}" for part in sections(text)]


def readmes() -> list[Path]:
    """The translations of the README."""
    return sorted(DOCS.glob("README.*.md"))


def readme_code(path: Path) -> str:
    """The language of a translated README: docs/README.pt-BR.md is pt-BR."""
    return path.name.removeprefix("README.").removesuffix(".md")


def relative(path: Path) -> str:
    """A path as the manifest and the messages name it."""
    return path.relative_to(ROOT).as_posix()


def readme_sync_problems(
    name: str, text: str, english: str, recorded: list[str] | None
) -> list[str]:
    """Which sections of a translation were made from English text that has changed since."""
    if recorded is None:
        return [f"{name}: nothing recorded, run --record {name}"]
    translated = sections(text)
    problems = []
    for index, part in enumerate(sections(english)):
        here = translated[index].heading if index < len(translated) else "(missing)"
        where = f"{name}: section {index} {here!r} (English {part.heading!r})"
        if index >= len(recorded):
            problems.append(f"{where} is new in English and not recorded")
        elif recorded[index].split(" ", 1)[0] != digest(part.text):
            problems.append(f"{where} changed in English since it was translated")
    if len(recorded) > len(sections(english)):
        problems.append(f"{name}: more sections recorded than README.md has")
    return problems


def code_blocks(text: str) -> list[str]:
    """The fenced code blocks, fences included."""
    blocks: list[str] = []
    current: list[str] | None = None
    for line in text.splitlines():
        if line.startswith(FENCE):
            if current is None:
                current = [line]
            else:
                blocks.append("\n".join([*current, line]))
                current = None
        elif current is not None:
            current.append(line)
    return blocks


def resolve(target: str, base: str) -> str:
    """A link target as a path from the root of the repository; a URL stays as it is."""
    if re.match(r"^[a-z]+:", target) or target.startswith("#"):
        return target
    return posixpath.normpath(posixpath.join(base, target))


def images(text: str, base: str) -> list[str]:
    """The images of a README in order, as paths from the root or as URLs."""
    return [resolve(match.group(1) or match.group(2), base) for match in IMAGE.finditer(text)]


def tables(text: str) -> list[int]:
    """The number of rows of every table, header and separator included."""
    rows: list[int] = []
    previous = False
    for line, prose in outside_code(text):
        row = prose and line.startswith("|")
        if row:
            if previous:
                rows[-1] += 1
            else:
                rows.append(1)
        previous = row
    return rows


def shape(text: str) -> list[tuple[int, int]]:
    """Paragraphs and list items of every section, outside code blocks.

    A translation says the same in the same pieces: a paragraph or an item that is
    split, merged or missing shows here, whatever the words. A number that ends up at
    the start of a wrapped line is not an item: an item starts after a blank line or
    right after another item.
    """
    result = []
    for part in sections(text):
        paragraphs = items = 0
        blank, in_list = True, False
        for line, prose in outside_code(part.text):
            if not prose or line.startswith(FENCE):
                blank = in_list = False
                continue
            if not line.strip():
                blank = True
                continue
            if line.startswith("- ") or (re.match(r"^\d+\. ", line) and (blank or in_list)):
                items += 1
                in_list = True
            elif not line.startswith("  "):
                in_list = False
                if blank and not line.startswith(("|", "!", "#")):
                    paragraphs += 1
            blank = False
        result.append((paragraphs, items))
    return result


def markers(text: str) -> list[tuple[int, str]]:
    """The Marketplace markers, with the index of the section each one is in."""
    found = []
    index = 0
    for line, prose in outside_code(text):
        if prose and re.match(r"^#{1,6} ", line):
            index += 1
        if MARKER in line:
            found.append((index, line.strip()))
    return found


def switcher(text: str, base: str) -> list[tuple[str, str | None]] | None:
    """The line of languages: (name, linked file or None for the bold one), in order."""
    for line in text.splitlines():
        if SWITCHER.match(line):
            return [
                (match.group(1), None)
                if match.group(1)
                else (match.group(2), resolve(match.group(3), base))
                for match in SWITCHER_ITEM.finditer(line)
            ]
    return None


def readme_structure_problems(name: str, text: str, english: str) -> list[str]:
    """How the shape of a translated README differs from README.md."""
    code = readme_code(Path(name))
    base = posixpath.dirname(name)
    problems = []

    levels = [part.level for part in sections(text)]
    source_levels = [part.level for part in sections(english)]
    if levels != source_levels:
        problems.append(
            f"{name}: headings {_levels(levels)} differ from README.md {_levels(source_levels)}"
        )

    blocks, source_blocks = code_blocks(text), code_blocks(english)
    if len(blocks) != len(source_blocks):
        problems.append(f"{name}: {len(blocks)} code blocks, README.md has {len(source_blocks)}")
    for index, (block, source_block) in enumerate(zip(blocks, source_blocks, strict=False)):
        if block != source_block:
            problems.append(f"{name}: code block {index + 1} differs from README.md")

    expected = [
        re.sub(rf"-{ENGLISH}(\.\w+)$", rf"-{code}\1", image) for image in images(english, "")
    ]
    if images(text, base) != expected:
        problems.append(f"{name}: images {images(text, base)} instead of {expected}")

    if tables(text) != tables(english):
        problems.append(
            f"{name}: table rows {tables(text)} differ from README.md {tables(english)}"
        )

    source_switcher = switcher(english, "")
    own = switcher(text, base)
    if source_switcher is None or own is None:
        problems.append(f"{name}: no line of languages")
    else:
        # The bold language of README.md becomes a link to it, the link here becomes bold.
        wanted = [
            (label, relative(README) if target is None else None if target == name else target)
            for label, target in source_switcher
        ]
        if own != wanted:
            problems.append(f"{name}: the line of languages differs from README.md")

    own_shape, source_shape = shape(text), shape(english)
    headings = [part.heading for part in sections(english)]
    for heading, own_part, source_part in zip(headings, own_shape, source_shape, strict=False):
        if own_part != source_part:
            problems.append(
                f"{name}: section {heading!r} has {own_part[0]} paragraphs and {own_part[1]} "
                f"list items, README.md {source_part[0]} and {source_part[1]}"
            )

    if markers(text) != markers(english):
        problems.append(
            f"{name}: Marketplace markers {markers(text)} differ from README.md {markers(english)}"
        )
    return problems


def _levels(levels: Sequence[int]) -> str:
    return " ".join(str(level) for level in levels[1:])


# --- manifest and command line -------------------------------------------------------


def load_manifest() -> dict[str, Any]:
    """The recorded hashes; empty when nothing has been recorded yet."""
    if not MANIFEST.exists():
        return {"interface": {}, "readme": {}}
    manifest: dict[str, Any] = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return manifest


def save_manifest(manifest: dict[str, Any]) -> None:
    """Write the recorded hashes in a stable order."""
    ordered = {
        "interface": dict(sorted(manifest["interface"].items())),
        "readme": dict(sorted(manifest["readme"].items())),
    }
    MANIFEST.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def check() -> list[str]:
    """Everything the tests check, as one list of problems."""
    manifest = load_manifest()
    source = load_texts(SOURCE)
    english = README.read_text(encoding="utf-8")
    problems: list[str] = []
    for language in languages():
        problems += interface_problems(language, source, manifest["interface"].get(language))
    for path in readmes():
        name, text = relative(path), path.read_text(encoding="utf-8")
        problems += readme_structure_problems(name, text, english)
        problems += readme_sync_problems(name, text, english, manifest["readme"].get(name))
    problems += [
        f"recorded language {language} has no translation"
        for language in manifest["interface"]
        if language not in languages()
    ]
    names = [relative(path) for path in readmes()]
    problems += [
        f"recorded {name} does not exist" for name in manifest["readme"] if name not in names
    ]
    return problems


def record(targets: Sequence[str]) -> list[str]:
    """Record the current English hashes for the given languages and files."""
    manifest = load_manifest()
    source = load_texts(SOURCE)
    english = README.read_text(encoding="utf-8")
    names = {relative(path): path for path in readmes()}
    wanted: list[str] = []
    for target in targets:
        if target == "all":
            wanted += languages() + list(names)
        else:
            wanted.append(target)

    refused: list[str] = []
    for target in dict.fromkeys(wanted):
        if target.endswith(".md"):
            path = ROOT / target if (ROOT / target).exists() else Path(target).resolve()
            name = relative(path) if path.is_relative_to(ROOT) else target
            if name not in names:
                refused.append(f"{target}: not a translation of the README")
                continue
            structure = readme_structure_problems(
                name, names[name].read_text(encoding="utf-8"), english
            )
            if structure:
                refused += structure
                continue
            manifest["readme"][name] = readme_hashes(english)
        elif target in languages():
            missing = sorted(set(source) - set(load_texts(TRANSLATIONS / f"{target}.json")))
            if missing:
                refused.append(f"interface {target}: not translated yet: {', '.join(missing)}")
                continue
            manifest["interface"][target] = interface_hashes(source)
        else:
            refused.append(f"{target}: neither a language of the interface nor a README file")
    save_manifest(manifest)
    return refused


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check that every translation of the interface and of the README was made from "
            "the current English text, or record that it now is."
        ),
        epilog=(
            "Workflow: change the English text (strings.json and translations/en.json, or "
            "README.md), update every translation in the same commit, then record them: "
            "--record de (the interface in German), --record docs/README.de.md (the German "
            "README), or --record all after updating every translation. Record only what you "
            "have actually translated: the record is what tells the check it is up to date."
        ),
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument(
        "--check",
        action="store_true",
        help="list every stale translation and every README that differs in shape",
    )
    action.add_argument(
        "--record",
        nargs="+",
        metavar="LANG|FILE|all",
        help=(
            "record the current English hashes: a language code (interface), "
            "a docs/README.<code>.md file, or all"
        ),
    )
    arguments = parser.parse_args(argv)

    if arguments.check:
        problems = check()
        for problem in problems:
            sys.stdout.write(problem + "\n")
        if problems:
            sys.stdout.write(f"{len(problems)} problems; see --help for the workflow\n")
            return 1
        sys.stdout.write("Every translation is in step with the English source.\n")
        return 0

    refused = record(arguments.record)
    for problem in refused:
        sys.stderr.write(problem + "\n")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
