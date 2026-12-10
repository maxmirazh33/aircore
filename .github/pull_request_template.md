## What changes for a user

<!-- What someone using AirCore will notice. -->

## How it was tested

<!-- Tests added; for a change to a protocol, the real unit it was tried on (brand, module firmware). -->

## Checklist

- [ ] `ruff check`, `ruff format --check`, `mypy` and `pytest` pass
- [ ] A line under `## Unreleased` in `CHANGELOG.md`
- [ ] Texts changed in `strings.json` and in every file of `translations/`, and in every README (`README.md` and `docs/README.*.md`)
- [ ] Updated translations recorded with `python3 scripts/translation_sync.py --record <language|file|all>`; `--check` passes
