"""Configuration flow checks."""

import contextlib
from dataclasses import dataclass
from functools import partial
import logging
import sys
import types
from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest

from custom_components.aircore.aplus import AcPasscodeError
from custom_components.aircore.auxhome import (
    AuxHomeAuthError,
    AuxHomeError,
    AuxHomeLockedError,
    AuxHomeNoPasscode,
    AuxHomeRefused,
    AuxHomeUnitMissing,
    UnitSecrets,
)
from custom_components.aircore.ble import (
    AcBluetoothError,
    AcBluetoothNoPasscode,
    AcBluetoothPasscodeRefused,
)
from custom_components.aircore.const import (
    APLUS_PORT,
    CONF_COUNTED,
    CONF_DEBUG_PACKETS,
    CONF_DEVICE,
    CONF_DEVTYPE,
    CONF_EXTRA_SENSORS,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_PASSCODE,
    CONF_PORT,
    CONF_SCAN_INTERVAL_SENSOR,
    CONF_SCAN_INTERVAL_STATE,
    CONF_TRANSPORT,
    DOMAIN,
)
from custom_components.aircore.device import AcError, AcLockedError, research

from .data import HOST, MAC, NAME, STATE_SAMPLE
from .fake_ble import FakeBleModule, bluetooth_sees
from .fake_device import TCL_STATE, FakeAc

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
        patch("custom_components.aircore.config_flow.research") as research,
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
    # What it answers goes to the log for a report; no entry is made of it.
    research.assert_awaited_once_with(HOST, MAC, 0x2712)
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


async def test_locked_module_is_told_apart(hass: HomeAssistant) -> None:
    """A module locked in the vendor app gets its own error, with the way out."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=DISCOVERED[0]),
        patch(
            "custom_components.aircore.device.AcDevice.authenticate",
            side_effect=AcLockedError("locked"),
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
    assert result["errors"]["base"] == "module_locked"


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


async def test_module_taken_with_counted_frames_keeps_the_way(
    hass: HomeAssistant, mock_setup
) -> None:
    """The way a unit was taken stays with the entry, so the plain way is not retried."""

    def counted(device) -> None:
        device.counted = True

    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch("custom_components.aircore.config_flow.probe_aplus", return_value=NEWER),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=counted,
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_COUNTED] is True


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
        with (
            patch(
                "custom_components.aircore.aplus.AplusAcDevice.authenticate",
                autospec=True,
                side_effect=fails_after_the_passcode,
            ),
            _bluetooth_refuses(),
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


def _keeps_passcode_back(accepts: bytes | None = None, seen: list | None = None):
    """A module that hands out nothing and opens a session only with this passcode."""

    def authenticate(device) -> None:
        if seen is not None:
            seen.append(device.passcode)
        if device.passcode is None:
            raise AcPasscodeError("silent")
        if device.passcode != accepts:
            raise AcError("no session")

    return authenticate


async def _passcode_menu(hass: HomeAssistant, accepts: bytes | None = None, seen=None):
    """Walk a newer module that keeps its passcode back up to the choice of where to get it."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    with patch(
        "custom_components.aircore.aplus.AplusAcDevice.authenticate",
        autospec=True,
        side_effect=_keeps_passcode_back(accepts, seen),
    ):
        return await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
        )


@pytest.fixture
def newer_module():
    """A newer module that keeps its passcode back, and no real HTTP session for the cloud.

    The cloud client is replaced wherever it is used; a session of Home Assistant would
    leave a thread behind that older test plugins take for a leak.
    """
    with (
        patch("custom_components.aircore.config_flow.async_get_clientsession"),
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=None),
        patch("custom_components.aircore.config_flow.probe_aplus", return_value=NEWER),
    ):
        yield


async def test_module_that_keeps_its_passcode_back(
    hass: HomeAssistant, mock_setup, newer_module
) -> None:
    """The passcode went to the vendor app: the flow offers the two other ways to it."""
    result = await _passcode_menu(hass)

    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "passcode"
    assert result["menu_options"] == ["passcode_typed", "aux_home"]


