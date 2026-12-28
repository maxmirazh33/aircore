"""Functions offered by the state of the unit, and functions the unit turned down."""

from dataclasses import replace
import logging
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest

from custom_components.aircore.capabilities import (
    RULES,
    Capabilities,
    usable_now,
)
from custom_components.aircore.const import MODE_AUTO, MODE_COOL, MODE_DRY, MODE_FAN, MODE_HEAT
from custom_components.aircore.coordinator import AcCoordinator
from custom_components.aircore.device import AcState

MAC = "aa:bb:cc:dd:ee:ff"


def _state(**changes) -> AcState:
    return replace(AcState(), **{"power": True, "mode": MODE_COOL, **changes})


@pytest.mark.parametrize(
    ("field", "allowed", "refused"),
    [
        (
            "eco",
            [_state()],
            [_state(mode=MODE_HEAT), _state(power_limit=True), _state(power=False)],
        ),
        ("aux_heat", [_state(mode=MODE_HEAT)], [_state(), _state(mode=MODE_AUTO)]),
        (
            "sleep",
            [_state(), _state(mode=MODE_DRY), _state(mode=MODE_HEAT)],
            [_state(mode=MODE_FAN), _state(mode=MODE_AUTO), _state(power=False)],
        ),
        ("power_limit", [_state(), _state(mode=MODE_FAN)], [_state(eco=True), _state(power=False)]),
        ("clean", [_state(power=False)], [_state()]),
        ("mildew", [_state(power=False, mode=MODE_HEAT), _state()], []),
        ("comfort_wind", [_state(), _state(mode=MODE_FAN)], [_state(mode=MODE_HEAT)]),
        ("windless", [_state()], [_state(mode=MODE_DRY), _state(power=False)]),
        ("child_lock", [_state()], [_state(power=False)]),
        ("display", [_state(child_lock=False)], [_state(child_lock=True)]),
        (
            "air_quality_light",
            [_state(fresh_air=True), _state(power=False, fresh_air=True)],
            [_state(), _state(power=False)],
        ),
        ("fresh_air", [_state(), _state(power=False)], [_state(power=False, clean=True)]),
        ("health", [_state(mode=MODE_FAN)], [_state(power=False)]),
        ("display", [_state(), _state(power=False)], []),
        ("ifeel", [_state()], [_state(power=False)]),
    ],
)
def test_functions_follow_the_state(field, allowed, refused) -> None:
    for state in allowed:
        assert usable_now(field, state), state
    for state in refused:
        assert not usable_now(field, state), state


def test_a_field_without_a_rule_is_always_usable() -> None:
    assert usable_now("fan_speed", _state(power=False))


async def test_a_function_that_is_on_is_always_offered(hass: HomeAssistant) -> None:
    capabilities = Capabilities(hass, MAC)
    capabilities.checked("clean", kept=False)
    assert not capabilities.offered("clean", _state())
    assert capabilities.offered("clean", _state(clean=True))
    # Out of place, a function stays shown: switching it on says why it cannot be.
    assert capabilities.offered("eco", _state(mode=MODE_HEAT))


