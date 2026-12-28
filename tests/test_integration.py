"""The transport against a unit on the loopback interface.

Nothing here is mocked below the public methods: packets are built, encrypted, sent over
a real UDP socket, answered by the fake unit and decoded back.
"""

from __future__ import annotations

import asyncio
from dataclasses import fields
import logging
import random
import socket
from unittest.mock import patch

import pytest

from custom_components.aircore.const import (
    DEVICE_TYPE,
    INITIAL_IV,
    INITIAL_KEY,
    MODE_COOL,
    MODE_HEAT,
)
from custom_components.aircore.device import (
    AcDevice,
    AcError,
    AcLockedError,
    AcNoAnswerError,
    AcState,
    _aes,
    probe,
    research,
)

from .data import MAC, STATE_SAMPLE
from .fake_device import (
    COMMAND_AUTH,
    COMMAND_DATA,
    COMMAND_HELLO,
    SESSION_ID,
    SESSION_KEY,
    TCL_STATE,
    FakeAc,
    _header,
)

pytestmark = pytest.mark.usefixtures("socket_enabled")

WRITABLE = (
    "power",
    "mode",
    "target_temperature",
    "fan_speed",
    "mute",
    "turbo",
    "sleep",
    "ifeel",
    "health",
    "clean",
    "display",
    "mildew",
    "fixation_vertical",
    "fixation_horizontal",
)


@pytest.fixture
def unit():
    fake = FakeAc()
    yield fake
    fake.close()


@pytest.fixture
def device(unit):
    with patch("custom_components.aircore.device.RETRY_PAUSE", 0):
        yield AcDevice(unit.host, MAC, unit.port, timeout=0.2)


def _settings(state: AcState) -> dict:
    return {name: getattr(state, name) for name in WRITABLE}


def test_reads_settings_and_sensors(unit, device) -> None:
    """One session is opened and both blocks are read and decoded."""
    state = device.parse_state(asyncio.run(device.read_state()), AcState())
    state = device.parse_sensor(asyncio.run(device.read_sensor()), state)

    assert unit.commands == [COMMAND_AUTH, COMMAND_DATA, COMMAND_DATA]
    assert state.target_temperature == 24.0
    assert state.ambient_temperature is not None
    assert state.compressor_load is not None
    assert device.answered_first_time


def test_written_settings_are_read_back(unit, device) -> None:
    """What is sent to the unit is what the next read returns."""
    wanted = AcState(
        power=True,
        mode=MODE_HEAT,
        target_temperature=22.5,
        fan_speed=3,
        sleep=True,
        display=False,
        fixation_vertical=2,
        fixation_horizontal=1,
    )

    asyncio.run(device.write_state(wanted))
    got = device.parse_state(asyncio.run(device.read_state()), AcState())

    assert _settings(got) == _settings(wanted)


def test_every_combination_of_settings_survives_the_round_trip(unit, device) -> None:
    """Encoding and decoding agree on every field, not only on the captured sample."""
    rng = random.Random(20261207)
    flags = [f.name for f in fields(AcState) if f.type == "bool" and f.name in WRITABLE]

    for _ in range(150):
        wanted = AcState(
            mode=rng.randrange(8),
            target_temperature=rng.randrange(32, 65) / 2,
            fan_speed=rng.randrange(8),
            fixation_vertical=rng.randrange(8),
            fixation_horizontal=rng.randrange(8),
            **{name: rng.random() < 0.5 for name in flags},
        )
        asyncio.run(device.write_state(wanted))
        got = device.parse_state(asyncio.run(device.read_state()), AcState())

        assert _settings(got) == _settings(wanted)


def test_lost_packet_is_retried(unit, device) -> None:
    """A request that vanished on the way is sent again, and the retry is remembered."""
    asyncio.run(device.authenticate())
    unit.drop = 1

    answer = asyncio.run(device.read_state())

    assert answer[0x00] == 0xBB
    assert not device.answered_first_time


def test_busy_unit_is_asked_again(unit, device) -> None:
    """A unit busy with another request answers with an empty block; the read waits."""
    unit.busy = 2

    assert asyncio.run(device.read_sensor())[0x09] == 0x21


def test_late_reply_is_not_taken_for_the_requested_block(unit, device) -> None:
    """A sensor block arriving in answer to a settings read is not decoded as settings."""
    unit.late = 1

    assert asyncio.run(device.read_state())[0x09] == 0x11


def test_session_lost_by_the_unit_is_reopened(unit, device) -> None:
    """After a power cut the unit refuses the old key; a new session is opened unasked."""
    asyncio.run(device.read_state())
    unit.forget_session()

    asyncio.run(device.write_state(AcState(power=True, mode=MODE_COOL, target_temperature=20.0)))
    got = device.parse_state(asyncio.run(device.read_state()), AcState())

    assert unit.commands.count(COMMAND_AUTH) == 2
    assert got.target_temperature == 20.0