async def test_typed_passcode_adds_the_unit(hass: HomeAssistant, mock_setup, newer_module) -> None:
    seen: list = []
    result = await _passcode_menu(hass, b"Zx9Qw7Er5T", seen)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "passcode_typed"}
    )
    assert result["step_id"] == "passcode_typed"

    with patch(
        "custom_components.aircore.aplus.AplusAcDevice.authenticate",
        autospec=True,
        side_effect=_keeps_passcode_back(b"Zx9Qw7Er5T", seen),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PASSCODE: " Zx9Qw7Er5T "}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PASSCODE] == b"Zx9Qw7Er5T".hex()
    assert seen == [None, b"Zx9Qw7Er5T"]


async def test_passcode_typed_as_hex(hass: HomeAssistant, mock_setup, newer_module) -> None:
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "passcode_typed"}
    )
    with patch(
        "custom_components.aircore.aplus.AplusAcDevice.authenticate",
        autospec=True,
        side_effect=_keeps_passcode_back(bytes(range(10))),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PASSCODE: bytes(range(10)).hex()}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    ("typed", "error"),
    [
        ("Zx9Qw7Er5X", "typed_passcode_refused"),
        ("пароль", "invalid_passcode"),
        ("x" * 33, "invalid_passcode"),
    ],
)
async def test_typed_passcode_that_does_not_fit(
    hass: HomeAssistant, mock_setup, newer_module, typed: str, error: str
) -> None:
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "passcode_typed"}
    )
    with (
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=_keeps_passcode_back(b"Zx9Qw7Er5T"),
        ),
        _bluetooth_refuses(),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PASSCODE: typed}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "passcode_typed"
    assert result["errors"] == {"base": error}


CLOUD_LOGIN = {"email": "owner@example.com", "password": "secret", "country": "PE"}


@pytest.mark.parametrize(
    ("step", "empty"),
    [
        ("passcode_typed", {}),
        ("passcode_typed", {CONF_PASSCODE: "  "}),
        ("aux_home", {"country": "PE"}),
        ("aux_home", {"email": "", "password": "", "country": "PE"}),
    ],
)
async def test_empty_form_goes_back_to_the_choice(
    hass: HomeAssistant, mock_setup, newer_module, step, empty
) -> None:
    """A flow has no back button: submitting the form empty returns to the menu."""
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": step}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], empty)

    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "passcode"


async def test_sign_in_without_a_password(hass: HomeAssistant, mock_setup, newer_module) -> None:
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "aux_home"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"email": "owner@example.com", "country": "PE"}
    )

    assert result["step_id"] == "aux_home"
    assert result["errors"] == {"base": "invalid_auth"}


async def test_passcode_from_aux_home(hass: HomeAssistant, mock_setup, newer_module) -> None:
    """One sign-in for the passcode; the account itself goes nowhere."""
    hass.config.country = "PE"
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "aux_home"}
    )
    assert result["step_id"] == "aux_home"

    with (
        patch(
            "custom_components.aircore.config_flow.AuxHomeClient.secrets",
            return_value=UnitSecrets(b"Zx9Qw7Er5T"),
        ) as asked,
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=_keeps_passcode_back(b"Zx9Qw7Er5T"),
        ),
        patch(
            "custom_components.aircore.config_flow.AuxHomeClient.__init__", return_value=None
        ) as made,
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], CLOUD_LOGIN)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PASSCODE] == b"Zx9Qw7Er5T".hex()
    assert "owner@example.com" not in str(result["data"])
    assert "secret" not in str(result["data"])
    assert made.call_args.args[1] == "PER"
    assert asked.call_args.args == ("owner@example.com", "secret", MAC)


