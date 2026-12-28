"""An entry of a unit with a newer module: the passcode has to outlive every restart."""

from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
import pytest

from custom_components.aircore.const import (
    APLUS_PORT,
    CONF_COUNTED,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_PASSCODE,
    CONF_PORT,
    CONF_TRANSPORT,
    DOMAIN,
    TRANSPORT_BLE,
)
from custom_components.aircore.device import AcError
from custom_components.aircore.diagnostics import async_get_config_entry_diagnostics

from .data import HOST, MAC, NAME, SENSOR_WORKING, STATE_SAMPLE
from .fake_ble import FakeBleModule, bluetooth_sees


def _bluetooth_sees(module, **kw):
    return bluetooth_sees(module, **kw)


PASSCODE = b"0123456789"


def _entry(**extra: str):
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    return MockConfigEntry(
        domain=DOMAIN,
        title=NAME,
        unique_id=MAC,
        data={CONF_HOST: HOST, CONF_MAC: MAC, CONF_PORT: APLUS_PORT, CONF_NAME: NAME, **extra},
    )


def _receives_passcode(then: Exception | None = None):
    """A first reading during which the module hands its passcode out."""

    def read_state(device) -> bytes:
        device.passcode = PASSCODE
        if then is not None:
            raise then
        return STATE_SAMPLE

    return read_state


async def test_passcode_received_on_start_is_stored(hass: HomeAssistant) -> None:
    """An entry made before the passcode was kept picks it up after a power cycle."""
    entry = _entry()
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.aircore.device.AcDevice.read_state",
            autospec=True,
            side_effect=_receives_passcode(),
        ),
        patch("custom_components.aircore.device.AcDevice.read_sensor", return_value=SENSOR_WORKING),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert entry.state is ConfigEntryState.LOADED
        assert entry.data[CONF_PASSCODE] == PASSCODE.hex()
        assert entry.runtime_data.device.transport == "aplus"

        diagnostics = await async_get_config_entry_diagnostics(hass, entry)
        assert diagnostics["entry"][CONF_PASSCODE] == "**REDACTED**"
        assert diagnostics["transport"] == "aplus"
        assert diagnostics["device_type"] is None


async def test_passcode_is_stored_even_when_the_start_fails(hass: HomeAssistant) -> None:
    """The module will not hand it out twice, whatever went wrong after."""
    entry = _entry()
    entry.add_to_hass(hass)
    with patch(
        "custom_components.aircore.device.AcDevice.read_state",
        autospec=True,
        side_effect=_receives_passcode(AcError("no session")),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert entry.data[CONF_PASSCODE] == PASSCODE.hex()


async def test_stored_passcode_is_given_to_the_device(hass: HomeAssistant) -> None:
    entry = _entry(**{CONF_PASSCODE: PASSCODE.hex()})
    entry.add_to_hass(hass)
    with (
        patch("custom_components.aircore.device.AcDevice.read_state", return_value=STATE_SAMPLE),
        patch("custom_components.aircore.device.AcDevice.read_sensor", return_value=SENSOR_WORKING),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert entry.runtime_data.device.passcode == PASSCODE
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_entry_of_a_bluetooth_unit_is_loaded(hass: HomeAssistant) -> None:
    """A unit that is controlled over Bluetooth is looked up by its MAC on startup."""
    module = FakeBleModule()

    async def connect(*args, **kw):
        return module

    entry = _entry(
        **{
            CONF_HOST: module.address,
            CONF_PASSCODE: PASSCODE.hex(),
            CONF_TRANSPORT: TRANSPORT_BLE,
        }
    )
    entry.add_to_hass(hass)
    with (
        _bluetooth_sees(module),
        patch("bleak_retry_connector.establish_connection", side_effect=connect),
        patch(
            "custom_components.aircore.device.AcDevice.read_state",
            autospec=True,
            return_value=STATE_SAMPLE,
        ),
        patch(
            "custom_components.aircore.device.AcDevice.read_sensor",
            return_value=SENSOR_WORKING,
        ),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    device = entry.runtime_data.device
    assert device.transport == "ble"
    # Before every link the module is looked up again; out of sight, the last one stays.
    with _bluetooth_sees(module):
        assert device._lookup() is module
    with _bluetooth_sees(None):
        assert device._lookup() is None


async def test_entry_of_a_bluetooth_unit_without_bluetooth_is_not_ready(
    hass: HomeAssistant,
) -> None:
    """No Bluetooth set up yet: the adapters may come up after the entry."""
    entry = _entry(
        **{
            CONF_HOST: "AA:BB:CC:DD:EE:FF",
            CONF_PASSCODE: PASSCODE.hex(),
            CONF_TRANSPORT: TRANSPORT_BLE,
        }
    )
    entry.add_to_hass(hass)
    with _bluetooth_sees(FakeBleModule(), set_up=False):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_entry_of_a_bluetooth_unit_not_seen_is_not_ready(hass: HomeAssistant) -> None:
    """A module that is not in sight holds the start up until it is."""
    entry = _entry(
        **{
            CONF_HOST: "AA:BB:CC:DD:EE:FF",
            CONF_PASSCODE: PASSCODE.hex(),
            CONF_TRANSPORT: TRANSPORT_BLE,
        }
    )
    entry.add_to_hass(hass)
    with _bluetooth_sees(None):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("socket_enabled")
async def test_entry_of_a_counted_unit_is_loaded(hass: HomeAssistant) -> None:
    """A unit kept as counted is counted with from the start, the plain way is not tried."""
    from .fake_aplus import PASSCODE_VALUE, FakeAplus

    module = FakeAplus(port=APLUS_PORT)
    module.counted_required = True
    entry = _entry(
        **{
            CONF_HOST: module.host,
            CONF_PASSCODE: PASSCODE_VALUE.hex(),
            CONF_COUNTED: True,
        }
    )
    entry.add_to_hass(hass)
    try:
        with patch(
            "custom_components.aircore.device.AcDevice.read_sensor", return_value=SENSOR_WORKING
        ):
            await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()

        assert entry.state is ConfigEntryState.LOADED
        device = entry.runtime_data.device
        assert device.counted is True
        assert module.secrets == [PASSCODE_VALUE]
    finally:
        module.close()
