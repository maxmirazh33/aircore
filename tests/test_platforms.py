"""Entity checks on a fully set up integration."""

from dataclasses import replace
import logging
from unittest.mock import patch

from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN
from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.climate import (
    ATTR_CURRENT_TEMPERATURE,
    ATTR_FAN_MODE,
    ATTR_HVAC_MODE,
    ATTR_SWING_HORIZONTAL_MODE,
    ATTR_SWING_MODE,
    SERVICE_SET_FAN_MODE,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_SWING_HORIZONTAL_MODE,
    SERVICE_SET_SWING_MODE,
    SERVICE_SET_TEMPERATURE,
    ClimateEntity,
    HVACMode,
)
from homeassistant.components.climate import (
    DOMAIN as CLIMATE_DOMAIN,
)
from homeassistant.components.number import (
    ATTR_VALUE,
    SERVICE_SET_VALUE,
)
from homeassistant.components.number import (
    DOMAIN as NUMBER_DOMAIN,
)
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
import pytest

from custom_components.aircore.capabilities import Capabilities
from custom_components.aircore.climate import AcClimate
from custom_components.aircore.const import (
    CONF_DEBUG_PACKETS,
    CONF_DEVTYPE,
    CONF_EXTRA_SENSORS,
    CONF_FORGET_REFUSED,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_PORT,
    CONF_SCAN_INTERVAL_STATE,
    DOMAIN,
)
from custom_components.aircore.device import AcError, AcState

from .data import HOST, MAC, NAME, SENSOR_WORKING, STATE_SAMPLE

CLIMATE = "climate.air_conditioner"


@pytest.fixture
def mock_device():
    """A device that answers with captured packets and records writes.

    Written state is copied: the coordinator hands over one and the same object and
    refreshes it right after the write, so a stored reference would show the reading
    that followed instead of what was sent.
    """
    written: list[AcState] = []

    def remember(state: AcState) -> None:
        written.append(replace(state))

    with (
        patch("custom_components.aircore.device.AcDevice.authenticate"),
        patch("custom_components.aircore.device.AcDevice.read_state", return_value=STATE_SAMPLE),
        patch("custom_components.aircore.device.AcDevice.read_sensor", return_value=SENSOR_WORKING),
        patch(
            "custom_components.aircore.device.AcDevice.read_firmware_version", return_value=10012
        ),
        patch(
            "custom_components.aircore.device.AcDevice.write_state", side_effect=remember
        ) as write,
    ):
        write.written = written
        yield write