@pytest.mark.parametrize(
    ("failure", "error"),
    [
        (AuxHomeAuthError("refused"), "invalid_auth"),
        (AuxHomeLockedError("locked"), "account_locked"),
        (AuxHomeUnitMissing("missing"), "unit_not_on_account"),
        (AuxHomeNoPasscode("none"), "no_cloud_passcode"),
        (AuxHomeError("offline"), "cloud_unreachable"),
        (AuxHomeRefused(60500, "no permission"), "cloud_refused"),
    ],
)
async def test_aux_home_that_gives_no_passcode(
    hass: HomeAssistant, mock_setup, newer_module, failure, error
) -> None:
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "aux_home"}
    )
    with patch("custom_components.aircore.config_flow.AuxHomeClient.secrets", side_effect=failure):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], CLOUD_LOGIN)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "aux_home"
    assert result["errors"] == {"base": error}
    if error == "cloud_refused":
        assert result["description_placeholders"]["cloud_message"] == "no permission (code 60500)"


async def test_passcode_from_aux_home_the_module_refuses(
    hass: HomeAssistant, mock_setup, newer_module
) -> None:
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "aux_home"}
    )
    with (
        patch(
            "custom_components.aircore.config_flow.AuxHomeClient.secrets",
            return_value=UnitSecrets(b"0000000000"),
        ),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=_keeps_passcode_back(b"Zx9Qw7Er5T"),
        ),
        _bluetooth_refuses(),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], CLOUD_LOGIN)

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cloud_passcode_refused"}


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


async def test_tcl_unit_that_joins_is_left_alone(hass: HomeAssistant) -> None:
    """A unit of the Intelligent AC app is not decoded: the router finding it offers nothing."""
    with patch(
        "custom_components.aircore.config_flow.probe",
        return_value={"host": HOST, "mac": MAC, "devtype": 0x507A},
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


class Advert:
    """What Home Assistant hands over for a device it heard over Bluetooth."""

    def __init__(self, bound: bool = False, mac: str = MAC) -> None:
        status = 0x11 if bound else 0x01
        self.service_data = {
            "00002b61-0000-1000-8000-00805f9b34fb": bytes([0, 1, 0, 1, status])
            + bytes.fromhex(mac)
            + b"\x01"
        }
        self.address = "AA:BB:CC:DD:EE:FF"
        self.name = "AC-898A"


@pytest.fixture
def bluetooth(hass: HomeAssistant, monkeypatch):
    """The Bluetooth of Home Assistant, reduced to the two calls the flow makes."""
    heard: list = []
    module = types.ModuleType("homeassistant.components.bluetooth")
    module.async_discovered_service_info = lambda hass, connectable=True: heard
    module.async_ble_device_from_address = lambda hass, address, connectable=True: (
        object() if address == "AA:BB:CC:DD:EE:FF" else None
    )
    monkeypatch.setitem(sys.modules, "homeassistant.components.bluetooth", module)
    hass.config.components.add("bluetooth")
    return heard


WIFI = {CONF_NAME: NAME, "ssid": "Home WiFi", "wifi_password": "s3cret"}


async def _heard(hass: HomeAssistant, bound: bool = False):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_BLUETOOTH}, data=Advert(bound)
    )


async def _joined(hass: HomeAssistant, flow_id: str):
    """Let the search for the module on the network finish; the flow then moves on."""
    await hass.async_block_till_done()
    return await hass.config_entries.flow.async_configure(flow_id)


async def test_module_in_setup_mode_is_set_up_over_bluetooth(
    hass: HomeAssistant, mock_setup, bluetooth
) -> None:
    """Network over Bluetooth, passcode back, then the unit is found and added."""
    hass.config.country = "PE"
    result = await _heard(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "wifi"

    with (
        patch(
            "custom_components.aircore.config_flow.set_up", return_value=(MAC, b"Zx9Qw7Er5T")
        ) as sent,
        patch(
            "custom_components.aircore.config_flow.discover_aplus",
            side_effect=[[], [{"host": HOST, "mac": MAC, "port": APLUS_PORT}]],
        ),
        patch("custom_components.aircore.config_flow.JOIN_PAUSE", 0),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=_keeps_passcode_back(b"Zx9Qw7Er5T"),
        ),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], WIFI)
        assert result["type"] is FlowResultType.SHOW_PROGRESS
        result = await _joined(hass, result["flow_id"])

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_HOST: HOST,
        CONF_MAC: MAC,
        CONF_PORT: APLUS_PORT,
        CONF_NAME: NAME,
        CONF_PASSCODE: b"Zx9Qw7Er5T".hex(),
    }
    # The country of Home Assistant picks the cloud the module is told to use.
    assert sent.call_args.args[1:] == ("Home WiFi", "s3cret", "PE")


