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
gh release create 1.0.8 --title 1.0.8 --notes-file notes.md
```

Release only after the checks are green. The catalogue picks a release up within a few
hours.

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