@pytest.fixture
async def setup_integration(hass: HomeAssistant, mock_config_entry, mock_device):
    """A configured device with all its entities."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_config_entry


async def test_entities_created(hass: HomeAssistant, setup_integration) -> None:
    """Every platform is set up: climate, sensors and switches."""
    assert setup_integration.state is ConfigEntryState.LOADED

    climate = hass.states.get(CLIMATE)
    assert climate is not None
    assert climate.state == HVACMode.COOL
    assert climate.attributes[ATTR_TEMPERATURE] == 24

    assert hass.states.get("sensor.air_conditioner_indoor_coil_temperature") is not None
    assert hass.states.get("binary_sensor.air_conditioner_compressor") is not None
    assert hass.states.get("switch.air_conditioner_display") is not None


async def test_circuit_readings_are_shown(hass: HomeAssistant, setup_integration) -> None:
    """The thermometers of the outdoor unit and its defrosting have entities of their own."""
    assert hass.states.get("sensor.air_conditioner_indoor_coil_temperature").state == "17.0"
    assert hass.states.get("sensor.air_conditioner_outdoor_temperature").state == "21.0"
    assert hass.states.get("sensor.air_conditioner_outdoor_coil_temperature").state == "21.0"
    assert hass.states.get("sensor.air_conditioner_compressor_temperature").state == "24.0"
    assert hass.states.get("binary_sensor.air_conditioner_defrost").state == STATE_OFF


async def test_climate_reports_readings(hass: HomeAssistant, setup_integration) -> None:
    """Readings from the sensor packet reach the climate entity."""
    climate = hass.states.get(CLIMATE)

    assert climate.attributes["current_temperature"] is not None
    assert climate.attributes["fan_mode"] == "mute"
    assert climate.attributes["swing_mode"] == "top"
    assert climate.attributes["swing_horizontal_mode"] == "off"


async def test_set_temperature(hass: HomeAssistant, setup_integration, mock_device) -> None:
    """A new target is sent to the device and shown at once."""
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_TEMPERATURE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_TEMPERATURE: 21.5},
        blocking=True,
    )

    assert mock_device.called
    assert mock_device.written[-1].target_temperature == 21.5


async def test_turn_off_and_on(hass: HomeAssistant, setup_integration, mock_device) -> None:
    """Power is switched through both the mode and the dedicated services."""
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_HVAC_MODE: HVACMode.OFF},
        blocking=True,
    )
    assert mock_device.written[-1].power is False

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_HVAC_MODE: HVACMode.HEAT},
        blocking=True,
    )
    state = mock_device.written[-1]
    assert state.power is True
    assert state.mode == 4


async def test_fan_modes_map_to_device_fields(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """Mute and turbo are separate flags rather than fan speeds."""
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_FAN_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_FAN_MODE: "turbo"},
        blocking=True,
    )
    state = mock_device.written[-1]
    assert state.turbo is True
    assert state.mute is False

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_FAN_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_FAN_MODE: "mute"},
        blocking=True,
    )
    state = mock_device.written[-1]
    assert state.mute is True
    assert state.turbo is False


async def test_swing_modes(hass: HomeAssistant, setup_integration, mock_device) -> None:
    """Louvre position and horizontal swing are sent separately."""
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_SWING_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_SWING_MODE: "bottom"},
        blocking=True,
    )
    assert mock_device.written[-1].fixation_vertical == 5

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_SWING_HORIZONTAL_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_SWING_HORIZONTAL_MODE: "swing"},
        blocking=True,
    )
    assert mock_device.written[-1].fixation_horizontal == 0


async def test_switch_toggles_feature(hass: HomeAssistant, setup_integration, mock_device) -> None:
    """A switch changes exactly its own field of the state."""
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: "switch.air_conditioner_display"},
        blocking=True,
    )
    assert mock_device.written[-1].display is False

    assert hass.states.get("switch.air_conditioner_sleep_mode") is not None
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "switch.air_conditioner_sleep_mode"},
        blocking=True,
    )
    assert mock_device.written[-1].sleep is True

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "switch.air_conditioner_economy_mode"},
        blocking=True,
    )
    assert mock_device.written[-1].eco is True


async def test_auxiliary_heat_is_written(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """The switch is there for every unit; outside heating it says why it cannot be on."""
    assert hass.states.get("switch.air_conditioner_auxiliary_heat").state == STATE_OFF
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            SWITCH_DOMAIN,
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: "switch.air_conditioner_auxiliary_heat"},
            blocking=True,
        )

    heating = bytearray(STATE_SAMPLE)
    heating[0x0F] = (heating[0x0F] & 0b00011111) | (4 << 5)
    with patch("custom_components.aircore.device.AcDevice.read_state", return_value=bytes(heating)):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_HVAC_MODE,
            {ATTR_ENTITY_ID: CLIMATE, ATTR_HVAC_MODE: HVACMode.HEAT},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert hass.states.get("switch.air_conditioner_auxiliary_heat").state == STATE_OFF

        await hass.services.async_call(
            SWITCH_DOMAIN,
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: "switch.air_conditioner_auxiliary_heat"},
            blocking=True,
        )

    assert mock_device.written[-1].aux_heat is True


async def test_power_limit_is_switched_on_at_full_output(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """The unit forgets the number while the limit is off, so the switch starts at 100."""
    assert hass.states.get("switch.air_conditioner_power_limit").state == STATE_OFF
    assert hass.states.get("number.air_conditioner_power_limit_level").state == STATE_UNKNOWN

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "switch.air_conditioner_power_limit"},
        blocking=True,
    )

    assert mock_device.written[-1].power_limit is True
    assert mock_device.written[-1].power_limit_value == 100


async def test_power_limit_level_switches_the_limit_on(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """Picking a number is a request to limit the output to it."""
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: "number.air_conditioner_power_limit_level", ATTR_VALUE: 45},
        blocking=True,
    )

    assert mock_device.written[-1].power_limit is True
    assert mock_device.written[-1].power_limit_value == 45


async def test_rejected_command_restores_previous_value(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """When the device refuses, the interface does not keep a value it never accepted."""
    before = hass.states.get(CLIMATE).attributes[ATTR_TEMPERATURE]
    mock_device.side_effect = AcError("refused")

    with pytest.raises(HomeAssistantError, match="did not take the command: refused"):
        await hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: CLIMATE, ATTR_TEMPERATURE: 30.0},
            blocking=True,
        )
    await hass.async_block_till_done()

    assert hass.states.get(CLIMATE).attributes[ATTR_TEMPERATURE] == before


async def test_compressor_reported(hass: HomeAssistant, setup_integration) -> None:
    """The compressor sensor follows the device, not the power flag alone."""
    compressor = hass.states.get("binary_sensor.air_conditioner_compressor")

    assert compressor.state in (STATE_ON, STATE_OFF)
    assert hass.states.get("sensor.air_conditioner_compressor_output").state != STATE_UNKNOWN


async def test_compressor_idle_while_the_device_is_off(
    hass: HomeAssistant, mock_config_entry, mock_device
) -> None:
    """A residual load byte on a powered-off device reads as an idle compressor."""
    packet = bytearray(SENSOR_WORKING)
    packet[0x18] = 40
    off = bytearray(STATE_SAMPLE)
    off[0x12] &= ~0x20

    mock_config_entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.aircore.device.AcDevice.read_state",
            return_value=bytes(off),
        ),
        patch(
            "custom_components.aircore.device.AcDevice.read_sensor",
            return_value=bytes(packet),
        ),
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get("binary_sensor.air_conditioner_compressor").state == STATE_OFF
    assert hass.states.get("sensor.air_conditioner_compressor_output").state == "0"


async def test_extra_sensors_can_be_disabled(
    hass: HomeAssistant, mock_config_entry, mock_device
) -> None:
    """With extra sensors off only the climate entity remains."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(mock_config_entry, options={CONF_EXTRA_SENSORS: False})
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get(CLIMATE) is not None
    assert hass.states.get("sensor.air_conditioner_indoor_coil_temperature") is None
    assert hass.states.get("switch.air_conditioner_display") is None
    assert hass.states.get("number.air_conditioner_power_limit_level") is None
    assert hass.states.get("binary_sensor.air_conditioner_defrost") is None


