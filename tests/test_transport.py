"""Checks of the network layer: authentication, errors and discovery."""

from __future__ import annotations

import asyncio
import logging
import socket
import time
from unittest.mock import patch

import pytest

from custom_components.aircore.const import DEVICE_TYPE, INITIAL_IV, INITIAL_KEY
from custom_components.aircore.device import (
    AcAuthError,
    AcDevice,
    AcError,
    AcNoAnswerError,
    _aes,
    _Datagrams,
    _resolve,
    discover,
    probe,
)

from .data import HOST, MAC
from .fake_udp import FakeTransport

SESSION_ID = bytes([0x01, 0x02, 0x03, 0x04])
SESSION_KEY = bytes(range(0x10, 0x20))


def _reply(body: bytes, error: int = 0, key: bytes = INITIAL_KEY) -> bytes:
    """A device reply: a plain header and an encrypted body."""
    header = bytearray(0x38)
    header[0x22] = error & 0xFF
    header[0x23] = error >> 8
    return bytes(header) + _aes(key, INITIAL_IV, body, True)


def test_authenticate_keeps_session(udp) -> None:
    """Authentication saves the identifier and key issued by the device."""
    body = bytearray(0x14)
    body[0x00:0x04] = SESSION_ID
    body[0x04:0x14] = SESSION_KEY
    udp.replies = [(_reply(bytes(body)), (HOST, 80))]

    device = AcDevice(HOST, MAC)
    asyncio.run(device.authenticate())

    assert device.authenticated is True
    assert device._id == SESSION_ID
    assert device._key == SESSION_KEY
    assert udp.sent[0][1] == (HOST, 80)
    assert udp.closed == 1


def test_silent_device_is_an_error(udp) -> None:
    """A device that does not answer produces a readable error, not a timeout."""
    with pytest.raises(AcNoAnswerError, match=f"device {HOST} did not respond"):
        asyncio.run(AcDevice(HOST, MAC, timeout=0.05).authenticate())

    assert udp.closed == 1


def test_network_failure_is_reported_as_silence(udp) -> None:
    """No route to the unit is the unit not answering, not a crash of the poll.

    The operating system refuses to send when the network is down. Left as it was, the
    error passed every handler up to Home Assistant, which logged a traceback on each
    poll, and a command failing this way left the new value on screen.
    """
    udp.send_error = OSError(101, "Network is unreachable")
    device = AcDevice(HOST, MAC, timeout=0.1)

    with pytest.raises(AcNoAnswerError, match=r"cannot be reached: .*Network is unreachable"):
        asyncio.run(device.authenticate())

    assert udp.closed == 1


def test_name_that_does_not_resolve_is_reported_as_silence(udp) -> None:
    """A mistyped name is looked up off the event loop and ends as silence too."""
    failure = socket.gaierror(8, "nodename nor servname provided, or not known")

    with (
        patch("socket.getaddrinfo", side_effect=failure),
        pytest.raises(AcNoAnswerError, match=r"cannot be reached: .*nodename"),
    ):
        asyncio.run(AcDevice("unit.invalid", MAC, timeout=0.1).authenticate())

    assert udp.sent == []


def test_name_is_resolved_to_an_address() -> None:
    """A datagram goes to an address; a numeric one is taken as it is."""
    assert asyncio.run(_resolve(HOST, 80)) == (HOST, 80)
    assert asyncio.run(_resolve("255.255.255.255", 80)) == ("255.255.255.255", 80)
    assert asyncio.run(_resolve("localhost", 12414)) == ("127.0.0.1", 12414)


def test_truncated_reply_rejected(udp) -> None:
    """A reply shorter than the header is not decoded."""
    udp.replies = [(b"\x00" * 16, (HOST, 80))]

    with pytest.raises(AcError, match="reply too short"):
        asyncio.run(AcDevice(HOST, MAC).authenticate())


def test_device_error_code_reported(udp) -> None:
    """An error code in the header is reported as an authentication failure."""
    udp.replies = [(_reply(bytes(0x14), error=0xFFFD), (HOST, 80))]

    with pytest.raises(AcAuthError, match="0xfffd"):
        asyncio.run(AcDevice(HOST, MAC).authenticate())


