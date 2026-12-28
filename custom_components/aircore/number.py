"""The limit of the compressor output."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_NAME, POWER_LIMIT_MAX, POWER_LIMIT_MIN
from .entity import AcFunctionEntity

# The unit serves one command at a time.
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    name = entry.data.get(CONF_NAME, entry.title)
    async_add_entities([AcPowerLimit(coordinator, entry.entry_id, name)])


class AcPowerLimit(AcFunctionEntity, NumberEntity):
    """How far the compressor may go, in percent of its full output.

    The unit keeps the number only while the limit is switched on, so there is nothing
    to show when it is off. Picking a number switches the limit on: a value that waits
    for a separate switch would be lost on the next poll.
    """

    _attr_translation_key = "power_limit"
    _function = "power_limit"
    _attr_native_min_value = POWER_LIMIT_MIN
    _attr_native_max_value = POWER_LIMIT_MAX
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.device.mac}_power_limit_value"

    @property
    def native_value(self) -> float | None:
        state = self.coordinator.state
        if not state.power_limit:
            return None
        return state.power_limit_value

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_write(power_limit=True, power_limit_value=int(value))
