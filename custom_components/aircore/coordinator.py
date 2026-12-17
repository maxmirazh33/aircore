"""Polling the air conditioner and holding its state."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import update_coordinator
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .capabilities import Capabilities
from .const import DOMAIN
from .device import AcDevice, AcError, AcNoAnswerError, AcState

# Home Assistant older than 2026.12 has no class of its own for an unreachable device.
UpdateFailedUnreachable: type[UpdateFailed] = getattr(
    update_coordinator, "UpdateFailedUnreachable", UpdateFailed
)

_LOGGER = logging.getLogger(__name__)


class AcCoordinator(DataUpdateCoordinator[AcState]):
    """Keeps a single connection to the device and polls it on a schedule.

    Settings and sensor data come from different requests, so their intervals are
    independent: settings change rarely, while temperature and compressor activity
    are worth watching more often.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        device: AcDevice,
        name: str,
        state_interval: int,
        sensor_interval: int,
        debug_packets: bool,
        capabilities: Capabilities | None = None,
    ) -> None:
        self.device = device
        self.capabilities = capabilities or Capabilities(hass, device.mac)
        self.state = AcState()
        self.sensor_interval = sensor_interval
        self.debug_packets = debug_packets
        self.firmware_version: str | None = None
        self._ticks = 0

        base = min(state_interval, sensor_interval)
        self._state_every = max(1, round(state_interval / base))
        self._sensor_every = max(1, round(sensor_interval / base))

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {name}",
            update_interval=timedelta(seconds=base),
        )

    async def _async_update_data(self) -> AcState:
        try:
            return await self._poll()
        except AcNoAnswerError as err:
            # A unit that is switched off at the breaker is not a fault of the
            # integration: where Home Assistant can tell the two apart, this is
            # logged once at info level instead of as an error.
            raise UpdateFailedUnreachable(
                translation_domain=DOMAIN,
                translation_key="unreachable",
                translation_placeholders={"host": self.device.host},
            ) from err
        except AcError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="read_failed",
                translation_placeholders={"error": str(err)},
            ) from err

    async def _poll(self) -> AcState:
        self._ticks += 1
        first_run = self.state.raw_state is None

        if first_run or self._ticks % self._state_every == 0:
            raw_state = await self.device.read_state()
            self.device.parse_state(raw_state, self.state)
            self.capabilities.read(self.state)
            if self.debug_packets:
                _LOGGER.info("%s: settings %s", self.device.mac, raw_state.hex())

        if self._ticks % self._sensor_every == 0 or self.state.ambient_temperature is None:
            raw_sensor = await self.device.read_sensor()
            self.device.parse_sensor(raw_sensor, self.state)
            if self.debug_packets:
                _LOGGER.info("%s: sensor %s", self.device.mac, raw_sensor.hex())

        if first_run:
            await self._read_firmware_version()

        return self.state

    async def _read_firmware_version(self) -> None:
        """Ask for the firmware version once the unit has proved to be reachable.

        It is asked after the readings, so a unit that is off costs no extra wait, and
        failing to get it changes nothing: the device page just shows no version.
        """
        try:
            self.firmware_version = str(await self.device.read_firmware_version())
        except AcError as err:
            _LOGGER.debug("%s: firmware version not available: %s", self.device.mac, err)

    async def async_write(self, **changes: Any) -> None:
        """Change device settings.

        Edits are applied to the state before sending so the interface responds at once.
        If the device rejects the command, previous values are restored — otherwise the
        screen would show something the device does not have until the next poll.
        """
        previous = {key: getattr(self.state, key) for key in changes}
        for key, value in changes.items():
            setattr(self.state, key, value)

        try:
            await self.device.write_state(self.state)
        except AcError as err:
            for key, value in previous.items():
                setattr(self.state, key, value)
            self.async_update_listeners()
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_rejected",
                translation_placeholders={"error": str(err)},
            ) from err

        self.capabilities.wrote(changes, self.state)
        self.async_update_listeners()
        await self.async_request_refresh()