async def test_module_not_heard_on_the_network_is_asked_for_by_address(
    hass: HomeAssistant, mock_setup, bluetooth
) -> None:
    result = await _heard(hass)
    with (
        patch("custom_components.aircore.config_flow.set_up", return_value=(MAC, b"Zx9Qw7Er5T")),
        patch("custom_components.aircore.config_flow.discover_aplus", return_value=[]),
        patch("custom_components.aircore.config_flow.JOIN_TIMEOUT", 0),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], WIFI)
        result = await _joined(hass, result["flow_id"])
    assert result["step_id"] == "module_address"

    with patch(
        "custom_components.aircore.aplus.AplusAcDevice.authenticate",
        autospec=True,
        side_effect=_keeps_passcode_back(b"Zx9Qw7Er5T"),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: OTHER_HOST}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_HOST] == OTHER_HOST


async def test_passcode_from_bluetooth_the_module_refuses(
    hass: HomeAssistant, mock_setup, bluetooth
) -> None:
    result = await _heard(hass)
    with (
        patch("custom_components.aircore.config_flow.set_up", return_value=(MAC, b"0000000000")),
        patch(
            "custom_components.aircore.config_flow.discover_aplus",
            return_value=[{"host": HOST, "mac": MAC, "port": APLUS_PORT}],
        ),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=_keeps_passcode_back(b"Zx9Qw7Er5T"),
        ),
        _bluetooth_refuses(),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], WIFI)
        result = await _joined(hass, result["flow_id"])

    assert result["step_id"] == "module_address"
    assert result["errors"] == {"base": "bluetooth_passcode_refused"}


@pytest.mark.parametrize(
    ("failure", "error"),
    [
        (ValueError("too long"), "invalid_wifi"),
        (AcBluetoothNoPasscode("kept"), "bluetooth_no_passcode"),
        (AcBluetoothError("lost"), "bluetooth_failed"),
    ],
)
async def test_bluetooth_setup_that_fails(
    hass: HomeAssistant, mock_setup, bluetooth, failure, error
) -> None:
    result = await _heard(hass)
    with patch("custom_components.aircore.config_flow.set_up", side_effect=failure):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], WIFI)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "wifi"
    assert result["errors"] == {"base": error}


async def test_module_no_longer_heard(hass: HomeAssistant, mock_setup, bluetooth) -> None:
    result = await _heard(hass)
    flow = hass.config_entries.flow._progress[result["flow_id"]]
    flow._ble_address = "11:22:33:44:55:66"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], WIFI)

    assert result["errors"] == {"base": "bluetooth_unreachable"}


async def test_module_bound_to_the_app_is_left_to_the_network(
    hass: HomeAssistant, bluetooth
) -> None:
    result = await _heard(hass, bound=True)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "bound_to_app"


async def test_bluetooth_advert_of_another_kind(hass: HomeAssistant, bluetooth) -> None:
    advert = Advert()
    advert.service_data = {}
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_BLUETOOTH}, data=advert
    )

    assert result["reason"] == "not_supported"


async def test_module_in_setup_mode_is_offered_in_the_list(
    hass: HomeAssistant, mock_setup, bluetooth
) -> None:
    """Units not on WiFi yet sit in the list next to the ones on the network."""
    bluetooth.extend([Advert(), Advert(bound=True, mac="0011223344ff")])
    with patch("custom_components.aircore.config_flow.discover", return_value=[]):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
    options = result["data_schema"].schema[CONF_DEVICE].container
    assert f"ble:{MAC}" in options
    assert "ble:0011223344ff" not in options

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_DEVICE: f"ble:{MAC}", CONF_NAME: NAME}
    )

    assert result["step_id"] == "wifi"


