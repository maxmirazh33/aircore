"""Every translation carries the same texts as the English source, with the same slots."""

import importlib.util
import json
from pathlib import Path
import re
import sys
from types import ModuleType
from typing import Any

import pytest

COMPONENT = Path(__file__).resolve().parent.parent / "custom_components" / "aircore"
SOURCE = COMPONENT / "strings.json"
TRANSLATIONS = sorted((COMPONENT / "translations").glob("*.json"))
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def _leaves(node: Any, path: str = "") -> dict[str, str]:
    if isinstance(node, dict):
        leaves: dict[str, str] = {}
        for key, value in node.items():
            leaves.update(_leaves(value, f"{path}.{key}" if path else key))
        return leaves
    assert isinstance(node, str), f"{path} is not a text"
    return {path: node}


def _load(path: Path) -> dict[str, str]:
    return _leaves(json.loads(path.read_text(encoding="utf-8")))


def test_english_translation_is_the_source() -> None:
    """translations/en.json is strings.json, word for word."""
    assert _load(COMPONENT / "translations" / "en.json") == _load(SOURCE)


def test_every_language_is_checked() -> None:
    """The glob finds the translations, so a broken path does not pass vacuously."""
    assert len(TRANSLATIONS) > 3


@pytest.mark.parametrize("path", TRANSLATIONS, ids=lambda path: path.stem)
def test_translation_has_the_keys_of_the_source(path: Path) -> None:
    """No text is missing in a language and none is left over."""
    source, translation = _load(SOURCE), _load(path)

    assert sorted(set(source) - set(translation)) == [], "missing"
    assert sorted(set(translation) - set(source)) == [], "extra"


@pytest.mark.parametrize("path", TRANSLATIONS, ids=lambda path: path.stem)
def test_translation_keeps_the_placeholders(path: Path) -> None:
    """Each text names the same placeholders as its English original, and none is empty."""
    source, translation = _load(SOURCE), _load(path)

    for key, text in translation.items():
        assert text.strip(), f"{key} is empty"
        assert sorted(PLACEHOLDER.findall(text)) == sorted(PLACEHOLDER.findall(source[key])), key


def _sync_script() -> ModuleType:
    """scripts/translation_sync.py, which records what each translation was made from."""
    path = COMPONENT.parent.parent / "scripts" / "translation_sync.py"
    spec = importlib.util.spec_from_file_location("translation_sync", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


SYNC = _sync_script()


@pytest.mark.parametrize(
    "path", [path for path in TRANSLATIONS if path.stem != SYNC.ENGLISH], ids=lambda path: path.stem
)
def test_translation_was_made_from_the_current_english_text(path: Path) -> None:
    """A text changed in English and left as it was in a language does not pass.

    After translating, record it: python3 scripts/translation_sync.py --record <language>.
    """
    recorded = SYNC.load_manifest()["interface"].get(path.stem)

    assert SYNC.interface_problems(path.stem, _load(SOURCE), recorded) == []


def test_record_lists_no_language_that_is_gone() -> None:
    """The manifest names only the languages that exist."""
    assert sorted(SYNC.load_manifest()["interface"]) == SYNC.languages()


def test_a_changed_english_text_makes_its_translations_stale() -> None:
    """The guard itself: changing one English text is reported, naming language and key."""
    source = _load(SOURCE)
    recorded = SYNC.interface_hashes(source)
    changed = {**source, "config.step.user.title": source["config.step.user.title"] + "!"}
    added = {**source, "config.step.user.extra": "New"}

    assert SYNC.interface_problems("de", source, recorded) == []
    assert SYNC.interface_problems("de", changed, recorded) == [
        "interface de: config.step.user.title changed in English since it was translated"
    ]
    assert SYNC.interface_problems("de", added, recorded) == [
        "interface de: config.step.user.extra is new in English and not recorded"
    ]
    assert SYNC.interface_problems("de", source, {**recorded, "gone": "0"}) == [
        "interface de: gone is recorded but gone from English"
    ]
    assert SYNC.interface_problems("de", source, None) == [
        "interface de: nothing recorded, run --record de"
    ]
