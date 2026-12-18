"""The transport of the newer AUX modules, end to end against a module on loopback.

A session lives on the connection, and the connection on the event loop that opened it,
so every test runs its whole story in one loop and closes its devices before the loop
ends.
"""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine
import logging
import socket
import time
from typing import Any
from unittest.mock import patch

import pytest

from custom_components.aircore.aplus import (
    DATA,
    FIXED_SECRET,
    HELLO_PORT,
    REPLY,
    SETTINGS_REQUEST,
    AcPasscodeError,
    AplusAcDevice,
    _hello_replies,
    _neighbour_mac,
    crc16,
    decrypt,
    discover,
    encrypt,
    make_device,
    pack,
    probe,
    unpack,
)
from custom_components.aircore.const import APLUS_PORT, DEFAULT_PORT, MODE_HEAT
from custom_components.aircore.device import (
    AcAuthError,
    AcDevice,
    AcError,
    AcNoAnswerError,
    AcState,
)

from .data import HOST, MAC, SENSOR_WORKING, STATE_SAMPLE
from .fake_aplus import PASSCODE_VALUE, FakeAplus, plain_reply

pytestmark = pytest.mark.usefixtures("socket_enabled")


@pytest.fixture(autouse=True)
def no_retry_pause(monkeypatch):
    monkeypatch.setattr("custom_components.aircore.device.RETRY_PAUSE", 0)


@pytest.fixture
def module():
    fake = FakeAplus()
    yield fake
    fake.close()


@pytest.fixture
def device(module):
    return AplusAcDevice(module.host, MAC, module.port, timeout=0.3)


def _run(story: Coroutine[Any, Any, Any], *devices: AcDevice) -> Any:
    """Run a story in an event loop of its own; the connections close inside it."""

    async def closing() -> Any:
        try:
            return await story
        finally:
            for device in devices:
                device.close()

    return asyncio.run(closing())


def test_message_layout_matches_the_module() -> None:
    """A frame the module firmware accepted when it was run against this code."""
    message = pack(5, 1)
    assert message == bytes.fromhex("a5a50a0005000100") + crc16(message[:-2]).to_bytes(2, "big")
    assert crc16(b"123456789") == 0x29B1
    assert unpack(pack(11, 7, b"data")) == (11, 7, b"data")


@pytest.mark.parametrize(
    "damaged",
    [
        b"",
        b"\xa5\xa5\x0a\x00",
        pack(5, 1)[:-1] + b"\x00",
        b"\x5a" + pack(5, 1)[1:],
        pack(5, 1) + b"!",
    ],
)
def test_damaged_message_is_refused(damaged: bytes) -> None:
    assert unpack(damaged) is None


def test_wrong_key_is_told_from_the_right_one() -> None:
    secret = encrypt(bytes(16), b"frame for the unit")
    assert decrypt(bytes(16), secret) == b"frame for the unit"
    assert decrypt(bytes(range(16)), secret) is None
    assert decrypt(bytes(16), b"short") is None
    assert decrypt(bytes(16), b"") is None


def test_state_is_read_through_a_session(module, device) -> None:
    """The unit behind the module is read with the requests the older transport sends."""

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert await device.read_sensor() == SENSOR_WORKING
        assert module.sessions == 1
        assert module.requests[-1] == bytes.fromhex("bb0006800000020021011b7e")
        assert device.authenticated
        assert device.transport == "aplus"

    _run(story(), device)


def test_mac_in_the_other_byte_order(module, device) -> None:
    """Which way round the module keeps its MAC is found out, then remembered."""
    module.reversed_mac = True

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        device.close()
        assert await device.read_state() == STATE_SAMPLE
        assert module.sessions == 2

    _run(story(), device)


def test_settings_reach_the_unit(module, device) -> None:
    async def story() -> None:
        state = device.parse_state(await device.read_state(), AcState())
        state.power = True
        state.target_temperature = 22.0
        await device.write_state(state)
        after = device.parse_state(await device.read_state(), AcState())
        assert after.power is True
        assert after.target_temperature == 22.0

    _run(story(), device)