async def test_list_speaks_the_language_of_home_assistant(
    hass: HomeAssistant, mock_setup, bluetooth
) -> None:
    """The words of the list come from the translations, not from the code."""
    hass.config.language = "ru"
    bluetooth.append(Advert())
    with patch("custom_components.aircore.config_flow.discover", return_value=[]):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
    options = result["data_schema"].schema[CONF_DEVICE].container
    assert options["manual"] == "Ввести адрес вручную"
    assert "Bluetooth: ещё не в Wi-Fi" in options[f"ble:{MAC}"]


async def _reconfigure(hass: HomeAssistant, entry, host: str):
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_RECONFIGURE, "entry_id": entry.entry_id},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: f" {host} "}
    )
    await hass.async_block_till_done()
    return result


async def test_address_changed_by_hand(hass: HomeAssistant, mock_setup, mock_config_entry) -> None:
    """A unit behind a router that nothing finds gets its new address from the form."""
    mock_config_entry.add_to_hass(hass)
    moved = {"host": OTHER_HOST, "mac": MAC, "devtype": 0x4E2A}

    with (
        patch("custom_components.aircore.config_flow.probe", return_value=moved) as probe,
        patch("custom_components.aircore.device.AcDevice.authenticate"),
    ):
        result = await _reconfigure(hass, mock_config_entry, OTHER_HOST)

    probe.assert_called_once_with(OTHER_HOST)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data[CONF_HOST] == OTHER_HOST


async def test_address_of_another_unit_is_refused(
    hass: HomeAssistant, mock_setup, mock_config_entry
) -> None:
    """Another unit answering at the address does not take over the entry."""
    mock_config_entry.add_to_hass(hass)
    other = {"host": OTHER_HOST, "mac": "a0b1c2d3e4f5", "devtype": 0x4E2A}

    with patch("custom_components.aircore.config_flow.probe", return_value=other):
        result = await _reconfigure(hass, mock_config_entry, OTHER_HOST)

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "another_unit"}
    assert mock_config_entry.data[CONF_HOST] == HOST


@pytest.mark.parametrize(
    ("reply", "fails", "error"),
    [
        (None, False, "cannot_connect"),
        ({"host": OTHER_HOST, "mac": MAC, "devtype": 0x4E2A}, True, "cannot_connect"),
    ],
)
async def test_address_that_does_not_work(
    hass: HomeAssistant, mock_setup, mock_config_entry, reply, fails, error
) -> None:
    mock_config_entry.add_to_hass(hass)

    with (
        patch("custom_components.aircore.config_flow.probe", return_value=reply),
        patch(
            "custom_components.aircore.device.AcDevice.authenticate",
            side_effect=AcError("no") if fails else None,
        ),
    ):
        result = await _reconfigure(hass, mock_config_entry, OTHER_HOST)

    assert result["errors"] == {"base": error}
    assert mock_config_entry.data[CONF_HOST] == HOST


