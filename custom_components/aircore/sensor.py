"""Additional measurements of the air conditioner."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_NAME,
    MODE_NAMES,
    SWING_H_POSITIONS,
    SWING_POSITIONS,
    SWING_POSITIONS_INVERT,
)
from .coordinator import AcCoordinator
from .device import AcState, fan_mode_name
from .entity import AcEntity

# Readings come from the coordinator; entities do not poll on their own.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class AcSensorDescription(SensorEntityDescription):
    """Measurement description and how to obtain it."""

    value: Callable[[AcState], float | str | None]


SENSORS: tuple[AcSensorDescription, ...] = (
    AcSensorDescription(
        key="compressor_load",
        translation_key="compressor_load",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda state: state.compressor_load,
    ),
    AcSensorDescription(
        key="coil_temperature",
        translation_key="coil_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda state: state.coil_temperature,
    ),
    AcSensorDescription(
        key="outdoor_temperature",
        translation_key="outdoor_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda state: state.outdoor_temperature,
    ),
    AcSensorDescription(
        key="outdoor_coil_temperature",
        translation_key="outdoor_coil_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda state: state.outdoor_coil_temperature,
    ),
    AcSensorDescription(
        key="compressor_temperature",
        translation_key="compressor_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda state: state.compressor_temperature,
    ),
    AcSensorDescription(
        key="ambient_temperature",
        translation_key="ambient_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda state: state.ambient_temperature,
    ),
    AcSensorDescription(
        key="target_temperature",
        translation_key="target_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda state: state.target_temperature,
    ),
    AcSensorDescription(
        key="mode",
        translation_key="mode",
        device_class=SensorDeviceClass.ENUM,
        options=["off", *MODE_NAMES.values()],
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda state: MODE_NAMES.get(state.mode, "auto") if state.power else "off",
    ),
    AcSensorDescription(
        key="fan_speed",
        translation_key="fan_speed",
        device_class=SensorDeviceClass.ENUM,
        options=["auto", "mute", "low", "medium", "high", "turbo"],
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=fan_mode_name,
    ),
    AcSensorDescription(
        key="swing",
        translation_key="swing",
        device_class=SensorDeviceClass.ENUM,
        options=list(SWING_POSITIONS_INVERT),
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda state: SWING_POSITIONS.get(state.fixation_vertical, "auto"),
    ),
    AcSensorDescription(
        key="swing_horizontal",
        translation_key="swing_horizontal",
        device_class=SensorDeviceClass.ENUM,
        options=list(SWING_H_POSITIONS.values()),
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda state: SWING_H_POSITIONS.get(state.fixation_horizontal, "off"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    name = entry.data.get(CONF_NAME, entry.title)
    async_add_entities(
        AcSensor(coordinator, entry.entry_id, name, description) for description in SENSORS
    )


class AcSensor(AcEntity, SensorEntity):
    """A single device measurement."""

    entity_description: AcSensorDescription

    def __init__(
        self,
        coordinator: AcCoordinator,
        entry_id: str,
        name: str,
        description: AcSensorDescription,
    ) -> None:
        super().__init__(coordinator, entry_id, name)
        self.entity_description = description

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.device.mac}_{self.entity_description.key}"

    @property
    def native_value(self) -> float | str | None:
        return self.entity_description.value(self.coordinator.state)
