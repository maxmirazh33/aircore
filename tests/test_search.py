"""The search for other units that follows the setup of one."""

from unittest.mock import patch

from homeassistant.core import HomeAssistant

from custom_components import aircore
from custom_components.aircore.const import (
    APLUS_PORT,
    CONF_DEVTYPE,
    CONF_HOST,
    CONF_NAME,
    CONF_PORT,
    DOMAIN,
)

from .data import HOST, MAC, SENSOR_WORKING, STATE_SAMPLE

OTHER_HOST = "192.0.2.11"
OTHER_MAC = "00005e0053b0"
NEWER_HOST = "192.0.2.12"
NEWER_MAC = "00005e0053b1"

ADDED = {"host": HOST, "mac": MAC, "devtype": 0x4E2A}
OTHER = {"host": OTHER_HOST, "mac": OTHER_MAC, "devtype": 0x4E2A}
NEWER = {"host": NEWER_HOST, "mac": NEWER_MAC, "port": APLUS_PORT}


def _offered(hass: HomeAssistant) -> dict[str, dict]:
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    return {flow["context"]["unique_id"]: flow for flow in flows}


async def test_units_that_are_not_added_are_offered(hass: HomeAssistant, mock_config_entry) -> None:
    """Both kinds of module end up under «Discovered»; the unit that is added does not."""
    mock_config_entry.add_to_hass(hass)

    with (
        patch("custom_components.aircore.discover", return_value=[ADDED, OTHER]),
        patch("custom_components.aircore.discover_aplus", return_value=[NEWER]),
    ):
        await aircore._search(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    offered = _offered(hass)
    assert set(offered) == {OTHER_MAC, NEWER_MAC}
    assert offered[OTHER_MAC]["step_id"] == "confirm"


async def test_found_unit_of_an_experimental_type_keeps_its_type(hass: HomeAssistant) -> None:
    """The search hands the type over, so the unit is added under its own."""
    with patch("custom_components.aircore.discover", return_value=[{**OTHER, "devtype": 0x621F}]):
        await aircore._search(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    flow = _offered(hass)[OTHER_MAC]
    with (
        patch("custom_components.aircore.device.AcDevice.authenticate"),
        patch("custom_components.aircore.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {CONF_NAME: "Bedroom"}
        )
        await hass.async_block_till_done()

    assert result["data"][CONF_DEVTYPE] == 0x621F


async def test_search_stores_the_new_address_of_a_unit_that_is_added(
    hass: HomeAssistant, mock_config_entry
) -> None:
    mock_config_entry.add_to_hass(hass)

    with (
        patch("custom_components.aircore.async_setup_entry", return_value=True),
        patch("custom_components.aircore.discover", return_value=[{**ADDED, "host": OTHER_HOST}]),
    ):
        await aircore._search(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    assert mock_config_entry.data[CONF_HOST] == OTHER_HOST
    assert not _offered(hass)


async def test_search_that_cannot_use_the_network_offers_nothing(hass: HomeAssistant) -> None:
    with patch("custom_components.aircore.discover", side_effect=OSError("network is down")):
        await aircore._search(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    assert not _offered(hass)


async def test_setting_a_unit_up_starts_the_search(hass: HomeAssistant, mock_config_entry) -> None:
    """The first unit is added by hand; the rest then show up by themselves."""
    mock_config_entry.add_to_hass(hass)

    with (
        patch("custom_components.aircore.device.AcDevice.authenticate"),
        patch("custom_components.aircore.device.AcDevice.read_state", return_value=STATE_SAMPLE),
        patch("custom_components.aircore.device.AcDevice.read_sensor", return_value=SENSOR_WORKING),
        patch(
            "custom_components.aircore.device.AcDevice.read_firmware_version", return_value=10012
        ),
        patch("custom_components.aircore.discover", return_value=[ADDED, OTHER]) as search,
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done(wait_background_tasks=True)

    search.assert_called_once()
    assert set(_offered(hass)) == {OTHER_MAC}
    assert aircore.SEARCH not in hass.data


async def test_units_starting_together_share_one_search(
    hass: HomeAssistant, mock_config_entry
) -> None:
    mock_config_entry.add_to_hass(hass)
    hass.data[aircore.SEARCH] = True

    with patch("custom_components.aircore.discover") as search:
        aircore._look_for_others(hass, mock_config_entry)
        await hass.async_block_till_done(wait_background_tasks=True)

    search.assert_not_called()
    assert hass.data[aircore.SEARCH] is True


async def test_found_newer_module_is_added_on_its_own_port(hass: HomeAssistant) -> None:
    with patch("custom_components.aircore.discover_aplus", return_value=[NEWER]):
        await aircore._search(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    flow = _offered(hass)[NEWER_MAC]
    with (
        patch("custom_components.aircore.aplus.AplusAcDevice.authenticate"),
        patch("custom_components.aircore.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {CONF_NAME: "Bedroom"}
        )
        await hass.async_block_till_done()

    assert result["data"][CONF_HOST] == NEWER_HOST
    assert result["data"][CONF_PORT] == APLUS_PORT
