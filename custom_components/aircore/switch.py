"""Extra device features exposed as switches."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_NAME, POWER_LIMIT_MAX, POWER_LIMIT_MIN
from .coordinator import AcCoordinator
from .device import AcState
from .entity import AcFunctionEntity

# The unit serves one command at a time.
PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class AcSwitchDescription(SwitchEntityDescription):
    """Feature description and the state field driving it."""

    field: str
    value: Callable[[AcState], bool]


def _flag(field: str) -> Callable[[AcState], bool]:
    return lambda state: bool(getattr(state, field))


SWITCHES: tuple[AcSwitchDescription, ...] = (
    AcSwitchDescription(
        key="display",
        translation_key="display",
        field="display",
        value=lambda state: state.display,
    ),
    AcSwitchDescription(
        key="sleep",
        translation_key="sleep",
        field="sleep",
        value=lambda state: state.sleep,
    ),
    AcSwitchDescription(
        key="eco",
        translation_key="eco",
        field="eco",
        value=lambda state: state.eco,
    ),
    AcSwitchDescription(
        key="health",
        translation_key="health",
        field="health",
        value=lambda state: state.health,
    ),
    AcSwitchDescription(
        key="clean",
        translation_key="clean",
        field="clean",
        value=lambda state: state.clean,
    ),
    AcSwitchDescription(
        key="mildew",
        translation_key="mildew",
        field="mildew",
        value=lambda state: state.mildew,
    ),
    AcSwitchDescription(
        key="ifeel",
        translation_key="ifeel",
        field="ifeel",
        value=lambda state: state.ifeel,
    ),
    AcSwitchDescription(
        key="aux_heat",
        translation_key="aux_heat",
        field="aux_heat",
        value=lambda state: state.aux_heat,
    ),
    AcSwitchDescription(
        key="power_limit",
        translation_key="power_limit",
        field="power_limit",
        value=lambda state: state.power_limit,
    ),
    # Functions few models have: disabled until the owner of such a unit turns them on.
    *(
        AcSwitchDescription(
            key=key,
            translation_key=key,
            field=key,
            value=_flag(key),
            entity_registry_enabled_default=False,
        )
        for key in (
            "child_lock",
            "comfort_wind",
            "windless",
            "fresh_air",
            "presence",
            "air_quality_light",
        )
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    name = entry.data.get(CONF_NAME, entry.title)
    async_add_entities(
        AcSwitch(coordinator, entry.entry_id, name, description) for description in SWITCHES
    )


class AcSwitch(AcFunctionEntity, SwitchEntity):
    """A single device feature."""

    entity_description: AcSwitchDescription

    def __init__(
        self,
        coordinator: AcCoordinator,
        entry_id: str,
        name: str,
        description: AcSwitchDescription,
    ) -> None:
        super().__init__(coordinator, entry_id, name)
        self.entity_description = description
        self._function = description.field

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.device.mac}_{self.entity_description.key}"

    @property
    def is_on(self) -> bool:
        return self.entity_description.value(self.coordinator.state)

    async def async_turn_on(self, **kwargs: Any) -> None:
        changes: dict[str, bool | int] = {self.entity_description.field: True}
        if self.entity_description.key == "power_limit":
            # The unit forgets the number while the limit is off. Switching on at full
            # output restricts nothing until a number is picked.
            value = self.coordinator.state.power_limit_value
            if not POWER_LIMIT_MIN <= value <= POWER_LIMIT_MAX:
                changes["power_limit_value"] = POWER_LIMIT_MAX
        await self.coordinator.async_write(**changes)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_write(**{self.entity_description.field: False})