def test_session_is_reopened_after_the_module_hangs_up(module, device) -> None:
    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        module.hang_up()
        assert await device.read_state() == STATE_SAMPLE
        assert module.sessions == 2

    _run(story(), device)


def test_module_that_does_not_repeat_serial_numbers(module, device) -> None:
    module.echo = False

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert await device.read_sensor() == SENSOR_WORKING

    _run(story(), device)


def test_frame_sent_unasked_is_not_taken_for_the_answer(module, device) -> None:
    """A status frame the module pushes to every client arrives ahead of the answer."""

    async def story() -> None:
        await device.authenticate()
        module.push = 1
        assert await device.read_state() == STATE_SAMPLE

    _run(story(), device)


def test_frame_that_came_unasked_before_the_request_is_thrown_away(module, device) -> None:
    """What the module pushed while nobody asked is not read as the next answer.

    The stale frame even carries the serial number the request is about to get.
    """

    async def story() -> None:
        await device.authenticate()
        assert device._link is not None
        stale = encrypt(device._session_key, SENSOR_WORKING)
        device._link.data_received(pack(REPLY + DATA, device._serial % 0xFFFF + 1, stale))
        assert await device._exchange(SETTINGS_REQUEST, 0.3) == STATE_SAMPLE

    _run(story(), device)


def test_frame_the_loop_has_not_read_yet_is_thrown_away_too(module, device) -> None:
    """A frame waiting in the system unread is no answer either, even without serials."""
    module.echo = False

    async def story() -> None:
        await device.authenticate()
        assert device._echoes_serial is False
        assert module._client is not None
        assert module._key is not None
        module._client.sendall(pack(REPLY + DATA, 0, encrypt(module._key, SENSOR_WORKING)))
        # The loop is held while the frame arrives, so nothing has read it in yet.
        time.sleep(0.1)  # noqa: ASYNC251
        assert await device._exchange(SETTINGS_REQUEST, 0.3) == STATE_SAMPLE

    _run(story(), device)


def test_unit_that_stays_silent_is_reported(module, device) -> None:
    """The passcode comes, the settings do not: the session or the unit is of another kind."""
    module.mute = True

    async def story() -> None:
        with pytest.raises(AcAuthError, match="answered no settings request"):
            await device.authenticate()
        assert not device.authenticated
        assert device.passcode == PASSCODE_VALUE

    _run(story(), device)


def test_silence_in_the_middle_of_a_session(module, device) -> None:
    async def story() -> None:
        await device.authenticate()
        module.mute = True
        with pytest.raises(AcError):
            await device.read_state()
        module.mute = False
        assert await device.read_state() == STATE_SAMPLE

    _run(story(), device)


def test_bytes_that_are_not_a_message(module, device) -> None:
    async def story() -> None:
        await device.authenticate()
        module.garbage = True
        with pytest.raises(AcError):
            await device.read_state()
        assert not device.authenticated

    _run(story(), device)


def test_connection_broken_by_the_module(module, device) -> None:
    """A connection the module resets is a lost session, opened again on the next request."""

    async def story() -> None:
        await device.authenticate()
        assert device._link is not None
        device._link.connection_lost(ConnectionResetError("reset by peer"))
        with pytest.raises(AcAuthError, match="lost: reset by peer"):
            await device._exchange(b"\xbb", 0.3)
        assert not device.authenticated
        assert await device.read_state() == STATE_SAMPLE

    _run(story(), device)


def test_passcode_is_handed_out_once(module, device) -> None:
    """Who comes second gets silence; who kept the passcode does not have to ask."""
    late = AplusAcDevice(module.host, MAC, module.port, timeout=0.3)
    keeper = AplusAcDevice(module.host, MAC, module.port, timeout=0.3, passcode=PASSCODE_VALUE)

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert device.passcode == PASSCODE_VALUE
        device.close()

        with pytest.raises(AcPasscodeError, match="did not hand out its passcode"):
            await late.authenticate()
        late.close()

        asked = module.asked
        assert await keeper.read_state() == STATE_SAMPLE
        assert module.asked == asked

    _run(story(), device, late, keeper)