def test_expired_session_is_renewed(udp) -> None:
    """A rejected request triggers re-authentication instead of an error.

    The device forgets the session after a restart or a long pause; without a retry
    every entity would go unavailable until Home Assistant is reloaded.
    """
    device = AcDevice(HOST, MAC)
    device._authenticated = True

    with (
        patch.object(
            device, "_send", side_effect=[AcAuthError("session expired"), b"payload"]
        ) as send,
        patch.object(device, "authenticate") as authenticate,
    ):
        answer = asyncio.run(device._request(b"data"))

    assert answer == b"payload"
    assert authenticate.await_count == 1
    assert send.await_count == 2


def test_discover_returns_only_air_conditioners(udp) -> None:
    """Other Broadlink gear on the network is filtered out of the results."""
    foreign = bytearray(0x40)
    foreign[0x34] = 0x10
    ours = bytearray(0x40)
    ours[0x34] = DEVICE_TYPE & 0xFF
    ours[0x35] = DEVICE_TYPE >> 8
    ours[0x3A:0x40] = bytes(reversed(bytes.fromhex(MAC)))

    udp.replies = [
        (bytes(foreign), ("192.0.2.20", 80)),
        (bytes(ours), (HOST, 80)),
        None,
    ]

    found = asyncio.run(discover(timeout=0.1, local_ip=HOST))

    assert found == [{"host": HOST, "mac": MAC, "devtype": DEVICE_TYPE}]
    assert udp.sent[0][1] == ("255.255.255.255", 80)
    assert udp.options == [(socket.SO_REUSEADDR, socket.SO_BROADCAST)]


def test_search_with_a_quiet_limit_stops_soon_after_the_last_reply(udp) -> None:
    """Somebody is waiting for the form: the full timeout is not sat out after a reply."""
    udp.replies = [(_hello(DEVICE_TYPE), (HOST, 80)), None]

    started = time.monotonic()
    found = asyncio.run(discover(timeout=6.0, local_ip=HOST, quiet=0.1))

    assert found == [{"host": HOST, "mac": MAC, "devtype": DEVICE_TYPE}]
    assert time.monotonic() - started < 3.0


def test_search_without_a_quiet_limit_listens_to_the_end(udp) -> None:
    """The background search has nobody waiting and gives slow units their full time."""
    udp.replies = [(_hello(DEVICE_TYPE), (HOST, 80)), None]

    started = time.monotonic()
    asyncio.run(discover(timeout=0.3, local_ip=HOST))

    assert time.monotonic() - started >= 0.29


def test_discover_survives_silent_network(udp) -> None:
    """When nobody answers, discovery returns an empty list rather than failing."""
    assert asyncio.run(discover(timeout=0.1, local_ip=HOST, attempts=1)) == []


def test_receive_error_during_a_search_is_raised(udp) -> None:
    """An error the socket reports while listening is not taken for silence."""

    class Failing(FakeTransport):
        def sendto(self, data: bytes, addr: tuple[str, int]) -> None:
            asyncio.get_running_loop().call_soon(
                self._datagrams.error_received, ConnectionResetError("reset")
            )

    async def failing_open(*options: int) -> tuple[FakeTransport, _Datagrams]:
        datagrams = _Datagrams()
        return Failing(udp, datagrams), datagrams

    with (
        patch("custom_components.aircore.device._udp_endpoint", failing_open),
        pytest.raises(ConnectionResetError),
    ):
        asyncio.run(discover(timeout=0.5, local_ip=HOST, attempts=1))


def _hello(devtype: int, mac: str = MAC) -> bytes:
    """A reply to the probe: the device names its type and MAC."""
    reply = bytearray(0x40)
    reply[0x34] = devtype & 0xFF
    reply[0x35] = devtype >> 8
    reply[0x3A:0x40] = bytes(reversed(bytes.fromhex(mac)))
    return bytes(reply)


def test_discover_asks_again_until_an_air_conditioner_answers(udp) -> None:
    """A round where only other Broadlink gear answered does not end the search."""
    udp.replies = [
        (_hello(0x2712, "00005e005301"), ("192.0.2.20", 80)),
        None,
        (_hello(DEVICE_TYPE), (HOST, 80)),
        None,
    ]

    found = asyncio.run(discover(timeout=0.1, local_ip=HOST))

    assert found == [{"host": HOST, "mac": MAC, "devtype": DEVICE_TYPE}]
    assert len(udp.sent) == 2


