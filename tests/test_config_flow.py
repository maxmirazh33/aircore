"""Configuration flow checks."""

from dataclasses import dataclass
from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest

from custom_components.aircore.aplus import AcPasscodeError
from custom_components.aircore.const import (
    APLUS_PORT,
    CONF_DEBUG_PACKETS,
    CONF_DEVICE,
    CONF_EXTRA_SENSORS,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_PASSCODE,
    CONF_PORT,
    CONF_SCAN_INTERVAL_SENSOR,
    CONF_SCAN_INTERVAL_STATE,
    DOMAIN,
)
from custom_components.aircore.device import AcError

from .data import HOST, MAC, NAME

OTHER_HOST = "192.0.2.11"

DISCOVERED = [{"host": HOST, "mac": MAC, "devtype": 0x4E2A}]


@dataclass
class AddressRequest:
    """What Home Assistant hands over when a device asks the router for an address.

    The class of Home Assistant itself has moved between releases and, in the older
    ones, cannot be imported without the packet sniffer installed. The flow reads these
    three fields and nothing else.
    """

    ip: str
    hostname: str
    macaddress: str


@pytest.fixture
def mock_setup():
    with patch("custom_components.aircore.async_setup_entry", return_value=True) as setup:
        yield setup


async def test_discovery_offers_found_device(hass: HomeAssistant, mock_setup) -> None:
    """A discovered device is offered in a list; no address typing required."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=DISCOVERED),
        patch("custom_components.aircore.device.AcDevice.authenticate"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_DEVICE: MAC, CONF_NAME: NAME}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == NAME
    assert result["data"][CONF_HOST] == HOST
    assert result["data"][CONF_MAC] == MAC


async def test_falls_back_to_manual_when_nothing_found(hass: HomeAssistant) -> None:
    """When the network stays silent, manual entry is offered straight away."""
    with patch("custom_components.aircore.config_flow.discover", return_value=[]):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "manual"


async def test_manual_entry_asks_the_device_for_its_mac(hass: HomeAssistant, mock_setup) -> None:
    """Manual entry needs the address only: the MAC comes from the device.

    A probe aimed at one address also gets through a router that drops broadcasts,
    which is the very reason manual entry exists.
    """
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=DISCOVERED[0]) as probe,
        patch("custom_components.aircore.device.AcDevice.authenticate"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_NAME: NAME, CONF_HOST: f" {HOST} "},
        )
        await hass.async_block_till_done()

    probe.assert_called_once_with(HOST)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MAC] == MAC
    assert result["data"][CONF_HOST] == HOST


async def test_silent_address_reported(hass: HomeAssistant) -> None:
    """An address nothing answers from is reported instead of creating a dead entry."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_NAME: NAME, CONF_HOST: HOST},
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "cannot_connect"


async def test_foreign_device_named_with_its_type(hass: HomeAssistant) -> None:
    """A Broadlink device of another type is not passed off as a silent address.

    The type goes into the message: it is what a bug report needs, and the user sees it
    without digging through the log.
    """
    foreign = {"host": HOST, "mac": MAC, "devtype": 0x2712}
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=foreign),
        patch("custom_components.aircore.device.AcDevice.authenticate") as authenticate,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_NAME: NAME, CONF_HOST: HOST},
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "unsupported_device"
    assert result["description_placeholders"] == {"devtype": "0x2712"}
    assert not authenticate.called


async def test_unreachable_device_reported(hass: HomeAssistant) -> None:
    """A device that answers the probe but refuses a session reports an error."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=DISCOVERED[0]),
        patch(
            "custom_components.aircore.device.AcDevice.authenticate",
            side_effect=AcError("no connection"),
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_NAME: NAME, CONF_HOST: HOST},
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "cannot_connect"


async def test_same_device_not_added_twice(
    hass: HomeAssistant, mock_setup, mock_config_entry
) -> None:
    """A device cannot be added twice: it is identified by MAC."""
    mock_config_entry.add_to_hass(hass)

    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=DISCOVERED[0]),
        patch("custom_components.aircore.device.AcDevice.authenticate"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_NAME: NAME, CONF_HOST: HOST},
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_known_unit_at_a_new_address_gets_it_updated(
    hass: HomeAssistant, mock_setup, mock_config_entry
) -> None:
    """A unit the router moved to another address is brought back by adding it again.

    The entry is found by MAC and refused as a duplicate, but the address it answered
    from replaces the stored one, which no longer leads anywhere.
    """
    mock_config_entry.add_to_hass(hass)
    moved = {"host": "192.0.2.77", "mac": MAC, "devtype": 0x4E2A}

    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=moved),
        patch("custom_components.aircore.device.AcDevice.authenticate"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_NAME: NAME, CONF_HOST: "192.0.2.77"},
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert mock_config_entry.data[CONF_HOST] == "192.0.2.77"


async def test_options_change_intervals(hass: HomeAssistant, mock_setup, mock_config_entry) -> None:
    """Polling intervals and toggles are changed through the options flow."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SCAN_INTERVAL_STATE: 15,
            CONF_SCAN_INTERVAL_SENSOR: 60,
            CONF_EXTRA_SENSORS: False,
            CONF_DEBUG_PACKETS: True,
        },
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options[CONF_SCAN_INTERVAL_STATE] == 15
    assert mock_config_entry.options[CONF_SCAN_INTERVAL_SENSOR] == 60
    assert mock_config_entry.options[CONF_EXTRA_SENSORS] is False
    assert mock_config_entry.options[CONF_DEBUG_PACKETS] is True