def test_withheld_passcode_is_not_asked_for_again_at_once(module, device) -> None:
    """The module will not change its mind in a second: one request, no retries."""
    module.passcode_ready = False

    async def story() -> None:
        with pytest.raises(AcPasscodeError):
            await device.read_state()

    _run(story(), device)
    assert module.asked == 1


def test_withheld_passcode_does_not_retry_a_command(module, device) -> None:
    """A command meets the same silence and gives up as fast."""
    module.passcode_ready = False

    async def story() -> None:
        with pytest.raises(AcPasscodeError):
            await device.write_state(AcState())

    _run(story(), device)
    assert module.asked == 1


def test_withheld_passcode_leaves_a_trace_for_a_report(module, device, caplog) -> None:
    """The silence and what the module says about itself end up in the debug log."""
    module.passcode_ready = False
    module.details = bytes.fromhex("0102030405")
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        with pytest.raises(AcPasscodeError):
            await device.authenticate()

    _run(story(), device)

    assert "asking for the passcode" in caplog.text
    assert "no answer to the passcode request" in caplog.text
    assert "message of type 0x1008: 0102030405" in caplog.text


def test_silent_module_without_details(module, device, caplog) -> None:
    module.passcode_ready = False
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        with pytest.raises(AcPasscodeError):
            await device.authenticate()

    _run(story(), device)

    assert "no answer to the details request either" in caplog.text


def test_late_passcode_is_taken_and_not_logged(module, device, caplog) -> None:
    """A passcode that comes after the wait is used; its value stays out of the log."""
    module.slow_passcode = True
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE

    _run(story(), device)

    assert device.passcode == PASSCODE_VALUE
    assert "the passcode came late" in caplog.text
    assert PASSCODE_VALUE.hex() not in caplog.text
    assert PASSCODE_VALUE.decode() not in caplog.text


def test_power_cycle_makes_the_passcode_available_again(module, device) -> None:
    late = AplusAcDevice(module.host, MAC, module.port, timeout=0.3)

    async def story() -> None:
        await device.authenticate()
        device.close()
        module.power_cycle()
        assert await late.read_state() == STATE_SAMPLE

    _run(story(), device, late)


def test_module_paired_again_gets_a_new_passcode(module, device) -> None:
    """The kept passcode stops working; the module is ready to hand out the new one."""

    async def story() -> None:
        await device.authenticate()
        module.pair_again()
        assert await device.read_state() == STATE_SAMPLE
        assert device.passcode == module.passcode != PASSCODE_VALUE

    _run(story(), device)


def test_wrong_passcode_and_nothing_to_replace_it(module, device) -> None:
    stranger = AplusAcDevice(module.host, MAC, module.port, timeout=0.3, passcode=b"0123456789")

    async def story() -> None:
        await device.authenticate()
        device.close()
        with pytest.raises(AcAuthError, match="answered no settings request"):
            await stranger.authenticate()
        assert stranger.passcode == b"0123456789"

    _run(story(), device, stranger)


def test_answer_of_a_real_unit() -> None:
    """The first frame a unit with a newer module ever sent to this integration."""
    frame = bytes.fromhex("bb00070000010f0001115b28306000800000200000000081e4")
    state = AcDevice("192.0.2.1", MAC).parse_state(frame, AcState())
    assert state.power is True
    assert state.mode == MODE_HEAT
    assert state.target_temperature == 19.0


def test_nothing_listens(module) -> None:
    port = module.port
    module.close()
    unit = AplusAcDevice("127.0.0.1", MAC, port, timeout=0.3)
    with pytest.raises(AcNoAnswerError, match="TCP port"):
        _run(unit.authenticate(), unit)


def test_connection_that_is_not_taken_in_time() -> None:
    """A port that neither takes nor refuses the connection is silence, worded as such."""

    async def never_connects(*args: Any, **kwargs: Any) -> None:
        await asyncio.sleep(10)

    unit = AplusAcDevice(HOST, MAC, APLUS_PORT, timeout=0.05)
    with (
        patch("asyncio.BaseEventLoop.create_connection", never_connects),
        pytest.raises(AcNoAnswerError, match=f"TCP port {APLUS_PORT}: timed out"),
    ):
        _run(unit.authenticate(), unit)