def test_discover_takes_air_conditioners_of_experimental_types(udp) -> None:
    """A multi-split answers with a type of its own and is found like any unit."""
    udp.replies = [
        (_hello(0x2712, "00005e005301"), ("192.0.2.20", 80)),
        (_hello(0x6245), (HOST, 80)),
        None,
    ]

    found = asyncio.run(discover(timeout=0.1, local_ip=HOST))

    assert found == [{"host": HOST, "mac": MAC, "devtype": 0x6245}]


def test_discover_leaves_units_of_the_intelligent_ac_app_alone(udp) -> None:
    """A TCL unit answers the same hello but is not decoded: the search ignores it."""
    udp.replies = [(_hello(0x507C), (HOST, 80)), None, (_hello(0x507A), (HOST, 80)), None]

    assert asyncio.run(discover(timeout=0.1, local_ip=HOST)) == []


def test_probe_is_aimed_at_one_address(udp) -> None:
    """The probe goes straight to the address and stops at the first reply."""
    udp.replies = [(_hello(DEVICE_TYPE), (HOST, 80)), (_hello(0x2712, "00005e005301"), (HOST, 80))]

    started = time.monotonic()
    with patch("custom_components.aircore.device._local_ip", return_value=HOST):
        found = asyncio.run(probe(HOST, timeout=5.0))

    assert found == {"host": HOST, "mac": MAC, "devtype": DEVICE_TYPE}
    assert udp.sent[0][1] == (HOST, 80)
    assert time.monotonic() - started < 3.0


def test_probe_returns_a_device_of_any_type(udp, caplog) -> None:
    """A foreign device is returned and logged with its type, not hidden as silence."""
    udp.replies = [(_hello(0x2712), (HOST, 80))]

    with (
        patch("custom_components.aircore.device._local_ip", return_value=HOST),
        caplog.at_level(logging.DEBUG, logger="custom_components.aircore.device"),
    ):
        found = asyncio.run(probe(HOST, timeout=0.1))

    assert found == {"host": HOST, "mac": MAC, "devtype": 0x2712}
    assert f"reply from {HOST}, MAC {MAC}, device type 0x2712" in caplog.text


def test_probe_reports_silence_in_the_log(udp, caplog) -> None:
    """No reply leaves a line in the log: it is the only trace of a failed attempt."""
    with (
        patch("custom_components.aircore.device._local_ip", return_value=HOST),
        caplog.at_level(logging.DEBUG, logger="custom_components.aircore.device"),
    ):
        found = asyncio.run(probe(HOST, timeout=0.1))

    assert found is None
    assert f"probe {HOST}: no reply on UDP port 80" in caplog.text


def test_probe_ignores_a_truncated_reply(udp) -> None:
    """A reply too short to carry a type and MAC is skipped, the wait goes on."""
    udp.replies = [
        (bytes(0x20), (HOST, 80)),
        (_hello(DEVICE_TYPE), (HOST, 80)),
    ]

    with patch("custom_components.aircore.device._local_ip", return_value=HOST):
        found = asyncio.run(probe(HOST, timeout=0.1))

    assert found == {"host": HOST, "mac": MAC, "devtype": DEVICE_TYPE}


def test_probe_survives_an_address_that_cannot_be_reached(udp, caplog) -> None:
    """An unroutable address is a silent one, not a crash of the form."""
    udp.send_error = OSError("No route to host")

    with (
        patch("custom_components.aircore.device._local_ip", return_value=HOST),
        caplog.at_level(logging.DEBUG, logger="custom_components.aircore.device"),
    ):
        found = asyncio.run(probe("192.0.2.30", timeout=0.1))

    assert found is None
    assert udp.closed == 1
    assert "probe 192.0.2.30: cannot send: No route to host" in caplog.text


def test_probe_survives_an_address_that_is_mistyped(udp, caplog) -> None:
    """A mistyped address is a silent one too, and nothing is sent."""
    failure = socket.gaierror(8, "nodename nor servname provided, or not known")

    with (
        patch("custom_components.aircore.device._local_ip", return_value=HOST),
        patch("socket.getaddrinfo", side_effect=failure),
        caplog.at_level(logging.DEBUG, logger="custom_components.aircore.device"),
    ):
        found = asyncio.run(probe("192.0.2.300", timeout=0.1))

    assert found is None
    assert udp.sent == []
    assert "probe 192.0.2.300: cannot send:" in caplog.text