async def test_manual_entry_chosen_from_the_list(hass: HomeAssistant) -> None:
    """Manual entry stays reachable even when devices were found."""
    with patch("custom_components.aircore.config_flow.discover", return_value=DISCOVERED):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_DEVICE: "manual", CONF_NAME: NAME}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "manual"


NEWER = {"host": HOST, "mac": MAC, "port": APLUS_PORT}


async def test_newer_module_is_offered_among_the_found(hass: HomeAssistant, mock_setup) -> None:
    """A unit with a newer module is found by its own call and added over its own port."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.discover_aplus", return_value=[NEWER]),
        patch("custom_components.aircore.aplus.AplusAcDevice.authenticate"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["step_id"] == "user"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_DEVICE: MAC, CONF_NAME: NAME}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PORT] == APLUS_PORT
    assert result["data"][CONF_MAC] == MAC


async def test_manual_address_of_a_newer_module(hass: HomeAssistant, mock_setup) -> None:
    """An address the older call gets no answer from is asked the newer way."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch("custom_components.aircore.config_flow.probe_aplus", return_value=NEWER),
        patch("custom_components.aircore.aplus.AplusAcDevice.authenticate"),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PORT] == APLUS_PORT


async def test_newer_module_behind_a_router(hass: HomeAssistant, mock_setup) -> None:
    """A module whose MAC nothing reveals is added once the user tells the MAC."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch(
            "custom_components.aircore.config_flow.probe_aplus",
            return_value={**NEWER, "mac": None},
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
        )
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "mac"
        assert result["description_placeholders"] == {"host": HOST}

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_MAC: "not a mac"}
        )
        assert result["errors"] == {"base": "invalid_mac"}

        with patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            side_effect=AcError("wrong key"),
        ):
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {CONF_MAC: "00:00:5E:00:53:AE"}
            )
        assert result["step_id"] == "mac"
        assert result["errors"] == {"base": "no_session"}

        with patch("custom_components.aircore.aplus.AplusAcDevice.authenticate"):
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {CONF_MAC: "00-00-5E-00-53-AF"}
            )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == NAME
    assert result["data"] == {
        CONF_HOST: HOST,
        CONF_MAC: MAC,
        CONF_PORT: APLUS_PORT,
        CONF_NAME: NAME,
    }


async def test_newer_module_that_does_not_open_a_session(hass: HomeAssistant, mock_setup) -> None:
    """Silence after the connection was taken asks for a report, not for another address."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch("custom_components.aircore.config_flow.probe_aplus", return_value=NEWER),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            side_effect=AcError("silent"),
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "no_session"}


def _hands_out(passcode: bytes, seen: list):
    """An authentication that receives the passcode, noting what it started with."""

    def authenticate(device) -> None:
        seen.append(device.passcode)
        device.passcode = passcode

    return authenticate


async def test_passcode_of_a_newer_module_is_kept(hass: HomeAssistant, mock_setup) -> None:
    """The module hands its passcode out once, so it goes into the entry."""
    seen: list = []
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch("custom_components.aircore.config_flow.probe_aplus", return_value=NEWER),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=_hands_out(b"0123456789", seen),
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PASSCODE] == b"0123456789".hex()


async def test_passcode_survives_a_failed_attempt(hass: HomeAssistant, mock_setup) -> None:
    """What one attempt received is used by the next: the module will not repeat it."""
    seen: list = []

    def fails_after_the_passcode(device) -> None:
        _hands_out(b"0123456789", seen)(device)
        raise AcError("no session")

    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch("custom_components.aircore.config_flow.probe_aplus", return_value=NEWER),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        with patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=fails_after_the_passcode,
        ):
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
            )
        assert result["errors"] == {"base": "no_session"}

        with patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=_hands_out(b"0123456789", seen),
        ):
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
            )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert seen == [None, b"0123456789"]