def test_unit_that_went_offline_is_reported_as_silent(unit, device) -> None:
    """A unit that stopped answering is told apart from one that answers nonsense."""
    asyncio.run(device.authenticate())
    unit.close()

    with pytest.raises(AcNoAnswerError):
        asyncio.run(device.read_state())


def test_unit_answering_nonsense_is_not_reported_as_silent(unit, device) -> None:
    """A reply that never becomes a settings block is an error of its own kind."""
    unit.busy = 10

    with pytest.raises(AcError) as raised:
        asyncio.run(device.read_state())

    assert not isinstance(raised.value, AcNoAnswerError)


def test_reads_firmware_version_of_the_module(unit, device) -> None:
    """The number is the one captured from real units: 68 00 00 00 1c 27 is 10012."""
    assert asyncio.run(device.read_firmware_version()) == 10012
    assert unit.commands == [COMMAND_AUTH, COMMAND_DATA]


def test_firmware_version_is_asked_once(unit, device) -> None:
    """A module that ignores the request costs one short wait, not a series of retries."""
    unit.firmware = None
    asyncio.run(device.authenticate())
    unit.commands.clear()

    with pytest.raises(AcNoAnswerError):
        asyncio.run(device.read_firmware_version())

    assert unit.commands == [COMMAND_DATA]


def test_reply_that_is_not_a_firmware_version_is_rejected(unit, device) -> None:
    """A reply that does not echo the request is not read as a version."""
    asyncio.run(device.authenticate())
    unit.canned = [_header() + _aes(SESSION_KEY, INITIAL_IV, bytes(16), True)]

    with pytest.raises(AcError, match="firmware version"):
        asyncio.run(device.read_firmware_version())


def test_probe_finds_the_unit_by_address(unit) -> None:
    """The probe aimed at one address returns the MAC and type the unit reports."""
    with patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"):
        found = asyncio.run(probe(unit.host, timeout=0.5, port=unit.port))

    assert found == {"host": unit.host, "mac": MAC, "devtype": DEVICE_TYPE, "locked": False}


def test_probe_names_a_device_of_another_type() -> None:
    """Other Broadlink gear answers the same probe and is returned with its own type."""
    foreign = FakeAc(devtype=0x2712)
    try:
        with patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"):
            found = asyncio.run(probe(foreign.host, timeout=0.5, port=foreign.port))
    finally:
        foreign.close()

    assert found is not None
    assert found["devtype"] == 0x2712


def test_packets_carry_the_usual_type(unit, device) -> None:
    """A unit of type 0x4E2A is spoken to the way it always was."""
    asyncio.run(device.read_state())

    assert unit.header_types
    assert set(unit.header_types) == {DEVICE_TYPE}


def test_packets_carry_the_type_of_the_unit() -> None:
    """A unit of an experimental type sees its own type in every packet, not 0x4E2A."""
    other = FakeAc(devtype=0x6245)
    try:
        device = AcDevice(other.host, MAC, other.port, timeout=0.5, devtype=0x6245)
        state = device.parse_state(asyncio.run(device.read_state()), AcState())
    finally:
        other.close()

    assert state.target_temperature == 24
    assert other.commands == [COMMAND_AUTH, COMMAND_DATA]
    assert set(other.header_types) == {0x6245}


def _research_line(caplog: pytest.LogCaptureFixture) -> str:
    lines = [r for r in caplog.records if r.name == "custom_components.aircore.device"]
    assert len(lines) == 1
    assert lines[0].levelno == logging.WARNING
    return lines[0].getMessage()


def test_research_writes_what_an_unknown_device_answered(caplog) -> None:
    """A heat pump cannot be decoded yet: its raw answers go to the log in one line."""
    heat_pump = FakeAc(devtype=0xAAC3)
    try:
        with (
            caplog.at_level(logging.WARNING),
            patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"),
        ):
            asyncio.run(research(heat_pump.host, MAC, 0xAAC3, heat_pump.port, timeout=0.5))
    finally:
        heat_pump.close()

    line = _research_line(caplog)
    assert line.startswith(f"AirCore: device type 0xAAC3 at {heat_pump.host} is not supported yet.")
    assert f"hello: {heat_pump._hello().hex()}," in line
    assert (
        f"settings: {(bytes([len(heat_pump.settings) + 2, 0]) + heat_pump.settings).hex()}" in line
    )
    assert f"sensor: {(bytes([len(heat_pump.sensor) + 2, 0]) + heat_pump.sensor).hex()}" in line
    assert "«Another device»" in line
    # It was asked under its own type and never written to.
    assert set(heat_pump.header_types) == {0xAAC3}
    assert heat_pump.settings == STATE_SAMPLE


