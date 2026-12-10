# Contributing to AirCore

Thank you for helping. The most valuable contribution is a report from a real unit:
which brand and model, which module and firmware, what works and what does not.

## Reporting a unit or a problem

Use the [issue forms](https://github.com/maxmirazh33/aircore/issues/new/choose). They ask
for what a report needs:

- the versions of Home Assistant and AirCore;
- the app the unit is set up in (AC Freedom or AUX Home) and the firmware number of the
  module that app shows;
- how Home Assistant reaches the unit (same network, another VLAN or subnet);
- the **debug log** of the attempt:

  ```yaml
  logger:
    logs:
      custom_components.aircore: debug
  ```

- for a unit that is added, the **diagnostics** of its device (device page → three dots
  → Download diagnostics). They show the raw frames the unit sent; the address, the MAC
  and the passcode are left out.

The passcode of a module is never written to the log. The MAC is; mask it if you like.
Security problems go through the Security tab instead, see [SECURITY.md](SECURITY.md).

## Setting up for development

The tests run against a real Home Assistant through
`pytest-homeassistant-custom-component`. Python 3.14 is the one the newest Home Assistant
runs on:

```bash
python3.14 -m venv .venv
.venv/bin/pip install -r requirements-test.txt ruff
```

Before every commit:

```bash
.venv/bin/ruff check custom_components tests
.venv/bin/ruff format --check custom_components tests
.venv/bin/mypy
.venv/bin/pytest
```

`mypy` takes its settings from `pyproject.toml` and checks the integration with
`--strict`; it has to pass with no errors.

Coverage must stay at 95 % or more; the run fails below that.

GitHub Actions runs the same on every push, plus `hassfest` and the HACS checks; the type
check runs once, against the newest Home Assistant. The tests run as a matrix: every
supported Python against the oldest and the newest Home Assistant that runs on it, and
once more against the newest Home Assistant release without the test plugin. When the minimum version in `hacs.json` is raised, raise the `lowest` rows of the
matrix in `.github/workflows/validate.yml` with it.

Things the older test plugins are strict about:

- **No real HTTP session of Home Assistant in a test**: its executor leaves a shutdown
  thread behind that the plugin takes for a leak. Test a cloud client against a fake
  session, and replace `async_get_clientsession` in flow tests.
- **`homeassistant.components.bluetooth` cannot be imported** in the test environment;
  the flow imports it inside the steps that need it, and the tests replace it with a
  stub module.
- **Transport tests run their own event loop** with `asyncio.run`, not the plugin's
  loop. The device methods are coroutines; a TCP session of a newer module belongs to
  the loop that opened it, so a test runs its whole story in one `asyncio.run` and
  closes the device inside it. In flow and platform tests, patching a device method
  gives an `AsyncMock` by itself.

## How the code is laid out

| file | what it does |
|---|---|
| `device.py` | older module: Broadlink protocol over UDP 80, frames of the unit, decoding |
| `aplus.py` | newer module: local channel over TCP 12416, sessions, passcode |
| `ble.py` | newer module: WiFi setup over Bluetooth |
| `auxhome.py` | one sign-in to the AUX Home cloud for the passcode |
| `config_flow.py` | adding a unit: discovery, manual address, passcode, Bluetooth |
| `coordinator.py` | polling of settings and sensors |
| `climate.py`, `sensor.py`, … | entities |

The protocols are described in [docs/PROTOCOL.md](docs/PROTOCOL.md). `tests/fake_device.py`
and `tests/fake_aplus.py` are modules on the loopback interface that check what they are
sent the way the real firmware does; a change to a transport is tested against them.

## Changes

- **Translations**: every text a user sees exists in English (`strings.json` and
  `translations/en.json`, the same content), Russian and Spanish. A change to one
  language goes to all three in the same commit. The same holds for the three READMEs.
- **Changelog**: every change a user can notice gets a line under `## Unreleased` in
  `CHANGELOG.md`, in the same commit as the change.
- **Commits**: one logical change per commit, the subject in the imperative and in plain
  words («Keep the passcode a newer module hands out only once»).
- **Pull requests** go to `main`. Describe what a user will notice and how it was tested;
  a change to a protocol says which real unit it was tried on.

## Releasing

Only what has been confirmed on a real unit is released. Work in progress stays in a
branch that owners of such units install from its archive until then. The one exception
is a device type marked experimental in the README and on its device page: it is decoded
the way a confirmed type is, and is released so that its owners can report on it.

The version in `manifest.json` and `pyproject.toml` must match the tag. Tags carry no
prefix: `1.1.1`, not `v1.1.1`. For a release, `## Unreleased` becomes the version and the
date (`## 1.1.1 — 2026-12-10`) in the commit that raises the version; the tests fail while
the version in `manifest.json` has no section.

```bash
python3 scripts/release_notes.py 1.1.1 > notes.md
gh release create 1.1.1 --title 1.1.1 --notes-file notes.md
```

A tag alone is not enough: the Marketplace and HACS only see a published GitHub release,
and show its notes next to the update. The workflow `.github/workflows/release.yml`
builds `aircore.zip` (the contents of `custom_components/aircore`) and attaches it to the
release; a release is installed from that archive (`zip_release` in `hacs.json`), so check
that it is there. A release published without a description gets it from the changelog.
No pre-releases: check on a test Home Assistant, then publish a normal release.

Downloads per release:

```bash
gh api repos/maxmirazh33/aircore/releases --jq '.[] | "\(.tag_name) \([.assets[].download_count] | add)"'
```

Installations by version are in the analytics of Home Assistant:
`https://analytics.home-assistant.io/custom_integrations.json`, key `aircore` (only
installations that share analytics are counted).

## Marketplace, HACS and the brand

The repository is in the default catalogue, which both the Marketplace built into Home
Assistant since 2026.11 and HACS on older versions read. They take the name and the
minimum Home Assistant version from `hacs.json`, `categories` and `connectivity` from
`manifest.json`, and show `README.md` on the page of the integration, leaving out the part
between the `ha-marketplace:exclude` markers.

HACS searches the repository description and topics:

```
AirCore — local control of Broadlink air conditioners with the AC Freedom or AUX Home
app in Home Assistant, without cloud, account or MQTT. AUX, Zanussi, Ballu, Rovex, Tornado,
Electrolux, Centek, Rcool, Akai, Rinnai. Compressor state, output and coil temperature.
```

```
ac-freedom aux-home air-conditioner aux ballu bluetooth broadlink centek
custom-component electrolux hacs hacs-integration home-assistant
home-assistant-integration homeassistant hvac local-control rovex royal-clima
smart-home tornado zanussi
```

Since Home Assistant 2026.3 a custom integration serves its own images from
`custom_components/aircore/brand/`; nothing has to be submitted to the brands repository.

## Code of conduct

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).
