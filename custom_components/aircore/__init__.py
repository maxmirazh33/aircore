"""Integration for air conditioners with a Broadlink WiFi module."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

from homeassistant.config_entries import (
    SOURCE_INTEGRATION_DISCOVERY,
    ConfigEntry,
    ConfigEntryError,
    ConfigEntryNotReady,
)
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import discovery_flow

from .aplus import discover as discover_aplus
from .aplus import make_device
from .ble import NO_BLUETOOTH, BleAcDevice, look_up
from .capabilities import Capabilities
from .const import (
    CONF_COUNTED,
    CONF_DEBUG_PACKETS,
    CONF_DEVTYPE,
    CONF_EXTRA_SENSORS,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_PASSCODE,
    CONF_PORT,
    CONF_SCAN_INTERVAL_SENSOR,
    CONF_SCAN_INTERVAL_STATE,
    CONF_TIMEOUT,
    CONF_TRANSPORT,
    DEFAULT_DEBUG_PACKETS,
    DEFAULT_EXTRA_SENSORS,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL_SENSOR,
    DEFAULT_SCAN_INTERVAL_STATE,
    DEFAULT_TIMEOUT,
    DEVICE_TYPE,
    DOMAIN,
    EXPERIMENTAL_DEVICE_TYPES,
    TRANSPORT_BLE,
)
from .coordinator import AcCoordinator
from .device import AcDevice, discover

if TYPE_CHECKING:
    from bleak.backends.device import BLEDevice

_LOGGER = logging.getLogger(__name__)

# The units that hold debug logging on, and the level of the logger before the first.
DEBUG_HOLDERS = f"{DOMAIN}_debug_holders"
DEBUG_LEVEL_BEFORE = f"{DOMAIN}_debug_level_before"

SEARCH = f"{DOMAIN}_search"
# The units of an experimental type already named in the log during this run.
EXPERIMENTAL_LOGGED = f"{DOMAIN}_experimental_logged"

type AcConfigEntry = ConfigEntry[AcCoordinator]

PLATFORMS = [
    Platform.CLIMATE,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: AcConfigEntry) -> bool:
    """Set up the device and its entities."""
    passcode = bytes.fromhex(entry.data[CONF_PASSCODE]) if CONF_PASSCODE in entry.data else None
    device: AcDevice
    if entry.data.get(CONF_TRANSPORT) == TRANSPORT_BLE:
        # A unit behind a module that takes its control over Bluetooth: the module is
        # looked up by its MAC, which is its Bluetooth address as well.
        if passcode is None:
            raise ConfigEntryError(f"{entry.data[CONF_MAC]} is stored without a passcode")
        address = entry.data[CONF_HOST]
        seen = look_up(hass, address)
        if seen == NO_BLUETOOTH:
            # The adapters may come up after this entry: it is tried again later.
            raise ConfigEntryNotReady(f"{entry.data[CONF_MAC]} needs Bluetooth")
        if isinstance(seen, str):
            raise ConfigEntryNotReady(
                f"{entry.data[CONF_MAC]} is not seen over Bluetooth right now"
            )

        def lookup() -> BLEDevice | None:
            found = look_up(hass, address)
            return None if isinstance(found, str) else found

        device = BleAcDevice(
            seen,
            entry.data[CONF_MAC],
            passcode,
            entry.options.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
            lookup=lookup,
        )
    else:
        device = make_device(
            entry.data[CONF_HOST],
            entry.data[CONF_MAC],
            entry.data.get(CONF_PORT, DEFAULT_PORT),
            entry.options.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
            passcode,
            entry.data.get(CONF_DEVTYPE, DEVICE_TYPE),
            counted=entry.data.get(CONF_COUNTED, False),
        )
    _note_experimental(hass, entry, device.devtype)
    capabilities = Capabilities(hass, device.mac)
    await capabilities.async_load()

    coordinator = AcCoordinator(
        hass,
        device,
        entry.data.get(CONF_NAME, entry.title),
        entry.options.get(CONF_SCAN_INTERVAL_STATE, DEFAULT_SCAN_INTERVAL_STATE),
        entry.options.get(CONF_SCAN_INTERVAL_SENSOR, DEFAULT_SCAN_INTERVAL_SENSOR),
        entry.options.get(CONF_DEBUG_PACKETS, DEFAULT_DEBUG_PACKETS),
        capabilities,
    )

    @callback
    def keep_passcode() -> None:
        """Store the passcode a newer module handed out: it will not do so twice."""
        passcode = device.passcode
        if passcode is not None and passcode.hex() != entry.data.get(CONF_PASSCODE):
            hass.config_entries.async_update_entry(
                entry, data={**entry.data, CONF_PASSCODE: passcode.hex()}
            )

    try:
        await coordinator.async_config_entry_first_refresh()
    finally:
        # Even when the first reading failed: the passcode may have come before that.
        keep_passcode()
    entry.async_on_unload(coordinator.async_add_listener(keep_passcode))

    entry.runtime_data = coordinator
    _debug_logging(hass, entry.entry_id, entry.options.get(CONF_DEBUG_PACKETS, False))

    await hass.config_entries.async_forward_entry_setups(entry, _platforms(entry))
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    _look_for_others(hass, entry)
    return True


@callback
def _note_experimental(hass: HomeAssistant, entry: AcConfigEntry, devtype: int) -> None:
    """Ask once per run for a report on a unit whose type nobody has confirmed yet."""
    logged: set[str] = hass.data.setdefault(EXPERIMENTAL_LOGGED, set())
    if devtype not in EXPERIMENTAL_DEVICE_TYPES or entry.entry_id in logged:
        return
    logged.add(entry.entry_id)
    _LOGGER.info(
        "%s is an air conditioner of type 0x%04X, which AirCore supports experimentally: "
        "please report in an issue whether it works, with its brand and model",
        entry.title,
        devtype,
    )


@callback
def _look_for_others(hass: HomeAssistant, entry: AcConfigEntry) -> None:
    """Search the network once a unit is set up.

    A home with one air conditioner often has more. They are offered under
    «Discovered» instead of being added one walk through the dialog each, and a unit
    the router gave a new address gets it stored. Several units start together, so one
    search serves them all.
    """
    if SEARCH not in hass.data:
        hass.data[SEARCH] = True
        entry.async_create_background_task(hass, _search(hass), f"{DOMAIN} search")


async def _search(hass: HomeAssistant) -> None:
    """Hand every unit that answers to the configuration flow."""
    try:
        older, newer = await asyncio.gather(discover(), discover_aplus())
    except OSError as err:
        _LOGGER.debug("search for other units failed: %s", err)
        return
    finally:
        hass.data.pop(SEARCH, None)

    for found in older + newer:
        discovery_flow.async_create_flow(
            hass,
            DOMAIN,
            context={"source": SOURCE_INTEGRATION_DISCOVERY},
            data={
                CONF_HOST: found["host"],
                CONF_MAC: found["mac"],
                CONF_PORT: found.get("port", DEFAULT_PORT),
                CONF_DEVTYPE: found.get("devtype", DEVICE_TYPE),
            },
        )


async def async_unload_entry(hass: HomeAssistant, entry: AcConfigEntry) -> bool:
    """Tear the device down."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, _platforms(entry))
    if unloaded:
        entry.runtime_data.device.close()
        _debug_logging(hass, entry.entry_id, False)
    return unloaded


