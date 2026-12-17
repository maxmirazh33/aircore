"""Functions offered by the state of the unit, and functions the unit turned down."""

from dataclasses import replace
import logging
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
import pytest

from custom_components.aircore.capabilities import (
    ATTEMPTS_TO_MARK,
    READS_TO_REFUSE,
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
        ("health", [_state(mode=MODE_FAN)], [_state(power=False)]),
        ("display", [_state(), _state(power=False)], []),
        ("ifeel", [_state(), _state(power=False)], []),
    ],
)
def test_functions_follow_the_state(field, allowed, refused) -> None:
    for state in allowed:
        assert usable_now(field, state), state
    for state in refused:
        assert not usable_now(field, state), state


def test_a_field_without_a_rule_is_always_usable() -> None:
    assert usable_now("fan_speed", _state(power=False))


def _refuse(capabilities: Capabilities, field: str, value, state: AcState) -> None:
    """One attempt the unit throws back: the reading keeps the old value."""
    capabilities.wrote({field: value}, replace(state, **{field: value}))
    for _ in range(READS_TO_REFUSE):
        capabilities.read(state)


async def test_two_refused_attempts_mark_the_function(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    capabilities = Capabilities(hass, MAC)
    state = _state()

    _refuse(capabilities, "power_limit", True, state)
    assert capabilities.has("power_limit")

    with caplog.at_level(logging.WARNING):
        _refuse(capabilities, "power_limit", True, state)
    assert not capabilities.has("power_limit")
    assert not capabilities.offered("power_limit", state)
    assert capabilities.offered("eco", state)
    assert "did not take power_limit = True twice" in caplog.text
    assert ATTEMPTS_TO_MARK == 2


async def test_a_function_that_is_on_is_always_offered(hass: HomeAssistant) -> None:
    capabilities = Capabilities(hass, MAC)
    assert not capabilities.offered("clean", _state())
    assert capabilities.offered("clean", _state(clean=True))
    assert capabilities.offered("eco", _state(mode=MODE_HEAT, eco=True))


async def test_one_slow_read_is_not_a_refusal(hass: HomeAssistant) -> None:
    """The first poll may come before the unit took the command."""
    capabilities = Capabilities(hass, MAC)
    state = _state()
    for _ in range(ATTEMPTS_TO_MARK):
        capabilities.wrote({"eco": True}, replace(state, eco=True))
        capabilities.read(state)
        capabilities.read(replace(state, eco=True))
    assert capabilities.has("eco")


async def test_a_taken_command_resets_the_count(hass: HomeAssistant) -> None:
    capabilities = Capabilities(hass, MAC)
    state = _state()
    for _ in range(ATTEMPTS_TO_MARK - 1):
        _refuse(capabilities, "eco", True, state)
    capabilities.wrote({"eco": True}, replace(state, eco=True))
    capabilities.read(replace(state, eco=True))
    _refuse(capabilities, "eco", True, state)
    assert capabilities.has("eco")


async def test_a_change_of_mode_meanwhile_proves_nothing(hass: HomeAssistant) -> None:
    capabilities = Capabilities(hass, MAC)
    state = _state(mode=MODE_HEAT)
    for _ in range(ATTEMPTS_TO_MARK):
        capabilities.wrote({"aux_heat": True}, replace(state, aux_heat=True))
        for _ in range(READS_TO_REFUSE):
            capabilities.read(replace(state, mode=MODE_COOL))
    assert capabilities.has("aux_heat")


async def test_a_write_out_of_place_is_not_watched(hass: HomeAssistant) -> None:
    """Economy mode while heating is dropped by every unit, not only by one without it."""
    capabilities = Capabilities(hass, MAC)
    state = _state(mode=MODE_HEAT)
    for _ in range(ATTEMPTS_TO_MARK):
        _refuse(capabilities, "eco", True, state)
    assert capabilities.has("eco")


async def test_the_unit_takes_the_mark_back(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """A function set from the remote proves the unit has it."""
    capabilities = Capabilities(hass, MAC)
    state = _state()
    for _ in range(ATTEMPTS_TO_MARK):
        _refuse(capabilities, "power_limit", True, state)
    assert not capabilities.has("power_limit")

    with caplog.at_level(logging.INFO):
        capabilities.read(replace(state, power_limit=True))
    assert capabilities.has("power_limit")
    assert "has the function after all" in caplog.text


async def test_marks_survive_a_restart_and_can_be_forgotten(hass: HomeAssistant) -> None:
    capabilities = Capabilities(hass, MAC)
    for _ in range(ATTEMPTS_TO_MARK):
        _refuse(capabilities, "health", True, _state())
    await hass.async_block_till_done()
    await capabilities._store.async_save({"refused": dict(capabilities.refused)})

    again = Capabilities(hass, MAC)
    await again.async_load()
    assert again.refused == {"health": True}

    await again.async_forget()
    after = Capabilities(hass, MAC)
    await after.async_load()
    assert after.refused == {}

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


async def test_a_confirmed_function_is_never_marked(hass: HomeAssistant) -> None:
    """Shown on once, a drop later is something else — a remote, say."""
    capabilities = Capabilities(hass, MAC)
    capabilities.read(_state(eco=True))
    for _ in range(ATTEMPTS_TO_MARK):
        _refuse(capabilities, "eco", True, _state())
    assert capabilities.has("eco")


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
