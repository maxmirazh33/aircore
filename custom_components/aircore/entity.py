"""Shared entity behaviour: binding to the device."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, EXPERIMENTAL_DEVICE_TYPES
from .coordinator import AcCoordinator


class AcEntity(CoordinatorEntity[AcCoordinator]):
    """An entity belonging to a single air conditioner."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: AcCoordinator, entry_id: str, name: str) -> None:
        super().__init__(coordinator)
        self._entry_id = entry_id
        self._device_name = name

    @property
    def device_info(self) -> DeviceInfo:
        # Passed only when known: a version that was read on an earlier start then stays
        # on the device page instead of being wiped.
        mac = self.coordinator.device.mac
        version = self.coordinator.firmware_version
        devtype = self.coordinator.device.devtype
        model = "Air conditioner"
        if devtype in EXPERIMENTAL_DEVICE_TYPES:
            model = f"Air conditioner (type 0x{devtype:04X}, experimental)"
        if version is None:
            return DeviceInfo(
                identifiers={(DOMAIN, mac)},
                name=self._device_name,
                manufacturer="Broadlink",
                model=model,
                connections={("mac", mac)},
            )
        return DeviceInfo(
            identifiers={(DOMAIN, mac)},
            name=self._device_name,
            manufacturer="Broadlink",
            model=model,
            connections={("mac", mac)},
            sw_version=version,
        )

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success