@callback
def _debug_logging(hass: HomeAssistant, entry_id: str, wanted: bool) -> None:
    """Debug logging of the integration while any unit has «Debug logging» on.

    It takes effect at once, with no configuration.yaml and no restart. When the last
    such unit lets go, the level the logger had before comes back, so a level set by
    Home Assistant's own «Enable debug logging» is left alone.
    """
    holders: set[str] = hass.data.setdefault(DEBUG_HOLDERS, set())
    logger = logging.getLogger(__package__)
    if wanted:
        if not holders:
            hass.data[DEBUG_LEVEL_BEFORE] = logger.level
        holders.add(entry_id)
        logger.setLevel(logging.DEBUG)
    elif entry_id in holders:
        holders.discard(entry_id)
        if not holders:
            logger.setLevel(hass.data.pop(DEBUG_LEVEL_BEFORE, logging.NOTSET))


async def async_remove_entry(hass: HomeAssistant, entry: AcConfigEntry) -> None:
    """Forget what the unit turned down along with the unit."""
    await Capabilities(hass, entry.data[CONF_MAC]).async_remove()


def _platforms(entry: AcConfigEntry) -> list[Platform]:
    """Platforms of this entry: extra sensors are optional."""
    if entry.options.get(CONF_EXTRA_SENSORS, DEFAULT_EXTRA_SENSORS):
        return list(PLATFORMS)
    return [Platform.CLIMATE]


async def _async_reload(hass: HomeAssistant, entry: AcConfigEntry) -> None:
    """Reload after options were changed."""
    hass.config_entries.async_schedule_reload(entry.entry_id)