def test_firmware_version_is_not_asked(device) -> None:
    with pytest.raises(AcError):
        _run(device.read_firmware_version(), device)


def test_module_tells_its_mac(module) -> None:
    found = asyncio.run(probe(module.host, 0.3, module.port, (module.udp_port,)))
    assert found == {"host": module.host, "mac": MAC, "port": APLUS_PORT}


def test_module_that_keeps_its_mac_to_itself(module) -> None:
    module.answer_hello = False
    found = asyncio.run(probe(module.host, 0.2, module.port, (module.udp_port,)))
    assert found is not None
    assert found["mac"] is None


def test_address_without_a_module(module) -> None:
    port = module.port
    module.close()
    assert asyncio.run(probe("127.0.0.1", 0.2, port, ())) is None


def test_reply_of_another_kind_is_not_a_module() -> None:
    """Something else answering on the port is not mistaken for a module."""
    other = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    other.bind(("127.0.0.1", 0))
    try:
        assert asyncio.run(discover(0.1, (other.getsockname()[1],))) == []
    finally:
        other.close()


def test_hello_that_cannot_be_sent(caplog) -> None:
    """A hello that does not go out is logged, and the wait for answers still runs."""
    caplog.set_level("DEBUG", logger="custom_components.aircore")
    failure = socket.gaierror(8, "nodename nor servname provided, or not known")

    with patch("socket.getaddrinfo", side_effect=failure):
        assert asyncio.run(_hello_replies("unit.invalid", 0.05, (HELLO_PORT,))) == []

    assert f"hello unit.invalid:{HELLO_PORT}: cannot send:" in caplog.text


def test_mac_from_the_neighbour_table(tmp_path) -> None:
    table = tmp_path / "arp"
    table.write_text(
        "IP address       HW type     Flags       HW address            Mask     Device\n"
        "192.0.2.11       0x1         0x0         00:00:00:00:00:00     *        eth0\n"
        f"{HOST}       0x1         0x2         00:00:5E:00:53:AF     *        eth0\n"
    )
    assert _neighbour_mac(HOST, str(table)) == MAC
    assert _neighbour_mac("192.0.2.11", str(table)) is None
    assert _neighbour_mac(HOST, str(tmp_path / "missing")) is None


def test_port_tells_the_kind_of_module() -> None:
    assert type(make_device(HOST, MAC, DEFAULT_PORT)) is AcDevice
    assert type(make_device(HOST, MAC, APLUS_PORT)) is AplusAcDevice
    assert make_device(HOST, MAC).transport == "broadlink"


def test_session_confirmed_by_the_module_is_logged(module, device, caplog) -> None:
    module.confirm_session = True
    caplog.set_level(logging.DEBUG, logger="custom_components.aircore.aplus")

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE

    _run(story(), device)
    assert "session confirmed by the module" in caplog.text


def test_passcode_longer_than_ten_is_also_tried_cut_to_ten(module, device) -> None:
    """A passcode is ten characters; one that came longer is also tried cut to ten."""
    device.passcode = module.passcode + b"XY"

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert module.sessions == 1

    _run(story(), device)


def test_working_passcode_is_the_only_key_tried(module, device) -> None:
    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert module.session_requests == 1

    _run(story(), device)


def test_fixed_key_opens_a_session_the_passcode_does_not(module, caplog) -> None:
    """A module that takes the fixed value instead of the passcode it gave the cloud."""
    module.fixed_secret = True
    module.reversed_mac = True
    module.passcode_ready = False
    device = AplusAcDevice(
        module.host, MAC, module.port, timeout=0.3, passcode=PASSCODE_VALUE, searching=True
    )
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert module.sessions == 1
        assert device.passcode == FIXED_SECRET
        assert "session open with the fixed key, kept in place of the passcode" in caplog.text

    _run(story(), device)


