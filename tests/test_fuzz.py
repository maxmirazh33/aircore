"""Hostile and corrupted input.

Whatever arrives from the network, the transport either returns a block or raises its
own error, and whatever a block contains, the entities stay inside the values they
declare. The generator is seeded, so a failure is reproducible.
"""

from __future__ import annotations

import contextlib
import random
from unittest.mock import MagicMock, patch

import pytest

from custom_components.aircore.const import (
    COIL_TEMP_MAX,
    COIL_TEMP_MIN,
    INITIAL_IV,
    INITIAL_KEY,
    MODE_NAMES,
    SWING_H_POSITIONS,
    SWING_POSITIONS,
)
from custom_components.aircore.device import (
    AcDevice,
    AcError,
    AcState,
    _aes,
    _scan,
    fan_mode_name,
)

from .data import HOST, MAC

ROUNDS = 400
FAN_MODES = {"auto", "mute", "low", "medium", "high", "turbo"}


@pytest.fixture
def udp():
    with patch("custom_components.aircore.device.socket.socket") as factory:
        sock = MagicMock()
        factory.return_value = sock
        yield sock


@pytest.fixture
def device():
    with (
        patch("custom_components.aircore.device.RETRY_PAUSE", 0),
        patch("custom_components.aircore.device.time.sleep"),
    ):
        yield AcDevice(HOST, MAC)


def _packets(rng: random.Random):
    """Raw noise, truncated packets, and well-formed envelopes around noise."""
    for _ in range(ROUNDS):
        kind = rng.randrange(4)
        noise = rng.randbytes(rng.randrange(0, 160))
        if kind == 0:
            yield noise
        elif kind == 1:
            yield bytes(0x38) + noise
        elif kind == 2:
            yield bytes(0x38) + _aes(INITIAL_KEY, INITIAL_IV, noise, True)
        else:
            block = bytearray(rng.randbytes(rng.randrange(0x24, 0x60)))
            block[0x04] = 0x07
            block[0x0B] = rng.choice([0x11, 0x21, rng.randrange(256)])
            yield bytes(0x38) + _aes(INITIAL_KEY, INITIAL_IV, bytes(block), True)


@pytest.mark.parametrize("call", ["authenticate", "read_state", "read_sensor"])
def test_no_reply_escapes_as_a_foreign_error(udp, device, call) -> None:
    """A reply of any shape ends in a result or in the transport's own error."""
    for packet in _packets(random.Random(call)):
        device._authenticated = call != "authenticate"
        device._key = INITIAL_KEY
        udp.recvfrom.return_value = (packet, (HOST, 80))
        with contextlib.suppress(AcError):
            getattr(device, call)()


def test_no_block_takes_an_entity_outside_its_declared_values(device) -> None:
    """Every value decoded from a block of noise is one the entities can show."""
    rng = random.Random(20261207)

    for _ in range(ROUNDS):
        state = AcState()
        device.parse_state(rng.randbytes(rng.randrange(0x15, 0x40)), state)
        device._retries = rng.randrange(2)
        device.parse_sensor(rng.randbytes(rng.randrange(34, 0x60)), state)

        assert 8 <= state.target_temperature <= 39.5
        assert MODE_NAMES.get(state.mode, "auto") in MODE_NAMES.values()
        assert fan_mode_name(state) in FAN_MODES
        assert state.fixation_vertical in SWING_POSITIONS
        assert SWING_H_POSITIONS.get(state.fixation_horizontal, "off") in {"swing", "off"}
        assert 0 <= state.ambient_temperature <= 89.5
        assert 0 <= state.compressor_load <= 100
        assert state.coil_temperature is None or (
            COIL_TEMP_MIN <= state.coil_temperature <= COIL_TEMP_MAX
        )
        assert state.outdoor_temperature is None or -32 < state.outdoor_temperature <= 70
        assert state.outdoor_coil_temperature is None or (
            COIL_TEMP_MIN <= state.outdoor_coil_temperature <= COIL_TEMP_MAX
        )
        assert state.compressor_temperature is None or -32 < state.compressor_temperature <= 95
        assert state.power_limit_value <= 127


def test_no_state_makes_a_packet_that_cannot_be_built(device) -> None:
    """Fields far outside their range are clamped or masked, never an exception."""
    rng = random.Random(20261207)

    with patch.object(device, "_send", return_value=bytes(40)) as send:
        device._authenticated = True
        for _ in range(ROUNDS):
            device.write_state(
                AcState(
                    power=rng.random() < 0.5,
                    mode=rng.randrange(-300, 300),
                    target_temperature=rng.uniform(-500, 500),
                    fan_speed=rng.randrange(-300, 300),
                    fixation_vertical=rng.randrange(-300, 300),
                    fixation_horizontal=rng.randrange(-300, 300),
                )
            )
            body = send.call_args[0][1]
            assert 16 <= 8 + (body[2 + 0x0A] >> 3) <= 32


def test_no_probe_reply_breaks_the_search(udp) -> None:
    """Noise in answer to the probe is skipped or listed, the search goes on."""
    rng = random.Random(20261207)
    replies = [(rng.randbytes(rng.randrange(0, 0x90)), (HOST, 80)) for _ in range(ROUNDS)]
    udp.recvfrom.side_effect = [*replies, TimeoutError]

    found = _scan("255.255.255.255", timeout=60, local_ip=HOST)

    assert all(len(device["mac"]) == 12 for device in found)