async def test_device_page_shows_the_firmware_version(
    hass: HomeAssistant, setup_integration
) -> None:
    """The version read from the module ends up where Home Assistant shows firmware."""
    from homeassistant.helpers import device_registry as dr

    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), setup_integration.entry_id)

    assert device.sw_version == "10012"


async def test_unload(hass: HomeAssistant, setup_integration) -> None:
    """The integration unloads without leaving entities behind."""
    assert await hass.config_entries.async_unload(setup_integration.entry_id)
    await hass.async_block_till_done()

    assert setup_integration.state is ConfigEntryState.NOT_LOADED
    assert hass.states.get(CLIMATE).state == STATE_UNAVAILABLE


async def test_setup_retries_when_device_is_silent(hass: HomeAssistant, mock_config_entry) -> None:
    """An unreachable device does not break setup: it is retried."""
    mock_config_entry.add_to_hass(hass)
    with (
        patch("custom_components.aircore.device.AcDevice.authenticate"),
        patch(
            "custom_components.aircore.device.AcDevice.read_state",
            side_effect=AcError("no answer"),
        ),
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_diagnostics_hide_addresses(hass: HomeAssistant, setup_integration) -> None:
    """A report carries the packets but not the address or MAC of the device."""
    from custom_components.aircore.diagnostics import async_get_config_entry_diagnostics

    report = await async_get_config_entry_diagnostics(hass, setup_integration)

    assert report["raw"]["state"] is not None
    assert report["firmware_version"] == "10012"
    assert report["state"]["target_temperature"] == 24
    assert report["entry"]["host"] == "**REDACTED**"
    assert report["entry"]["mac"] == "**REDACTED**"
    assert report["device_type"] == "0x4E2A"
    assert report["experimental"] is False


async def test_entry_without_a_type_is_a_usual_unit(
    hass: HomeAssistant, setup_integration, caplog: pytest.LogCaptureFixture
) -> None:
    """Every entry made before the type was stored speaks as 0x4E2A and looks as before."""
    assert CONF_DEVTYPE not in setup_integration.data
    assert setup_integration.runtime_data.device.devtype == 0x4E2A

    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), setup_integration.entry_id)
    assert device.model == "Air conditioner"
    assert "experimentally" not in caplog.text