def test_secret_that_worked_is_tried_first(module) -> None:
    module.fixed_secret = True
    module.passcode_ready = False
    device = AplusAcDevice(
        module.host, MAC, module.port, timeout=0.3, passcode=PASSCODE_VALUE, searching=True
    )

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        tried = module.session_requests
        module.hang_up()
        assert await device.read_state() == STATE_SAMPLE
        assert module.session_requests == tried + 1
        assert module.sessions == 2

    _run(story(), device)


@pytest.mark.parametrize(
    ("secret", "name"),
    [(bytes(10), "ten zero bytes"), (b"", "no passcode at all")],
)
def test_module_that_lost_its_passcode(module, caplog, secret, name) -> None:
    """A module that cannot read its passcode builds the key from zeros or from nothing."""
    module.session_secret = secret
    module.passcode_ready = False
    device = AplusAcDevice(
        module.host, MAC, module.port, timeout=0.3, passcode=PASSCODE_VALUE, searching=True
    )
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert device.passcode == secret
        assert f"session open with {name}, kept in place of the passcode" in caplog.text
        tried = module.session_requests
        module.hang_up()
        assert await device.read_state() == STATE_SAMPLE
        assert module.session_requests == tried + 1

    _run(story(), device)


def test_module_handing_out_a_new_passcode_after_a_fallback(module) -> None:
    """A fallback that stops working gives way to the passcode the module hands out."""
    module.fixed_secret = True
    module.passcode_ready = False
    device = AplusAcDevice(
        module.host, MAC, module.port, timeout=0.3, passcode=PASSCODE_VALUE, searching=True
    )

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        module.fixed_secret = False
        module.pair_again()
        module.hang_up()
        assert await device.read_state() == STATE_SAMPLE
        assert device.passcode == module.passcode

    _run(story(), device)


def test_key_from_the_cloud_opens_a_session_and_takes_the_passcode_place(module, caplog) -> None:
    module.passcode = b"k3y-of-the-module"
    module.passcode_ready = False
    device = AplusAcDevice(
        module.host,
        MAC,
        module.port,
        timeout=0.3,
        passcode=PASSCODE_VALUE,
        spare_keys=(("productKey", b"wrong"), ("devKey", b"k3y-of-the-module")),
    )
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert device.passcode == b"k3y-of-the-module"
        assert device.spare_keys == ()
        assert "session open with the field devKey, kept as the passcode" in caplog.text
        tried = module.session_requests
        module.hang_up()
        assert await device.read_state() == STATE_SAMPLE
        assert module.session_requests == tried + 1

    _run(story(), device)


def test_keys_from_the_cloud_come_after_the_passcode(module) -> None:
    device = AplusAcDevice(
        module.host,
        MAC,
        module.port,
        timeout=0.3,
        passcode=PASSCODE_VALUE,
        spare_keys=(("devKey", b"k3y"),),
    )

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert module.session_requests == 1
        assert device.passcode == PASSCODE_VALUE

    _run(story(), device)


def test_make_device_hands_the_keys_to_a_newer_module() -> None:
    device = make_device(HOST, MAC, APLUS_PORT, spare_keys=(("devKey", b"k3y"),))
    assert isinstance(device, AplusAcDevice)
    assert device.spare_keys == (("devKey", b"k3y"),)


def test_plain_request_gives_the_passcode_the_framed_one_keeps_back(module, caplog) -> None:
    """The passcode from the cloud is turned down, the module hands out its own plainly."""
    module.passcode = b"L0calPa55X"
    module.passcode_ready = False
    module.plain_reply = plain_reply(b"L0calPa55X")
    device = AplusAcDevice(
        module.host, MAC, module.port, timeout=0.3, passcode=PASSCODE_VALUE, searching=True
    )
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert device.passcode == b"L0calPa55X"
        assert "passcode of 10 bytes from the plain request" in caplog.text
        assert "L0calPa55X" not in caplog.text

    _run(story(), device)


def test_plain_request_when_there_is_no_passcode_yet(module) -> None:
    module.passcode_ready = False
    module.plain_reply = plain_reply(PASSCODE_VALUE)

    async def story(device) -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert device.passcode == PASSCODE_VALUE

    device = AplusAcDevice(module.host, MAC, module.port, timeout=0.3, searching=True)
    _run(story(device), device)