async def test_address_of_a_newer_module_changed_by_hand(hass: HomeAssistant, mock_setup) -> None:
    """A newer module is checked with its stored passcode; across a router its MAC is unknown."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        title=NAME,
        unique_id=MAC,
        data={
            CONF_HOST: HOST,
            CONF_MAC: MAC,
            CONF_PORT: APLUS_PORT,
            CONF_NAME: NAME,
            CONF_PASSCODE: b"Zx9Qw7Er5T".hex(),
        },
    )
    entry.add_to_hass(hass)
    seen = []

    def authenticate(device):
        seen.append(device.passcode)
        raise AcError("silent")

    with (
        patch(
            "custom_components.aircore.config_flow.probe_aplus",
            return_value={"host": OTHER_HOST, "mac": None, "port": APLUS_PORT},
        ),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=authenticate,
        ),
    ):
        result = await _reconfigure(hass, entry, OTHER_HOST)

    assert seen == [b"Zx9Qw7Er5T"]
    assert result["errors"] == {"base": "no_session"}


MULTI_SPLIT = {"host": HOST, "mac": MAC, "devtype": 0x6245}


async def test_unit_of_an_experimental_type_found_on_the_network(
    hass: HomeAssistant, mock_setup
) -> None:
    """A multi-split is offered like any unit and keeps its own type in the entry."""
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[MULTI_SPLIT]),
        patch(
            "custom_components.aircore.device.AcDevice.authenticate", autospec=True
        ) as authenticate,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_DEVICE: MAC, CONF_NAME: NAME}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_DEVTYPE] == 0x6245
    assert authenticate.call_args.args[0].devtype == 0x6245


async def test_unit_of_an_experimental_type_entered_by_hand(
    hass: HomeAssistant, mock_setup
) -> None:
    with (
        patch("custom_components.aircore.config_flow.discover", return_value=[]),
        patch("custom_components.aircore.config_flow.probe", return_value=MULTI_SPLIT),
        patch("custom_components.aircore.config_flow.research") as research,
        patch(
            "custom_components.aircore.device.AcDevice.authenticate", autospec=True
        ) as authenticate,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME, CONF_HOST: HOST}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_HOST: HOST,
        CONF_MAC: MAC,
        CONF_PORT: 80,
        CONF_NAME: NAME,
        CONF_DEVTYPE: 0x6245,
    }
    assert authenticate.call_args.args[0].devtype == 0x6245
    research.assert_not_called()


async def test_unit_of_an_experimental_type_that_joins_the_network(
    hass: HomeAssistant, mock_setup
) -> None:
    with patch("custom_components.aircore.config_flow.probe", return_value=MULTI_SPLIT):
        result = await _asked_for_address(hass)
    assert result["step_id"] == "confirm"

    with patch(
        "custom_components.aircore.device.AcDevice.authenticate", autospec=True
    ) as authenticate:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME}
        )
        await hass.async_block_till_done()

    assert result["data"][CONF_DEVTYPE] == 0x6245
    assert authenticate.call_args.args[0].devtype == 0x6245


async def test_unit_of_an_experimental_type_found_by_the_search(
    hass: HomeAssistant, mock_setup
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_INTEGRATION_DISCOVERY},
        data={CONF_HOST: HOST, CONF_MAC: MAC, CONF_PORT: 80, CONF_DEVTYPE: 0xAC56},
    )
    with patch("custom_components.aircore.device.AcDevice.authenticate"):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NAME: NAME}
        )
        await hass.async_block_till_done()

    assert result["data"][CONF_DEVTYPE] == 0xAC56


async def test_address_of_a_unit_of_an_experimental_type_changed_by_hand(
    hass: HomeAssistant, mock_setup
) -> None:
    """The check of a new address speaks to the unit under its stored type."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=MAC,
        data={CONF_HOST: HOST, CONF_MAC: MAC, CONF_PORT: 80, CONF_NAME: NAME, CONF_DEVTYPE: 0x6245},
    )
    entry.add_to_hass(hass)

    with (
        patch(
            "custom_components.aircore.config_flow.probe",
            return_value={**MULTI_SPLIT, "host": OTHER_HOST},
        ),
        patch(
            "custom_components.aircore.device.AcDevice.authenticate", autospec=True
        ) as authenticate,
    ):
        result = await _reconfigure(hass, entry, OTHER_HOST)

    assert result["reason"] == "reconfigure_successful"
    assert authenticate.call_args.args[0].devtype == 0x6245


@pytest.mark.usefixtures("socket_enabled")
async def test_unknown_device_entered_by_hand_is_researched(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """A heat pump is not added, but what it answered ends up in the log for a report."""
    heat_pump = FakeAc(devtype=0xAAC3)
    try:
        with (
            patch("custom_components.aircore.config_flow.discover", return_value=[]),
            patch(
                "custom_components.aircore.config_flow.probe",
                return_value={"host": heat_pump.host, "mac": MAC, "devtype": 0xAAC3},
            ),
            patch(
                "custom_components.aircore.config_flow.research",
                partial(research, port=heat_pump.port, timeout=0.5),
            ),
            patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"),
            caplog.at_level(logging.WARNING, "custom_components.aircore"),
        ):
            result = await hass.config_entries.flow.async_init(
                DOMAIN, context={"source": config_entries.SOURCE_USER}
            )
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {CONF_NAME: NAME, CONF_HOST: heat_pump.host}
            )
    finally:
        heat_pump.close()

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "unsupported_device"}
    assert result["description_placeholders"] == {"devtype": "0xaac3"}
    lines = [r for r in caplog.records if r.getMessage().startswith("AirCore: device type")]
    assert len(lines) == 1
    assert lines[0].levelno == logging.WARNING
    assert "0xAAC3" in lines[0].getMessage()
    assert f"settings: {(bytes([len(STATE_SAMPLE) + 2, 0]) + STATE_SAMPLE).hex()}" in (
        lines[0].getMessage()
    )
    assert not hass.config_entries.async_entries(DOMAIN)


