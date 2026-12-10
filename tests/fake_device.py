"""An air conditioner that lives on the loopback interface.

It speaks the same protocol as the real unit, over real UDP sockets and with real
encryption, so the transport is exercised end to end instead of being replaced by a
mock. The knobs reproduce what real units do on a bad day: a lost packet, a unit busy
with another request, a late reply to the previous request, a session forgotten after a
power cut.
"""

from __future__ import annotations

import socket
import threading

from custom_components.aircore.const import DEVICE_TYPE, INITIAL_IV, INITIAL_KEY
from custom_components.aircore.device import _aes

from .data import MAC, SENSOR_WORKING, STATE_SAMPLE

SESSION_ID = bytes([0x01, 0x02, 0x03, 0x04])
SESSION_KEY = bytes(range(0x10, 0x20))

COMMAND_HELLO = 0x06
COMMAND_AUTH = 0x65
COMMAND_DATA = 0x6A
ERROR_NO_SESSION = 0xFFF9
READ = 0x02
REQUEST_FIRMWARE = 0x68
FIRMWARE_VERSION = 10012
SELECTOR_SETTINGS = 0x11
SELECTOR_SENSOR = 0x21


def _header(error: int = 0) -> bytes:
    header = bytearray(0x38)
    header[0x22] = error & 0xFF
    header[0x23] = error >> 8
    return bytes(header)


class FakeAc:
    """A unit on 127.0.0.1 answering on a port of its own."""

    def __init__(self, mac: str = MAC, devtype: int = DEVICE_TYPE) -> None:
        self.mac = mac
        self.devtype = devtype
        self.settings = bytes(STATE_SAMPLE)
        self.sensor = bytes(SENSOR_WORKING)
        self.firmware: int | None = FIRMWARE_VERSION
        self.has_session = False
        self.drop = 0
        self.busy = 0
        self.late = 0
        self.canned: list[bytes] = []
        self.commands: list[int] = []
        # The device type each packet of a session carried in its header.
        self.header_types: list[int] = []

        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.settimeout(0.05)
        self.host, self.port = self._sock.getsockname()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, name="fake-ac", daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        self._thread.join()
        self._sock.close()

    def forget_session(self) -> None:
        """What a power cut does: the key issued earlier is no longer accepted."""
        self.has_session = False

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                packet, sender = self._sock.recvfrom(2048)
            except TimeoutError:
                continue
            reply = self._handle(packet)
            if reply is not None:
                self._sock.sendto(reply, sender)

    def _handle(self, packet: bytes) -> bytes | None:
        if len(packet) == 0x30 and packet[0x26] == COMMAND_HELLO:
            self.commands.append(COMMAND_HELLO)
            return self._hello()
        if len(packet) < 0x38:
            return None

        command = packet[0x26]
        self.commands.append(command)
        self.header_types.append(packet[0x24] | packet[0x25] << 8)
        if self.drop:
            self.drop -= 1
            return None
        if self.canned:
            return self.canned.pop(0)

        if command == COMMAND_AUTH:
            self.has_session = True
            return _header() + _aes(INITIAL_KEY, INITIAL_IV, SESSION_ID + SESSION_KEY, True)
        if command != COMMAND_DATA:
            return None
        if not self.has_session or packet[0x30:0x34] != SESSION_ID:
            return _header(ERROR_NO_SESSION)

        body = _aes(SESSION_KEY, INITIAL_IV, packet[0x38:], False)
        if body[0] == REQUEST_FIRMWARE:
            # The module answers this one itself; a module that does not know the
            # request stays silent.
            if self.firmware is None:
                return None
            answer = bytearray(16)
            answer[0] = REQUEST_FIRMWARE
            answer[4] = self.firmware & 0xFF
            answer[5] = self.firmware >> 8
            return _header() + _aes(SESSION_KEY, INITIAL_IV, bytes(answer), True)
        request = body[2 : body[0]]
        return _header() + _aes(SESSION_KEY, INITIAL_IV, self._answer(request), True)

    def _hello(self) -> bytes:
        reply = bytearray(0x80)
        reply[0x34] = self.devtype & 0xFF
        reply[0x35] = self.devtype >> 8
        reply[0x3A:0x40] = bytes(reversed(bytes.fromhex(self.mac)))
        return bytes(reply)

    def _answer(self, request: bytes) -> bytes:
        if self.busy:
            self.busy -= 1
            return bytes(40)

        if request[0x06] == READ:
            selector = request[0x08]
            if self.late:
                self.late -= 1
                selector = SELECTOR_SENSOR if selector == SELECTOR_SETTINGS else SELECTOR_SETTINGS
            data = self.settings if selector == SELECTOR_SETTINGS else self.sensor
            return bytes([len(data) + 2, 0]) + data

        settings = bytearray(request)
        settings[0x02] = 0x07
        settings[0x09] = SELECTOR_SETTINGS
        self.settings = bytes(settings)
        return bytes(16)
