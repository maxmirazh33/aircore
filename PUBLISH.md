# Publishing checklist

## 1. Repository

Name: `aircore` — the brand alone. Searching by protocol and by appliance make
relies on the description and the topics below, so keep both filled in.

**Repository description** (HACS searches it):

```
AirCore — Broadlink air conditioners with the AC Freedom app in Home Assistant, directly,
without cloud or MQTT. AUX, Zanussi, Ballu, Rovex, Tornado, Electrolux, Centek, Rcool,
Akai, Rinnai.
Compressor state, output and coil temperature.
```

**Repository topics** — also used for search:

```
home-assistant  homeassistant  hacs  hacs-integration  custom-component
broadlink  ac-freedom  air-conditioner  climate  aux  zanussi  ballu  rovex  tornado
electrolux  hvac  smart-home
```

## 2. Checks before publishing

```bash
ruff check custom_components tests
ruff format --check custom_components tests
pytest
```

GitHub Actions runs the same on every commit, plus `hassfest` and HACS requirements.
The tests run as a matrix: every supported Python against the oldest and the newest Home
Assistant that runs on it, and once more against the newest Home Assistant release.
When the minimum version in `hacs.json` is raised, raise the `lowest` rows of the matrix
in `.github/workflows/validate.yml` with it.

## 3. Release

The version in `manifest.json` and `pyproject.toml` must match the tag. Tags carry no
prefix: `1.0.8`, not `v1.0.8`. A tag alone is not enough — the Marketplace and HACS only
see a published GitHub release, and show its notes to the user next to the update:

```bash
python3 scripts/release_notes.py 1.0.8 > notes.md
gh release create 1.0.8 --title 1.0.8 --notes-file notes.md
```

The notes come from `CHANGELOG.md`. Every change a user can notice gets a line under
`## Unreleased` in the same commit as the change. For a release, that heading becomes the
version and the date (`## 1.0.8 — 2026-12-07`) in the commit that raises the version; the
tests fail while the version in `manifest.json` has no section. A release published
without a description gets it from the changelog by the workflow
`.github/workflows/release.yml`.

Release only after the checks are green. The catalogue picks a release up within a few
hours.

A release is installed from the archive attached to it (`zip_release` in `hacs.json`):
`aircore.zip`, the contents of `custom_components/aircore`. The workflow
`.github/workflows/release.yml` builds and attaches it when the release is published;
a release without the archive cannot be installed, so check that it is there. An attached
file is also what GitHub counts downloads of, per release:

```bash
gh api repos/maxmirazh33/aircore/releases --jq '.[] | "\(.tag_name) \([.assets[].download_count] | add)"'
```

How many installations report the integration, by version, is in the analytics of Home
Assistant: `https://analytics.home-assistant.io/custom_integrations.json`, key `aircore`.
Only installations that share analytics are counted.

## 4. Marketplace and HACS

The repository is in the default catalogue (`hacs/default`), which both the Marketplace
built into Home Assistant since 2026.11 and HACS on older versions read. What they show
comes from three places:

- `hacs.json` — the name and the minimum Home Assistant version;
- `manifest.json` — `categories` and `connectivity`, which the Marketplace filters on;
- `README.md` — shown on the page of the integration; the part between the
  `ha-marketplace:exclude` markers is left out there.

## 5. Brand in Home Assistant

Nothing to submit. Since Home Assistant 2026.3 a custom integration serves its own
images from `custom_components/aircore/brand/`, and they take precedence over the CDN.
A pull request to `home-assistant/brands` is only needed for versions older than that.
