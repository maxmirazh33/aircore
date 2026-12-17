"""Functions offered by the state of the unit, and functions the unit turned down."""

from dataclasses import replace
import logging

from homeassistant.core import HomeAssistant
import pytest

from custom_components.aircore.capabilities import (
    ATTEMPTS_TO_MARK,
    READS_TO_REFUSE,
    Capabilities,
    usable_now,
)
from custom_components.aircore.const import MODE_AUTO, MODE_COOL, MODE_DRY, MODE_FAN, MODE_HEAT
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