def test_research_of_a_silent_device(caplog) -> None:
    """A device that stops answering is written down as such, and nothing is raised."""
    silent = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    silent.bind(("127.0.0.1", 0))
    try:
        with (
            caplog.at_level(logging.WARNING),
            patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"),
        ):
            asyncio.run(research("127.0.0.1", MAC, 0xAAC3, silent.getsockname()[1], timeout=0.1))
    finally:
        silent.close()

    line = _research_line(caplog)
    assert "hello: did not answer," in line
    assert "settings: no session, did not answer," in line
    assert "sensor: no session, did not answer " in line


def test_research_of_a_device_that_refuses(caplog) -> None:
    """Refusals and empty answers are written down too: they tell something as well."""
    refusing = FakeAc(devtype=0x4F9B)
    refusing.canned = [
        _header() + _aes(INITIAL_KEY, INITIAL_IV, SESSION_ID + SESSION_KEY, True),
        _header(0xFFF9),
        _header(),
    ]
    try:
        with (
            caplog.at_level(logging.WARNING),
            patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"),
        ):
            asyncio.run(research(refusing.host, MAC, 0x4F9B, refusing.port, timeout=0.5))
    finally:
        refusing.close()

    line = _research_line(caplog)
    assert "settings: failed (device returned error 0xfff9)," in line
    assert "sensor: empty " in line


def _research_tcl(caplog: pytest.LogCaptureFixture, unit: FakeAc) -> str:
    try:
        with (
            caplog.at_level(logging.WARNING),
            patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"),
        ):
            asyncio.run(research(unit.host, MAC, unit.devtype, unit.port, timeout=0.5))
    finally:
        unit.close()
    return _research_line(caplog)


def test_research_reads_the_state_of_a_tcl_unit(caplog) -> None:
    """A unit of the Intelligent AC app is asked one read of its JSON state, nothing else."""
    tcl = FakeAc(devtype=0x507C)
    line = _research_tcl(caplog, tcl)

    assert line.startswith(f"AirCore: device type 0x507C at {tcl.host} is not supported yet.")
    assert f"hello: {tcl._hello().hex()}, locked: no, state: {TCL_STATE.decode()} — " in line
    assert "settings:" not in line
    assert "«Another device»" in line
    assert tcl.commands == [COMMAND_HELLO, COMMAND_AUTH, COMMAND_DATA]
    assert set(tcl.header_types) == {0x507C}


def test_research_of_a_locked_tcl_unit(caplog) -> None:
    """A module locked in the app refuses the session, and the line says why."""
    tcl = FakeAc(devtype=0x507B)
    tcl.locked = True
    line = _research_tcl(caplog, tcl)

    assert (
        "locked: yes, state: no session, failed (device returned error 0xffff to the request "
        "for a session: the module is locked in the vendor app) — " in line
    )
    assert tcl.commands == [COMMAND_HELLO, COMMAND_AUTH]


def test_research_of_a_tcl_unit_that_stays_silent(caplog) -> None:
    """Without a hello nobody knows about the lock; a JSON answer that does not decode
    is written raw."""
    tcl = FakeAc(devtype=0x5108)
    tcl.canned = [
        _header() + _aes(INITIAL_KEY, INITIAL_IV, SESSION_ID + SESSION_KEY, True),
        _header() + _aes(SESSION_KEY, INITIAL_IV, bytes(16), True),
    ]
    with patch("custom_components.aircore.device._probe_packet", return_value=bytes(0x10)):
        line = _research_tcl(caplog, tcl)

    assert f"hello: did not answer, locked: unknown, state: {bytes(16).hex()} — " in line


def test_research_of_a_device_that_refuses_a_session(caplog) -> None:
    refusing = FakeAc(devtype=0x4F9B)
    refusing.canned = [_header(0xFFF9)]
    try:
        with (
            caplog.at_level(logging.WARNING),
            patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"),
        ):
            asyncio.run(research(refusing.host, MAC, 0x4F9B, refusing.port, timeout=0.5))
    finally:
        refusing.close()

    line = _research_line(caplog)
    assert "settings: no session, failed (device returned error 0xfff9)," in line


def test_module_locked_in_the_app_says_so_and_refuses_the_session(unit, device) -> None:
    """The hello tells the lock, and the refused session is not taken for silence."""
    unit.locked = True

    async def story() -> None:
        found = await probe(unit.host, timeout=0.5, port=unit.port)
        assert found is not None
        assert found["locked"] is True
        with pytest.raises(AcLockedError, match="locked in the vendor app"):
            await device.authenticate()

    with patch("custom_components.aircore.device._local_ip", return_value="127.0.0.1"):
        asyncio.run(story())
    assert unit.commands == [COMMAND_HELLO, COMMAND_AUTH]