async def test_module_that_keeps_its_passcode_back(hass: HomeAssistant, mock_setup) -> None:
    """Asked before since power-up: the way out is a power cycle, and the form says so."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch("custom_components.aircore.config_flow.probe_aplus", return_value=NEWER),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            side_effect=AcPasscodeError("silent"),
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "no_passcode"}


async def _found(hass: HomeAssistant, host: str = HOST, port: int = 80):
    return await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_INTEGRATION_DISCOVERY},
        data={CONF_HOST: host, CONF_MAC: MAC, CONF_PORT: port},
    )


async def _asked_for_address(hass: HomeAssistant, host: str = HOST):
    return await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_DHCP},
        data=AddressRequest(ip=host, hostname="ac_smt-00-53-af", macaddress=MAC),
    )


async def test_found_unit_only_needs_a_name(hass: HomeAssistant, mock_setup) -> None:
    """A unit the integration found by itself waits under «Discovered» for a name."""
    with patch("custom_components.aircore.device.AcDevice.authenticate"):
        result = await _found(hass)
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "confirm"
        assert result["description_placeholders"] == {"host": HOST, "mac": MAC}

        flow = hass.config_entries.flow.async_progress_by_handler(DOMAIN)[0]
        assert flow["context"]["title_placeholders"] == {"name": HOST}

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == NAME
    assert result["data"] == {CONF_HOST: HOST, CONF_MAC: MAC, CONF_PORT: 80, CONF_NAME: NAME}


async def test_found_unit_that_is_added_gets_its_new_address(
    hass: HomeAssistant, mock_config_entry, mock_setup
) -> None:
    """The router handed the unit another address: it is stored without a question."""
    mock_config_entry.add_to_hass(hass)

    result = await _found(hass, OTHER_HOST)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert mock_config_entry.data[CONF_HOST] == OTHER_HOST


async def test_found_unit_that_stays_silent_can_be_tried_again(
    hass: HomeAssistant, mock_setup
) -> None:
    """A failure keeps the unit under «Discovered» instead of throwing it away."""
    result = await _found(hass)
    with patch(
        "custom_components.aircore.device.AcDevice.authenticate", side_effect=AcError("silent")
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm"
    assert result["errors"] == {"base": "cannot_connect"}

    with patch("custom_components.aircore.device.AcDevice.authenticate"):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME}
        )
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_unit_that_joins_the_network_is_offered(hass: HomeAssistant, mock_setup) -> None:
    """An air conditioner asking the router for an address shows up by itself."""
    with patch(
        "custom_components.aircore.config_flow.probe",
        return_value={"host": HOST, "mac": MAC, "devtype": 0x4E2A},
    ):
        result = await _asked_for_address(hass)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm"

    with patch("custom_components.aircore.device.AcDevice.authenticate"):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME}
        )
        await hass.async_block_till_done()
    assert result["data"] == {CONF_HOST: HOST, CONF_MAC: MAC, CONF_PORT: 80, CONF_NAME: NAME}


async def test_other_broadlink_device_that_joins_is_left_alone(hass: HomeAssistant) -> None:
    """Plugs and remotes carry the same range of addresses: they are not offered."""
    with patch(
        "custom_components.aircore.config_flow.probe",
        return_value={"host": HOST, "mac": MAC, "devtype": 0x2737},
    ):
        result = await _asked_for_address(hass)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"


async def test_newer_module_that_joins_is_offered_with_the_mac_the_router_saw(
    hass: HomeAssistant, mock_setup
) -> None:
    """A newer module keeps its MAC to itself; the request for an address reveals it."""
    with (
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch(
            "custom_components.aircore.config_flow.probe_aplus",
            return_value={"host": HOST, "mac": None, "port": APLUS_PORT},
        ),
    ):
        result = await _asked_for_address(hass)
    assert result["step_id"] == "confirm"

    with patch("custom_components.aircore.aplus.AplusAcDevice.authenticate"):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME}
        )
        await hass.async_block_till_done()
    assert result["data"][CONF_MAC] == MAC
    assert result["data"][CONF_PORT] == APLUS_PORT


async def test_silent_device_that_joins_is_left_alone(hass: HomeAssistant) -> None:
    """Nothing answers at the address: there is nothing to offer."""
    with patch("custom_components.aircore.config_flow.probe", return_value=None):
        result = await _asked_for_address(hass)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"


async def test_unit_that_is_added_and_joins_again_gets_its_new_address(
    hass: HomeAssistant, mock_config_entry, mock_setup
) -> None:
    """A unit that is added is not asked anything: only its address is refreshed."""
    mock_config_entry.add_to_hass(hass)

    with patch("custom_components.aircore.config_flow.probe") as asked:
        result = await _asked_for_address(hass, OTHER_HOST)

    assert result["reason"] == "already_configured"
    assert mock_config_entry.data[CONF_HOST] == OTHER_HOST
    asked.assert_not_called()