@pytest.mark.usefixtures("socket_enabled")
async def test_tcl_unit_entered_by_hand_is_researched(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """A unit of the Intelligent AC app is not added; its JSON state goes to the log."""
    tcl = FakeAc(devtype=0x507C)
    try:
        with (
            patch("custom_components.aircore.config_flow.discover", return_value=[]),
            patch(
                "custom_components.aircore.config_flow.probe",
                return_value={"host": tcl.host, "mac": MAC, "devtype": 0x507C},
            ),
            patch(
                "custom_components.aircore.config_flow.research",
                partial(research, port=tcl.port, timeout=0.5),
            ),
            patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"),
            caplog.at_level(logging.WARNING, "custom_components.aircore"),
        ):
            result = await hass.config_entries.flow.async_init(
                DOMAIN, context={"source": config_entries.SOURCE_USER}
            )
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], {CONF_NAME: NAME, CONF_HOST: tcl.host}
            )
    finally:
        tcl.close()

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "unsupported_device"}
    assert result["description_placeholders"] == {"devtype": "0x507c"}
    lines = [r for r in caplog.records if r.getMessage().startswith("AirCore: device type")]
    assert len(lines) == 1
    assert f"locked: no, state: {TCL_STATE.decode()} — " in lines[0].getMessage()
    assert not hass.config_entries.async_entries(DOMAIN)


def _bluetooth_sees(module, **kw):
    return bluetooth_sees(module, **kw)


@contextlib.contextmanager
def _bluetooth_refuses():
    """The module is in sight over Bluetooth and turns the passcode down there too."""
    with (
        _bluetooth_sees(FakeBleModule()),
        patch(
            "custom_components.aircore.config_flow.BleAcDevice.authenticate",
            side_effect=AcBluetoothPasscodeRefused("not the passcode the module keeps"),
        ),
    ):
        yield


async def test_passcode_refused_over_the_network_taken_over_bluetooth(
    hass: HomeAssistant, mock_setup, newer_module
) -> None:
    """The cloud passcode opens no TCP session; over Bluetooth the unit is added."""
    module = FakeBleModule()

    async def connect(*args, **kw):
        return module

    hass.config.country = "PE"
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "aux_home"}
    )
    with (
        patch(
            "custom_components.aircore.config_flow.AuxHomeClient.secrets",
            return_value=UnitSecrets(b"Zx9Qw7Er5T"),
        ),
        patch("custom_components.aircore.config_flow.AuxHomeClient.__init__", return_value=None),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=AcError("no session"),
        ),
        _bluetooth_sees(module),
        patch("bleak_retry_connector.establish_connection", side_effect=connect),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], CLOUD_LOGIN)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_TRANSPORT] == "ble"
    assert result["data"][CONF_HOST] == module.address
    assert result["data"][CONF_PASSCODE] == b"Zx9Qw7Er5T".hex()


async def _refused_over_the_network(hass: HomeAssistant, *bluetooth):
    """Sign in to AUX Home for a unit whose module turns the passcode down on the network."""
    hass.config.country = "PE"
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "aux_home"}
    )
    with (
        patch(
            "custom_components.aircore.config_flow.AuxHomeClient.secrets",
            return_value=UnitSecrets(b"Zx9Qw7Er5T"),
        ),
        patch("custom_components.aircore.config_flow.AuxHomeClient.__init__", return_value=None),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=AcError("no session"),
        ),
        contextlib.ExitStack() as stack,
    ):
        for context in bluetooth:
            stack.enter_context(context)
        return await hass.config_entries.flow.async_configure(result["flow_id"], CLOUD_LOGIN)


