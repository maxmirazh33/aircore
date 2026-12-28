"""Protocol decoding checks against packets captured from live devices."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.aircore.const import ATTEMPTS
from custom_components.aircore.device import (
    AcDevice,
    AcError,
    AcState,
    _tcl_get,
    _tcl_state,
    checksum16,
)

from .data import HOST, MAC, SENSOR_WORKING, STATE_SAMPLE


@pytest.fixture
def device():
    return AcDevice(HOST, MAC)


def test_mac_normalization():
    """MAC is accepted in any form: colons, dashes or none."""
    assert AcDevice("1.2.3.4", "00:00:5e:00:53:af").mac == "00005e0053af"
    assert AcDevice("1.2.3.4", "00-00-5E-00-53-AF").mac == "00005e0053af"
    assert AcDevice("1.2.3.4", "00005E0053AF").mac == "00005e0053af"


def test_checksum_matches_device():
    """Checksum matches the one the device accepts without refusal."""
    request = bytes([0xBB, 0x00, 0x06, 0x80, 0x00, 0x00, 0x02, 0x00, 0x11, 0x01])
    assert checksum16(request) == 0x2B7E


def test_parse_state_sample(device):
    """Settings decoding: values match what the device reports."""
    state = device.parse_state(STATE_SAMPLE, AcState())

    assert state.target_temperature == 24
    assert state.power is True
    assert state.mode == 1
    assert state.fan_speed == 3
    assert state.fixation_vertical == 1
    assert state.fixation_horizontal == 1


def test_parse_state_half_degree(device):
    """Half a degree arrives as a separate bit, not in the main byte."""
    packet = bytearray(STATE_SAMPLE)
    packet[0x0C] |= 0x80
    state = device.parse_state(bytes(packet), AcState())

    assert state.target_temperature == 24.5


def test_parse_sensor_reads_compressor(device):
    """Compressor, its load and the coil are read from the sensor packet."""
    state = device.parse_sensor(SENSOR_WORKING, AcState())

    assert state.ambient_temperature is not None
    assert isinstance(state.compressor, bool)
    assert 0 <= state.compressor_load <= 100


def test_circuit_thermometers_are_read(device):
    """Each thermometer is one byte that reads 32 above the degrees Celsius.

    The packet was captured from a unit resting in cooling mode: the indoor coil is
    still colder than the room, the compressor is warmer than the air outside.
    """
    state = device.parse_sensor(SENSOR_WORKING, AcState())

    assert state.ambient_temperature == 25.0
    assert state.coil_temperature == 17.0
    assert state.outdoor_temperature == 21.0
    assert state.outdoor_coil_temperature == 21.0
    assert state.compressor_temperature == 24.0


def test_missing_thermometer_reads_nothing(device):
    """A unit without a thermometer sends zero in its place, not minus thirty-two."""
    packet = bytearray(SENSOR_WORKING)
    packet[0x10] = packet[0x14] = packet[0x15] = packet[0x16] = 0
    state = device.parse_sensor(bytes(packet), AcState())

    assert state.coil_temperature is None
    assert state.outdoor_temperature is None
    assert state.outdoor_coil_temperature is None
    assert state.compressor_temperature is None


def test_compressor_temperature_ignores_the_high_bit(device):
    """Bit 7 of the compressor byte is a flag of some units, not part of the reading."""
    packet = bytearray(SENSOR_WORKING)
    packet[0x16] = 0x80 | 74
    state = device.parse_sensor(bytes(packet), AcState())

    assert state.compressor_temperature == 42.0


def test_outdoor_reading_beyond_the_possible_is_discarded(device):
    """A corrupted packet must not draw a spike on the outdoor chart either."""
    packet = bytearray(SENSOR_WORKING)
    packet[0x14] = 250
    state = device.parse_sensor(bytes(packet), AcState())

    assert state.outdoor_temperature is None
    assert state.outdoor_coil_temperature == 21.0


def test_defrost_is_read(device):
    """Bit 5 of byte 12 tells that the outdoor unit is melting its ice."""
    assert device.parse_sensor(SENSOR_WORKING, AcState()).defrost is False

    packet = bytearray(SENSOR_WORKING)
    packet[0x0C] |= 1 << 5
    assert device.parse_sensor(bytes(packet), AcState()).defrost is True

    # Bit 3 is the indoor fan running, bit 7 the cleaning: neither is defrosting.
    for bit in (3, 7):
        packet = bytearray(SENSOR_WORKING)
        packet[0x0C] |= 1 << bit
        assert device.parse_sensor(bytes(packet), AcState()).defrost is False


def test_fault_code_is_read(device):
    assert device.parse_sensor(SENSOR_WORKING, AcState()).fault_code == SENSOR_WORKING[0x1D]

    packet = bytearray(SENSOR_WORKING)
    packet[0x1D] = 12
    assert device.parse_sensor(bytes(packet), AcState()).fault_code == 12


def test_coil_temperature_out_of_range_discarded(device):
    """An impossible coil temperature is discarded.

    Occasionally the device sends a corrupted packet where values jump at once and
    return a second later. Such readings must not reach the sensors.
    """
    packet = bytearray(SENSOR_WORKING)
    packet[0x10] = 244
    state = device.parse_sensor(bytes(packet), AcState())

    assert state.coil_temperature is None


def test_coil_below_zero_is_kept(device):
    """A sub-zero reading is not noise but a sign of a freezing coil.

    Warnings about a clogged filter or low refrigerant rely on exactly these values,
    so they must not be discarded.
    """
    packet = bytearray(SENSOR_WORKING)
    packet[0x10] = 25
    state = device.parse_sensor(bytes(packet), AcState())

    assert state.coil_temperature == -7.0


def test_coil_heating_range_is_kept(device):
    """In heating mode the coil is hot, and those readings are legitimate."""
    packet = bytearray(SENSOR_WORKING)
    packet[0x10] = 87
    state = device.parse_sensor(bytes(packet), AcState())

    assert state.coil_temperature == 55.0


def test_coil_after_retries_keeps_previous_reading(device):
    """A reply that needed retries does not overwrite the coil temperature.

    An unstable link makes the device answer with a packet whose sensor block still
    holds stale bytes: the coil then jumps to forty-odd degrees for a couple of polls
    and returns on its own. Those jumps reached the history, so a reading that arrived
    only after a retry is no longer trusted.
    """
    state = AcState()
    device.parse_sensor(SENSOR_WORKING, state)
    settled = state.coil_temperature

    device._retries = 2
    packet = bytearray(SENSOR_WORKING)
    packet[0x10] = 86
    device.parse_sensor(bytes(packet), state)

    assert state.coil_temperature == settled


def test_coil_on_first_answer_is_taken(device):
    """A reply that came at once is trusted as before."""
    state = AcState()
    device._retries = 0
    packet = bytearray(SENSOR_WORKING)
    packet[0x10] = 40
    device.parse_sensor(bytes(packet), state)

    assert state.coil_temperature == 8.0


def test_parse_sensor_rejects_short_packet(device):
    """A reply that is too short is an error, not something to decode."""
    with pytest.raises(AcError):
        device.parse_sensor(b"\x00" * 10, AcState())


def test_write_state_builds_expected_payload(device):
    """The write command is assembled exactly as the device expects it."""
    state = AcState(
        power=True,
        mode=1,
        target_temperature=24.0,
        fan_speed=3,
        fixation_vertical=1,
    )
    device._authenticated = True

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(device.write_state(state))

    payload = send.call_args[0][1]
    body = payload[2:25]

    assert body[0x00] == 0xBB
    assert body[0x06] == 0x0F
    assert body[0x0A] == ((24 - 8) << 3) | 1
    assert body[0x0D] == 3 << 5
    assert body[0x12] >> 5 & 1 == 1


def test_auxiliary_heat_and_economy_are_read(device):
    """Bits 4 and 3 of byte 0x12 are the electric heater and economy mode."""
    data = bytearray(STATE_SAMPLE)
    data[0x12] |= 0b00011000

    state = device.parse_state(bytes(data), AcState())

    assert state.aux_heat is True
    assert state.eco is True
    assert device.parse_state(STATE_SAMPLE, AcState()).aux_heat is False
    assert device.parse_state(STATE_SAMPLE, AcState()).eco is False


def test_write_keeps_auxiliary_heat_and_economy(device):
    """A write does not switch off what the app or the remote switched on."""
    device._authenticated = True

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(
            device.write_state(AcState(power=True, mode=4, aux_heat=True, eco=True, health=True))
        )
        kept = send.call_args[0][1][2:25]
        asyncio.run(device.write_state(AcState(power=True, mode=4)))
        plain = send.call_args[0][1][2:25]

    assert kept[0x12] == 0b00111010
    assert plain[0x12] == 0b00100000


def test_power_limit_is_read(device):
    """Byte 0x15 holds the limit of the compressor output: bit 7 arms it, the rest is percent."""
    data = bytearray(STATE_SAMPLE)
    data[0x15] = 0x80 | 47

    state = device.parse_state(bytes(data), AcState())

    assert state.power_limit is True
    assert state.power_limit_value == 47
    assert device.parse_state(STATE_SAMPLE, AcState()).power_limit is False


def test_power_limit_is_written_within_what_the_unit_takes(device):
    """The vendor app goes from 30 to 100 percent, and so does the frame."""
    device._authenticated = True

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(device.write_state(AcState(power=True, power_limit=True, power_limit_value=51)))
        set_to_51 = send.call_args[0][1][2:25]
        asyncio.run(device.write_state(AcState(power=True, power_limit=True, power_limit_value=5)))
        too_low = send.call_args[0][1][2:25]
        asyncio.run(
            device.write_state(AcState(power=True, power_limit=True, power_limit_value=120))
        )
        too_high = send.call_args[0][1][2:25]
        asyncio.run(
            device.write_state(AcState(power=True, power_limit=False, power_limit_value=51))
        )
        off = send.call_args[0][1][2:25]

    assert set_to_51[0x15] == 0b10110011
    assert too_low[0x15] == 0x80 | 30
    assert too_high[0x15] == 0xE4
    assert off[0x15] == 0


def test_write_sends_back_the_bits_it_has_no_name_for(device):
    """A function of another model lives in the unnamed bits; a write must not clear it."""
    device._authenticated = True
    reported = bytearray(STATE_SAMPLE)
    reported[0x0F] |= 0b00000010
    reported[0x10] = 0x41
    reported[0x11] = 0x05
    reported[0x13] = 0x80
    reported[0x14] |= 0b01000001
    state = device.parse_state(bytes(reported), AcState())
    state.display = False

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(device.write_state(state))
        sent = send.call_args[0][1][2:25]

    assert sent[0x0F] == (STATE_SAMPLE[0x0F] & 0b11101100) | 0b00000010
    assert sent[0x10] == 0x41
    assert sent[0x11] == 0x05
    assert sent[0x13] == 0x80
    assert sent[0x14] == 0b01000001 | (STATE_SAMPLE[0x14] & 0b00001000)


def test_write_does_not_send_back_the_timer(device):
    """Echoing the timer of the remote would arm it again with every command."""
    device._authenticated = True
    reported = bytearray(STATE_SAMPLE)
    reported[0x0D] |= 0b00000101
    reported[0x0E] |= 0b00011110
    reported[0x12] |= 0b01000000
    state = device.parse_state(bytes(reported), AcState())

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(device.write_state(state))
        sent = send.call_args[0][1][2:25]

    assert sent[0x0D] & 0b00011111 == 0
    assert sent[0x0E] & 0b00111111 == 0
    assert sent[0x12] & 0b01000000 == 0


def test_write_keeps_the_clock_of_the_unit(device):
    """Bytes 11 and 12 hold the clock of the unit: a command must not set it to 0:15."""
    device._authenticated = True
    reported = bytearray(STATE_SAMPLE)
    reported[0x0B] = (reported[0x0B] & 0b11100000) | 18
    reported[0x0C] = (reported[0x0C] & 0b10000000) | 42
    state = device.parse_state(bytes(reported), AcState())

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(device.write_state(state))
        sent = send.call_args[0][1][2:25]

    assert sent[0x0B] & 0b00011111 == 18
    assert sent[0x0C] & 0b00111111 == 42


def test_read_state_retries_when_busy(device):
    """The device serves one request at a time, so busy replies are retried."""
    device._authenticated = True
    busy = bytes.fromhex("0a00bb0001000000000043ff2e7e0000")
    good = bytes(2) + STATE_SAMPLE

    with (
        patch.object(device, "_send", side_effect=[busy, good]),
        patch("custom_components.aircore.device.RETRY_PAUSE", 0),
    ):
        answer = asyncio.run(device.read_state())

    assert answer[0x00] == 0xBB
    assert answer[0x02] == 0x07


def test_read_state_ignores_a_reply_to_another_request(device):
    """A late sensor reply must not be decoded as settings.

    The transport is UDP: an answer to the previous request can arrive while the next
    one is in flight. Decoded as settings, a sensor block yields a plausible but wrong
    state — turbo, ionizer and a target of 36 degrees out of nowhere.
    """
    device._authenticated = True
    stray = bytes(2) + SENSOR_WORKING
    good = bytes(2) + STATE_SAMPLE

    with (
        patch.object(device, "_send", side_effect=[stray, good]),
        patch("custom_components.aircore.device.RETRY_PAUSE", 0),
    ):
        answer = asyncio.run(device.read_state())

    assert answer[0x09] == 0x11


def test_compressor_idle_when_device_is_off(device):
    """A powered-off device cannot run its compressor, whatever the load byte says.

    The byte keeps a residual value for a while after the unit stops, and on another
    brand it may hold something else entirely. Either way the compressor is idle, so
    the reading is reported as such instead of leaving the sensors empty.
    """
    packet = bytearray(SENSOR_WORKING)
    packet[0x18] = 40
    state = AcState(power=False)

    device.parse_sensor(bytes(packet), state)

    assert state.compressor is False
    assert state.compressor_load == 0


def test_compressor_trusted_when_device_is_on(device):
    """On a running device compressor readings are accepted."""
    packet = bytearray(SENSOR_WORKING)
    packet[0x18] = 35
    state = AcState(power=True)

    device.parse_sensor(bytes(packet), state)

    assert state.compressor is True
    assert state.compressor_load == 50


def test_target_temperature_is_clamped(device):
    """A target beyond device limits is clamped instead of overflowing the byte.

    The temperature field is five bits wide: a value of 40 would produce 256 and
    destroy the packet.
    """
    device._authenticated = True

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(device.write_state(AcState(power=True, target_temperature=40.0)))

    body = send.call_args[0][1][2:25]
    assert body[0x0A] >> 3 == 32 - 8

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(device.write_state(AcState(power=True, target_temperature=5.0)))

    body = send.call_args[0][1][2:25]
    assert body[0x0A] >> 3 == 16 - 8


def test_lost_packet_does_not_fail_the_poll(device):
    """A single lost packet is retried rather than reported as a failure.

    Communication is UDP over WiFi: without the retry every such loss would take the
    entities to unavailable until the next poll.
    """
    device._authenticated = True
    good = bytes(2) + STATE_SAMPLE

    with (
        patch.object(device, "_send", side_effect=[AcError("no answer"), good]),
        patch("custom_components.aircore.device.RETRY_PAUSE", 0),
    ):
        answer = asyncio.run(device.read_state())

    assert answer[0x00] == 0xBB


def test_silent_device_still_reports_after_the_retries(device):
    """A device that keeps quiet is reported once the attempts run out."""
    device._authenticated = True

    with (
        patch.object(device, "_send", side_effect=AcError("no answer")),
        patch("custom_components.aircore.device.RETRY_PAUSE", 0),
        pytest.raises(AcError, match="no answer"),
    ):
        asyncio.run(device.read_state())


def test_write_survives_a_lost_packet(device):
    """A command is not lost with the packet that carried it."""
    device._authenticated = True

    with (
        patch.object(device, "_send", side_effect=[AcError("no answer"), b"\x00" * 40]) as send,
        patch("custom_components.aircore.device.RETRY_PAUSE", 0),
    ):
        asyncio.run(device.write_state(AcState(power=True, target_temperature=22.0)))

    assert send.call_count == 2


@pytest.mark.parametrize("call", ["read_state", "write_state"])
def test_no_pause_after_the_last_attempt(device, call):
    """The pause separates attempts; once they are spent, the failure is reported at once."""
    device._authenticated = True
    args = (AcState(),) if call == "write_state" else ()

    with (
        patch.object(device, "_send", side_effect=AcError("no answer")),
        patch("custom_components.aircore.device.asyncio.sleep", new_callable=AsyncMock) as sleep,
        pytest.raises(AcError),
    ):
        asyncio.run(getattr(device, call)(*args))

    assert sleep.await_count == ATTEMPTS - 1


def test_tcl_read_frame() -> None:
    """The read of a whole state, byte for byte as the Intelligent AC app sends it."""
    assert _tcl_get() == bytes.fromhex("0e00a5a55a5ab3c1010b020000007b7d")


def _tcl_frame(body: bytes) -> bytes:
    head = (12 + len(body)).to_bytes(2, "little") + bytes.fromhex("a5a55a5a0000010b")
    return head + len(body).to_bytes(4, "little") + body + bytes(5)


def test_tcl_state_leaves_out_what_looks_secret() -> None:
    """A network name, a password or a key never reaches the log, however deep it sits."""
    body = (
        b'{"pwr":1,"SSID":"home","wifi":{"passwd":"x","ch":6},'
        b'"list":[{"token":"t","temp":230}],"aeskey":"k"}'
    )

    assert _tcl_state(_tcl_frame(body)) == '{"pwr":1,"wifi":{"ch":6},"list":[{"temp":230}]}'


@pytest.mark.parametrize(
    "answer",
    [
        bytes(16),
        _tcl_frame(b'{"pwr":'),
        _tcl_frame(b"{\xff}"),
        _tcl_frame(b'{"pwr":1}')[:-8],
    ],
    ids=["no magic", "not JSON", "not text", "cut short"],
)
def test_tcl_state_that_does_not_decode_is_written_raw(answer: bytes) -> None:
    assert _tcl_state(answer) == answer.hex()


@pytest.mark.parametrize(
    ("field", "index", "bit"),
    [
        ("child_lock", 0x14, 5),
        ("comfort_wind", 0x14, 7),
        ("windless", 0x12, 0),
        ("fresh_air", 0x0F, 4),
        ("presence", 0x0F, 0),
        ("air_quality_light", 0x16, 4),
    ],
)
def test_functions_of_some_models_are_read_and_written(device, field, index, bit):
    """Each of them is read from its bit and written back from the state, not the reading."""
    device._authenticated = True
    reported = bytearray(STATE_SAMPLE)
    reported[index] |= 1 << bit
    state = device.parse_state(bytes(reported), AcState())
    assert getattr(state, field) is True

    with patch.object(device, "_send", return_value=b"\x00" * 40) as send:
        asyncio.run(device.write_state(state))
        assert send.call_args[0][1][2:25][index] >> bit & 1

        setattr(state, field, False)
        asyncio.run(device.write_state(state))
        assert not send.call_args[0][1][2:25][index] >> bit & 1
