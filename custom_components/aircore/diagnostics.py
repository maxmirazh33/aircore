"""Diagnostics for bug reports."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_HOST, CONF_MAC, CONF_PASSCODE, EXPERIMENTAL_DEVICE_TYPES

TO_REDACT = {CONF_HOST, CONF_MAC, CONF_PASSCODE, "unique_id"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Collect device state and raw packets.

    Raw packets are the most valuable part of a report: they show what the device
    actually sent, without guesswork about how the integration interpreted it.
    """
    coordinator = entry.runtime_data
    state = coordinator.state
    device = coordinator.device
    # A newer module never sees the Broadlink type, so it has none to show.
    broadlink = device.transport == "broadlink"

    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "options": dict(entry.options),
        "firmware_version": coordinator.firmware_version,
        "transport": device.transport,
        "device_type": f"0x{device.devtype:04X}" if broadlink else None,
        "experimental": broadlink and device.devtype in EXPERIMENTAL_DEVICE_TYPES,
        "functions": {
            "has": sorted(coordinator.capabilities.confirmed),
            "lacks": sorted(coordinator.capabilities.refused),
        },
        "state": {
            "power": state.power,
            "mode": state.mode,
            "target_temperature": state.target_temperature,
            "fan_speed": state.fan_speed,
            "mute": state.mute,
            "turbo": state.turbo,
            "sleep": state.sleep,
            "ifeel": state.ifeel,
            "display": state.display,
            "mildew": state.mildew,
            "health": state.health,
            "clean": state.clean,
            "eco": state.eco,
            "aux_heat": state.aux_heat,
            "power_limit": state.power_limit,
            "power_limit_value": state.power_limit_value,
            "child_lock": state.child_lock,
            "comfort_wind": state.comfort_wind,
            "windless": state.windless,
            "fresh_air": state.fresh_air,
            "presence": state.presence,
            "air_quality_light": state.air_quality_light,
            "fixation_vertical": state.fixation_vertical,
            "fixation_horizontal": state.fixation_horizontal,
            "ambient_temperature": state.ambient_temperature,
            "compressor": state.compressor,
            "compressor_load": state.compressor_load,
            "coil_temperature": state.coil_temperature,
            "outdoor_temperature": state.outdoor_temperature,
            "outdoor_coil_temperature": state.outdoor_coil_temperature,
            "compressor_temperature": state.compressor_temperature,
            "defrost": state.defrost,
        },
        "raw": {
            "state": state.raw_state.hex() if state.raw_state else None,
            "sensor": state.raw_sensor.hex() if state.raw_sensor else None,
        },
    }