@pytest.mark.parametrize(
    "reply",
    [plain_reply(PASSCODE_VALUE, command=8), plain_reply(b""), b"\x00\x01\x02"],
)
def test_plain_reply_not_understood_is_no_passcode(module, device, reply, caplog) -> None:
    device.searching = True
    module.passcode_ready = False
    module.plain_reply = reply
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        with pytest.raises(AcPasscodeError):
            await device.authenticate()

    _run(story(), device)
    assert "plain passcode" in caplog.text


def test_plain_request_the_module_hangs_up_on(module, device, caplog) -> None:
    device.searching = True
    module.passcode_ready = False
    module.plain_hang_up = True
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        with pytest.raises(AcPasscodeError):
            await device.authenticate()

    _run(story(), device)
    assert "no answer to the plain passcode request" in caplog.text


def test_plain_request_without_a_connection(module, device, caplog) -> None:
    device.searching = True
    module.passcode_ready = False
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        await device._connect()
        with (
            patch("custom_components.aircore.aplus._open_link", side_effect=OSError("refused")),
            pytest.raises(AcPasscodeError),
        ):
            await device._ask_passcode()

    _run(story(), device)
    assert "no connection for the plain passcode request" in caplog.text


def test_fallback_kept_as_the_passcode_is_not_tried_twice(module, device) -> None:
    device.searching = True
    module.passcode_ready = False
    device.passcode = FIXED_SECRET

    async def story() -> None:
        with pytest.raises(AcAuthError, match="answered no settings request"):
            await device.authenticate()
        # The fixed key as the passcode, both byte orders; then zeros and nothing, both.
        assert module.session_requests == 6

    _run(story(), device)


def test_plain_request_answered_with_a_framed_passcode(module, device) -> None:
    device.searching = True
    module.passcode_ready = False
    module.plain_reply = pack(REPLY + 5, 0, bytes([len(PASSCODE_VALUE)]) + PASSCODE_VALUE)

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert device.passcode == PASSCODE_VALUE

    _run(story(), device)


@pytest.mark.parametrize("reply", [pack(REPLY + 8, 0, b"\x01\x02"), pack(REPLY + 5, 0, b"\x09ab")])
def test_framed_plain_reply_not_understood(module, device, reply, caplog) -> None:
    device.searching = True
    module.passcode_ready = False
    module.plain_reply = reply
    caplog.set_level("DEBUG", logger="custom_components.aircore")

    async def story() -> None:
        with pytest.raises(AcPasscodeError):
            await device.authenticate()

    _run(story(), device)
    assert "framed answer to the plain passcode request not understood" in caplog.text


def test_plain_request_is_asked_again_when_unanswered(module, device) -> None:
    device.searching = True
    module.passcode_ready = False
    module.plain_silent = 2
    module.plain_reply = plain_reply(PASSCODE_VALUE)

    async def story() -> None:
        assert await device.read_state() == STATE_SAMPLE
        assert module.plain_asked == 3

    _run(story(), device)


def test_polling_keeps_to_the_passcode(module, device) -> None:
    """A unit that is added does not try the other ways while it is polled."""
    module.passcode_ready = False
    module.fixed_secret = True
    module.plain_reply = plain_reply(PASSCODE_VALUE)

    async def story() -> None:
        with pytest.raises(AcAuthError):
            await device.authenticate()
        assert module.plain_asked == 0
        assert module.session_requests == 0

    _run(story(), device)


def test_polling_with_a_kept_passcode_tries_nothing_else(module) -> None:
    module.passcode_ready = False
    module.fixed_secret = True
    module.plain_reply = plain_reply(PASSCODE_VALUE)
    device = AplusAcDevice(module.host, MAC, module.port, timeout=0.3, passcode=PASSCODE_VALUE)

    async def story() -> None:
        with pytest.raises(AcAuthError, match="answered no settings request"):
            await device.authenticate()
        assert module.plain_asked == 0
        # The kept passcode, the MAC both ways; nothing more.
        assert module.session_requests == 2

    _run(story(), device)
