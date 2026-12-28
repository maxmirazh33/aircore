"""Polling the air conditioner and holding its state."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import timedelta
import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import update_coordinator
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .capabilities import RULES, Capabilities, obstacle, usable_now
from .const import DOMAIN, MODE_NAMES, POWER_LIMIT_MAX
from .device import AcDevice, AcError, AcNoAnswerError, AcState

# Home Assistant older than 2026.12 has no class of its own for an unreachable device.
UpdateFailedUnreachable: type[UpdateFailed] = getattr(
    update_coordinator, "UpdateFailedUnreachable", UpdateFailed
)

_LOGGER = logging.getLogger(__name__)

# Seconds between switching a function on and each of the two readings that follow.
CHECK_PAUSE = 4.0
# Switched on and back off by «Check functions»: every function with a switch but
# self-clean, which would start a cycle that freezes the indoor coil.
CHECKED = tuple(field for field in RULES if field != "clean")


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
        self.unit_name = name
        self.capabilities = capabilities or Capabilities(hass, device.mac)
        self.state = AcState()
        self.sensor_interval = sensor_interval
        self.debug_packets = debug_packets
        self.firmware_version: str | None = None
        self._ticks = 0
        self.checking = False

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
            if _LOGGER.isEnabledFor(logging.DEBUG):
                _LOGGER.debug("%s: settings %s", self.device.mac, raw_state.hex())

        if self._ticks % self._sensor_every == 0 or self.state.ambient_temperature is None:
            raw_sensor = await self.device.read_sensor()
            self.device.parse_sensor(raw_sensor, self.state)
            if _LOGGER.isEnabledFor(logging.DEBUG):
                _LOGGER.debug("%s: sensor %s", self.device.mac, raw_sensor.hex())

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

    async def async_check_functions(self) -> dict[str, list[str]]:
        """Switch each function that fits the state on and back off, and see what stays.

        Power and mode are left alone, so a function of another mode stays unchecked.
        A function that is on already is one the unit has. A notification tells that the
        check runs and then what it found.
        """
        outcome: dict[str, list[str]] = {"has": [], "lacks": [], "unchecked": []}
        if self.checking:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="check_running")
        self.checking = True
        self.async_update_listeners()
        await self._notify("check", "check_started")
        try:
            for field in CHECKED:
                state = self.state
                if getattr(state, field):
                    self.capabilities.checked(field, kept=True)
                    outcome["has"].append(field)
                    continue
                if not usable_now(field, state):
                    outcome["unchecked"].append(field)
                    continue
                kept = await self._check(field, state)
                if kept is None:
                    outcome["unchecked"].append(field)
                    continue
                self.capabilities.checked(field, kept)
                outcome["has" if kept else "lacks"].append(field)
        except AcError as err:
            await self._notify("check", "check_failed", error=str(err))
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_rejected",
                translation_placeholders={"error": str(err)},
            ) from err
        finally:
            self.checking = False
            self.async_update_listeners()
        _LOGGER.info(
            "%s: the unit has %s, lacks %s; not checked in this state: %s",
            self.device.mac,
            ", ".join(outcome["has"]) or "—",
            ", ".join(outcome["lacks"]) or "—",
            ", ".join(outcome["unchecked"]) or "—",
        )
        await self._notify(
            "check",
            "check_finished",
            has=await self._names(outcome["has"]),
            lacks=await self._names(outcome["lacks"]),
            unchecked=await self._names(outcome["unchecked"]),
        )
        await self.async_request_refresh()
        return outcome

    async def _check(self, field: str, state: AcState) -> bool | None:
        """Whether the unit keeps the function on; None when it changed state meanwhile."""
        changes: dict[str, Any] = {field: True}
        if field == "power_limit":
            # Full output: on, the limit restricts nothing.
            changes["power_limit_value"] = POWER_LIMIT_MAX
        await self.device.write_state(replace(state, **changes))
        kept, reading = await self._read_back([field], state)
        # Back to how it was, keeping whatever else changed meanwhile.
        restore: dict[str, Any] = {field: False}
        if field == "power_limit":
            restore["power_limit_value"] = state.power_limit_value
        await self.device.write_state(replace(reading, **restore))
        self.device.parse_state(await self.device.read_state(), self.state)
        return kept[field]

    async def _read_back(
        self, fields: list[str], state: AcState
    ) -> tuple[dict[str, bool | None], AcState]:
        """Read the unit twice, a few seconds apart, and see which functions stayed on.

        None for all of them when power or mode changed meanwhile: that proves nothing.
        """
        kept: dict[str, bool | None] = dict.fromkeys(fields, True)
        reading = state
        for _ in range(2):
            await asyncio.sleep(CHECK_PAUSE)
            reading = self.device.parse_state(await self.device.read_state(), AcState())
            if reading.power != state.power or reading.mode != state.mode:
                return dict.fromkeys(fields, None), reading
            for field in fields:
                kept[field] = bool(kept[field]) and bool(getattr(reading, field))
        return kept, reading

    async def _verify(self, fields: list[str], state: AcState) -> None:
        """After a function was switched on, see whether the unit kept it."""
        try:
            kept, _ = await self._read_back(fields, state)
        except AcError as err:
            _LOGGER.debug("%s: could not read the unit back: %s", self.device.mac, err)
            return
        lacking = [
            field
            for field, stayed in kept.items()
            if stayed is not None and self.capabilities.checked(field, stayed)
        ]
        for field in lacking:
            _LOGGER.warning(
                "AirCore: the unit %s did not take %s, so it has no such function; "
                "its control is no longer offered",
                self.device.mac,
                field,
            )
            await self._notify(field, "function_refused", function=await self._names([field]))
        await self.async_request_refresh()

    async def _refuse_out_of_place(self, changes: dict[str, Any]) -> None:
        """Say why a function cannot be switched on in the state the unit is in.

        The unit would drop it at once; the switch stays, and the reason is shown.
        """
        after = replace(self.state, **changes)
        for field, value in changes.items():
            if field not in RULES or not value or getattr(self.state, field):
                continue
            found = obstacle(field, after)
            if found is None:
                continue
            placeholders = {"function": await self._names([field])}
            if found.reason == "needs_mode":
                placeholders["modes"] = await self._modes(found.modes)
            if found.reason in ("not_with", "needs_other"):
                placeholders["other"] = await self._names([found.other])
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key=found.reason,
                translation_placeholders=placeholders,
            )

    async def _modes(self, modes: tuple[int, ...]) -> str:
        """The modes as the climate card names them, in the language of the user."""
        texts = await async_get_translations(
            self.hass, self.hass.config.language, "entity_component", ["climate"]
        )
        return ", ".join(
            texts.get(
                f"component.climate.entity_component._.state.{MODE_NAMES[mode]}", MODE_NAMES[mode]
            )
            for mode in modes
        )

    async def _notify(self, topic: str, key: str, **placeholders: str) -> None:
        """A notification in the language of the user, one per unit and topic."""
        texts = await async_get_translations(
            self.hass, self.hass.config.language, "exceptions", [DOMAIN]
        )
        template = texts.get(f"component.{DOMAIN}.exceptions.{key}.message", key)
        message = template.format(name=self._label(), **placeholders)
        persistent_notification.async_create(
            self.hass,
            message,
            title="AirCore",
            notification_id=f"{DOMAIN}_{self.device.mac}_{topic}",
        )

    def _label(self) -> str:
        """The name of the unit with its area, as the device page shows them."""
        # The device of the entry: identifiers are unique only within an entry, and a
        # lookup by identifier alone stops working in Home Assistant 2027.8.
        devices = (
            dr.async_entries_for_config_entry(dr.async_get(self.hass), self.config_entry.entry_id)
            if self.config_entry is not None
            else []
        )
        device = next(
            (d for d in devices if (DOMAIN, self.device.mac) in d.identifiers),
            None,
        )
        name = (device.name_by_user or device.name) if device else None
        name = name or self.unit_name
        area_id = device.area_id if device else None
        area = ar.async_get(self.hass).async_get_area(area_id) if area_id else None
        if area is not None and area.name.lower() not in name.lower():
            return f"{name} ({area.name})"
        return name

    async def _names(self, fields: list[str]) -> str:
        """The functions as their switches are named, in the language of the user."""
        texts = await async_get_translations(
            self.hass, self.hass.config.language, "entity", [DOMAIN]
        )
        return (
            ", ".join(
                texts.get(f"component.{DOMAIN}.entity.switch.{field}.name", field)
                for field in fields
            )
            or "—"
        )

    async def async_write(self, **changes: Any) -> None:
        """Change device settings.

        Edits are applied to the state before sending so the interface responds at once.
        If the device rejects the command, previous values are restored — otherwise the
        screen would show something the device does not have until the next poll.
        """
        await self._refuse_out_of_place(changes)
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

        self.async_update_listeners()
        switched_on = [
            field
            for field, value in changes.items()
            if field in RULES and value and usable_now(field, self.state)
        ]
        if switched_on:
            # Read back in the background: the command itself is done.
            self.hass.async_create_background_task(
                self._verify(switched_on, replace(self.state)),
                f"{DOMAIN} read back {self.device.mac}",
            )
        else:
            await self.async_request_refresh()