@pytest.mark.parametrize(
    "bluetooth",
    [
        pytest.param(dict(scanners=0), id="no adapter or proxy"),
        pytest.param(dict(set_up=False), id="no Bluetooth integration"),
    ],
)
async def test_refused_passcode_without_bluetooth_says_so(
    hass: HomeAssistant, mock_setup, newer_module, bluetooth
) -> None:
    """With no Bluetooth that connects, the form says what the road over it needs."""
    result = await _refused_over_the_network(hass, _bluetooth_sees(FakeBleModule(), **bluetooth))

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "passcode_refused_no_bluetooth"}


async def test_refused_passcode_with_the_module_out_of_reach_says_so(
    hass: HomeAssistant, mock_setup, newer_module
) -> None:
    """Bluetooth is there, the link to the module is not: it is too far, or busy."""
    module = FakeBleModule()

    async def connect(*args, **kw):
        raise TimeoutError("no answer")

    result = await _refused_over_the_network(
        hass,
        _bluetooth_sees(module),
        patch("bleak_retry_connector.establish_connection", side_effect=connect),
    )

    assert result["errors"] == {"base": "passcode_refused_bluetooth_unreached"}


async def test_refused_passcode_when_the_bluetooth_link_breaks(
    hass: HomeAssistant, mock_setup, newer_module
) -> None:
    """A link that broke on the way tells nothing about the passcode."""
    from custom_components.aircore.aplus import AcSessionLost

    result = await _refused_over_the_network(
        hass,
        _bluetooth_sees(FakeBleModule()),
        patch(
            "custom_components.aircore.config_flow.BleAcDevice.authenticate",
            side_effect=AcSessionLost("the link was lost"),
        ),
    )

    assert result["errors"] == {"base": "passcode_refused_bluetooth_unreached"}


async def test_unit_not_seen_over_bluetooth_is_reported_as_out_of_reach(
    hass: HomeAssistant, mock_setup, newer_module
) -> None:
    """Bluetooth is there and the module is not in sight of it."""
    hass.config.country = "PE"
    result = await _passcode_menu(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "aux_home"}
    )
    with (
        patch(
            "custom_components.aircore.config_flow.AuxHomeClient.secrets",
            return_value=UnitSecrets(b"Zx9Qw7Er5T"),
        ),
        patch("custom_components.aircore.config_flow.AuxHomeClient.__init__", return_value=None),
        patch(
            "custom_components.aircore.aplus.AplusAcDevice.authenticate",
            autospec=True,
            side_effect=AcError("no session"),
        ),
        _bluetooth_sees(None),
    ):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], CLOUD_LOGIN)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "aux_home"
    assert result["errors"] == {"base": "passcode_refused_bluetooth_unreached"}


def _bluetooth_entry():
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    return MockConfigEntry(
        domain=DOMAIN,
        title=NAME,
        unique_id=MAC,
        data={
            CONF_HOST: FakeBleModule().address,
            CONF_MAC: MAC,
            CONF_PORT: APLUS_PORT,
            CONF_NAME: NAME,
            CONF_PASSCODE: b"Zx9Qw7Er5T".hex(),
            CONF_TRANSPORT: "ble",
        },
    )


async def test_unit_over_bluetooth_keeps_its_address_when_found_on_the_network(
    hass: HomeAssistant, mock_setup
) -> None:
    """Its module still answers on the network, but the unit is reached over Bluetooth."""
    entry = _bluetooth_entry()
    entry.add_to_hass(hass)
    address = entry.data[CONF_HOST]

    result = await _found(hass, OTHER_HOST, APLUS_PORT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"

    result = await _asked_for_address(hass, OTHER_HOST)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"

    assert entry.data[CONF_HOST] == address


async def test_unit_over_bluetooth_has_no_address_to_reconfigure(
    hass: HomeAssistant, mock_setup
) -> None:
    entry = _bluetooth_entry()
    entry.add_to_hass(hass)
    address = entry.data[CONF_HOST]

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_RECONFIGURE, "entry_id": entry.entry_id},
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_bluetooth"
    assert entry.data[CONF_HOST] == address