async def test_unit_of_an_experimental_type(
    hass: HomeAssistant, mock_device, caplog: pytest.LogCaptureFixture
) -> None:
    """The type shows on the device page and in diagnostics; the log asks for a report once."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.aircore.diagnostics import async_get_config_entry_diagnostics

    entry = MockConfigEntry(
        domain=DOMAIN,
        title=NAME,
        unique_id=MAC,
        data={
            CONF_HOST: HOST,
            CONF_MAC: MAC,
            CONF_PORT: 80,
            CONF_NAME: NAME,
            CONF_DEVTYPE: 0x6245,
        },
    )
    entry.add_to_hass(hass)
    with caplog.at_level(logging.INFO, "custom_components.aircore"):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.device.devtype == 0x6245
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.model == "Air conditioner (type 0x6245, experimental)"

    asked = [r for r in caplog.records if "experimentally" in r.getMessage()]
    assert len(asked) == 1
    assert asked[0].levelno == logging.INFO
    assert "0x6245" in asked[0].getMessage()

    report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["device_type"] == "0x6245"
    assert report["experimental"] is True
    assert report["entry"][CONF_DEVTYPE] == 0x6245


async def test_dedicated_power_services(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """The unit is switched on and off without touching its mode."""
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: CLIMATE},
        blocking=True,
    )
    assert mock_device.written[-1].power is False

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: CLIMATE},
        blocking=True,
    )
    written = mock_device.written[-1]
    assert written.power is True
    assert written.mode == 1


async def test_changed_options_reload_the_entry(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """New options are applied without restarting Home Assistant."""
    hass.config_entries.async_update_entry(
        setup_integration, options={CONF_SCAN_INTERVAL_STATE: 60, CONF_DEBUG_PACKETS: True}
    )
    await hass.async_block_till_done()

    assert setup_integration.state is ConfigEntryState.LOADED
    assert setup_integration.runtime_data.debug_packets is True


async def test_debug_logging_follows_the_option(
    hass: HomeAssistant, setup_integration, mock_device, caplog
) -> None:
    """The option alone switches debug logging of the integration, raw frames included."""
    logger = logging.getLogger("custom_components.aircore")
    before = logger.level

    hass.config_entries.async_update_entry(setup_integration, options={CONF_DEBUG_PACKETS: True})
    await hass.async_block_till_done()
    assert logger.level == logging.DEBUG

    with caplog.at_level(logging.DEBUG, logger="custom_components.aircore"):
        await setup_integration.runtime_data.async_refresh()
    assert STATE_SAMPLE.hex() in caplog.text
    assert SENSOR_WORKING.hex() in caplog.text

    hass.config_entries.async_update_entry(setup_integration, options={CONF_DEBUG_PACKETS: False})
    await hass.async_block_till_done()
    assert logger.level == before


async def test_unloading_gives_the_level_back(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    logger = logging.getLogger("custom_components.aircore")
    logger.setLevel(logging.WARNING)
    hass.config_entries.async_update_entry(setup_integration, options={CONF_DEBUG_PACKETS: True})
    await hass.async_block_till_done()
    assert logger.level == logging.DEBUG

    await hass.config_entries.async_unload(setup_integration.entry_id)
    assert logger.level == logging.WARNING
    logger.setLevel(logging.NOTSET)


async def test_temperature_and_mode_arrive_together(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """A single call may carry the mode alongside the temperature.

    Automations switch a unit on exactly this way — set the target and the mode in one
    service call. Ignoring the mode left the unit off while it beeped, having accepted
    the packet.
    """
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_HVAC_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_HVAC_MODE: HVACMode.OFF},
        blocking=True,
    )

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_TEMPERATURE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_TEMPERATURE: 22.0, ATTR_HVAC_MODE: HVACMode.COOL},
        blocking=True,
    )

    written = mock_device.written[-1]
    assert written.power is True
    assert written.mode == 1
    assert written.target_temperature == 22.0


async def test_mode_off_in_a_temperature_call_switches_off(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """The same call with an off mode switches the unit off rather than just retargeting."""
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_TEMPERATURE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_TEMPERATURE: 22.0, ATTR_HVAC_MODE: HVACMode.OFF},
        blocking=True,
    )

    assert mock_device.written[-1].power is False


async def test_swing_positions_match_the_device(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """Swinging is what the device reports as zero, not as six.

    Asking for six makes the unit answer zero, and an unknown value used to be shown as
    «auto» — so a swinging louvre was displayed as a fixed automatic position.
    """
    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_SWING_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_SWING_MODE: "swing"},
        blocking=True,
    )
    assert mock_device.written[-1].fixation_vertical == 0

    await hass.services.async_call(
        CLIMATE_DOMAIN,
        SERVICE_SET_SWING_MODE,
        {ATTR_ENTITY_ID: CLIMATE, ATTR_SWING_MODE: "auto"},
        blocking=True,
    )
    assert mock_device.written[-1].fixation_vertical == 7


def test_temperature_properties_carry_the_names_of_the_running_version() -> None:
    """The entity defines the temperature names its Home Assistant expects, and only them.

    2026.11 renamed them with a native_ prefix and warns about every old name it finds
    on the class; before that the new names mean nothing. Defining both would keep the
    warning, defining the wrong set would leave the entity without temperatures.
    """
    native = hasattr(ClimateEntity, "native_target_temperature")
    own = vars(AcClimate)

    for name in ("current_temperature", "target_temperature", "_attr_temperature_unit"):
        new_name = name.replace("temperature_unit", "native_temperature_unit")
        if not new_name.startswith("_attr_"):
            new_name = f"native_{name}"
        assert (new_name in own) is native
        assert (name in own) is not native


async def test_temperatures_reach_the_state(hass: HomeAssistant, setup_integration) -> None:
    """Whichever names are in use, both temperatures are published in Celsius."""
    state = hass.states.get(CLIMATE)

    assert state.attributes[ATTR_TEMPERATURE] == 24.0
    assert state.attributes[ATTR_CURRENT_TEMPERATURE] is not None


async def test_a_refused_function_is_offered_again_from_the_options(
    hass: HomeAssistant, mock_config_entry, mock_device
) -> None:
    """A function the unit turned down is unavailable until the options forget it."""
    await Capabilities(hass, MAC)._store.async_save({"refused": {"power_limit": True}})
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("switch.air_conditioner_power_limit").state == STATE_UNAVAILABLE
    assert hass.states.get("number.air_conditioner_power_limit_level").state == STATE_UNAVAILABLE
    assert hass.states.get("switch.air_conditioner_display").state != STATE_UNAVAILABLE

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result["description_placeholders"] == {"refused": "Power limit"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_FORGET_REFUSED: True}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert CONF_FORGET_REFUSED not in mock_config_entry.options
    assert hass.states.get("switch.air_conditioner_power_limit").state == STATE_OFF


async def test_the_check_button_marks_what_the_unit_dropped(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """The captured unit answers every reading the same, so it keeps nothing switched on."""
    with patch("custom_components.aircore.coordinator.CHECK_PAUSE", 0):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            SERVICE_PRESS,
            {ATTR_ENTITY_ID: "button.air_conditioner_check_functions"},
            blocking=True,
        )
        await hass.async_block_till_done()

    assert hass.states.get("switch.air_conditioner_child_lock").state == STATE_UNAVAILABLE
    assert hass.states.get("switch.air_conditioner_power_limit").state == STATE_UNAVAILABLE
    # Already on in the captured settings: the unit has it, nothing to switch.
    assert hass.states.get("switch.air_conditioner_display").state == STATE_ON


async def test_notifications_name_the_unit_as_the_device_page_does(
    hass: HomeAssistant, setup_integration, mock_device
) -> None:
    """The name given on the device page, with the area, found within the entry."""
    devices = dr.async_get(hass)
    (device,) = dr.async_entries_for_config_entry(devices, setup_integration.entry_id)
    area = ar.async_get(hass).async_create("Nursery")
    devices.async_update_device(device.id, name_by_user="Wall unit", area_id=area.id)

    with patch("custom_components.aircore.coordinator.CHECK_PAUSE", 0):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            SERVICE_PRESS,
            {ATTR_ENTITY_ID: "button.air_conditioner_check_functions"},
            blocking=True,
        )
        await hass.async_block_till_done()

    notifications = hass.data["persistent_notification"]
    assert any("Wall unit (Nursery)" in n["message"] for n in notifications.values())
