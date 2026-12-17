"""The button that finds out which functions the unit has."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_NAME
from .entity import AcEntity

# The unit serves one command at a time.
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    name = entry.data.get(CONF_NAME, entry.title)
    async_add_entities([AcCheckFunctions(coordinator, entry.entry_id, name)])


class AcCheckFunctions(AcEntity, ButtonEntity):
    """Switch each function that fits the state on and back off, and keep what stays.

    The unit beeps at every command and runs the function for a few seconds, so the
    check runs only when asked. Power and mode stay as they are: a function of another
    mode is checked by pressing again in that mode.
    """

    _attr_translation_key = "check_functions"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.device.mac}_check_functions"

    @property
    def available(self) -> bool:
        """Unavailable while a check runs, which also shows that it runs."""
        return super().available and not self.coordinator.checking

    async def async_press(self) -> None:
        await self.coordinator.async_check_functions()