async def test_the_unit_takes_the_mark_back(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """A function set from the remote proves the unit has it."""
    capabilities = Capabilities(hass, MAC)
    assert capabilities.checked("power_limit", kept=False)
    assert not capabilities.has("power_limit")

    with caplog.at_level(logging.INFO):
        capabilities.read(_state(power_limit=True))
    assert capabilities.has("power_limit")
    assert "power_limit" in capabilities.confirmed
    assert "has the function after all" in caplog.text


async def test_marks_survive_a_restart_and_can_be_forgotten(hass: HomeAssistant) -> None:
    capabilities = Capabilities(hass, MAC)
    capabilities.checked("health", kept=False)
    capabilities.checked("eco", kept=True)
    await capabilities._store.async_save(capabilities._data())

    again = Capabilities(hass, MAC)
    await again.async_load()
    assert again.refused == {"health": True}
    assert again.confirmed == {"eco"}

    await again.async_forget()
    after = Capabilities(hass, MAC)
    await after.async_load()
    assert after.refused == {}
    assert after.confirmed == set()

    await after.async_remove()


class _Unit:
    """A unit that drops the functions it lacks and keeps the rest."""

    def __init__(self, lacks: set[str], **state) -> None:
        self.mac = MAC
        self.host = "127.0.0.1"
        self.lacks = lacks
        self.state = _state(**state)
        self.writes: list[AcState] = []

    async def write_state(self, state: AcState) -> None:
        self.writes.append(replace(state))
        self.state = replace(state, **dict.fromkeys(self.lacks & set(RULES), False))

    async def read_state(self) -> bytes:
        return b""

    def parse_state(self, data: bytes, target: AcState) -> AcState:
        for name in AcState.__dataclass_fields__:
            setattr(target, name, getattr(self.state, name))
        return target


def _checking(hass: HomeAssistant, unit: _Unit) -> AcCoordinator:
    coordinator = AcCoordinator(hass, unit, "Device", 30, 30, False)  # type: ignore[arg-type]
    unit.parse_state(b"", coordinator.state)
    coordinator.async_request_refresh = AsyncMock()  # type: ignore[method-assign]
    return coordinator


async def test_the_check_finds_what_the_unit_has(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """It says when it starts and what it found, in a notification of its own."""
    unit = _Unit({"power_limit", "child_lock", "windless"}, health=True)
    coordinator = _checking(hass, unit)

    with (
        patch("custom_components.aircore.coordinator.CHECK_PAUSE", 0),
        caplog.at_level(logging.INFO),
    ):
        outcome = await coordinator.async_check_functions()

    assert set(outcome["lacks"]) == {"power_limit", "child_lock", "windless"}
    assert "health" in outcome["has"] and "eco" in outcome["has"]
    # Cooling: no auxiliary heat to check, and self-clean is never switched.
    assert "aux_heat" in outcome["unchecked"]
    assert not any("clean" in fields for fields in outcome.values())
    assert coordinator.capabilities.refused.keys() == {"power_limit", "child_lock", "windless"}
    assert not coordinator.capabilities.offered("child_lock", coordinator.state)
    # Everything switched on is switched back off; power and mode are left alone.
    assert unit.state == _state(health=True)
    assert all(write.power and write.mode == MODE_COOL for write in unit.writes)
    assert "lacks power_limit, child_lock, windless;" in caplog.text
    notifications = hass.data["persistent_notification"]
    (finished,) = [n for n in notifications.values() if "check is done" in n["message"]]
    assert "Child lock" in finished["message"] and "Auxiliary heat" in finished["message"]
    assert not coordinator.checking


async def test_a_confirmed_function_is_never_marked(hass: HomeAssistant) -> None:
    """Shown on once, a drop later is something else — a remote, say."""
    capabilities = Capabilities(hass, MAC)
    capabilities.read(_state(eco=True))
    assert not capabilities.checked("eco", kept=False)
    assert capabilities.has("eco")


async def test_a_function_switched_on_and_dropped_is_hidden_at_once(hass: HomeAssistant) -> None:
    """The unit is read back within seconds, and a notification says what happened."""
    unit = _Unit({"air_quality_light"}, power=False, fresh_air=True)
    coordinator = _checking(hass, unit)

    with patch("custom_components.aircore.coordinator.CHECK_PAUSE", 0):
        await coordinator.async_write(air_quality_light=True)
        await hass.async_block_till_done(wait_background_tasks=True)

    assert not coordinator.capabilities.has("air_quality_light")
    notifications = hass.data["persistent_notification"]
    assert any("Air quality indicator" in n["message"] for n in notifications.values())

    with patch("custom_components.aircore.coordinator.CHECK_PAUSE", 0):
        await coordinator.async_write(fresh_air=True)
        await hass.async_block_till_done(wait_background_tasks=True)
    assert "fresh_air" in coordinator.capabilities.confirmed


async def test_a_change_of_mode_during_the_check_proves_nothing(hass: HomeAssistant) -> None:
    unit = _Unit({"eco"})
    coordinator = _checking(hass, unit)
    original = unit.write_state

    async def switched_to_heating(state: AcState) -> None:
        await original(state)
        if state.eco:
            unit.state = replace(unit.state, mode=MODE_HEAT)

    unit.write_state = switched_to_heating  # type: ignore[method-assign]
    with patch("custom_components.aircore.coordinator.CHECK_PAUSE", 0):
        outcome = await coordinator.async_check_functions()

    assert "eco" in outcome["unchecked"]
    assert coordinator.capabilities.has("eco")


@pytest.mark.parametrize(
    ("state", "changes", "reason", "placeholders"),
    [
        ({"power": False}, {"sleep": True}, "needs_power_on", {"function": "Sleep mode"}),
        ({}, {"clean": True}, "needs_power_off", {"function": "Self-clean"}),
        (
            {"mode": MODE_FAN},
            {"sleep": True},
            "needs_mode",
            {"function": "Sleep mode", "modes": "Cool, Dry, Heat"},
        ),
        (
            {"power_limit": True},
            {"eco": True},
            "not_with",
            {"function": "Economy mode", "other": "Power limit"},
        ),
        (
            {},
            {"air_quality_light": True},
            "needs_other",
            {"function": "Air quality indicator", "other": "Fresh air"},
        ),
    ],
)
async def test_an_out_of_place_function_says_why(
    hass: HomeAssistant, state, changes, reason, placeholders
) -> None:
    unit = _Unit(set(), **state)
    coordinator = _checking(hass, unit)

    with pytest.raises(ServiceValidationError) as raised:
        await coordinator.async_write(**changes)

    assert raised.value.translation_key == reason
    assert raised.value.translation_placeholders == placeholders
    assert unit.writes == []


async def test_a_mode_and_its_function_go_together(hass: HomeAssistant) -> None:
    """An automation that switches to heating and auxiliary heat at once is not refused."""
    unit = _Unit(set())
    coordinator = _checking(hass, unit)
    with patch("custom_components.aircore.coordinator.CHECK_PAUSE", 0):
        await coordinator.async_write(mode=MODE_HEAT, aux_heat=True)
        await hass.async_block_till_done(wait_background_tasks=True)
    assert unit.state.aux_heat
