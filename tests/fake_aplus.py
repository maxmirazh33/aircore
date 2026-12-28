"""A newer AUX module that lives on the loopback interface.

It keeps the TCP server and the hello responder of the real module and checks what it
is sent the way the module firmware does: the session key, the checksum and the length
of every frame meant for the unit. The knobs reproduce what is not known about real
modules yet, so that the transport is proven against each possibility.
"""

from __future__ import annotations

import hashlib
import socket
import threading

from custom_components.aircore.aplus import (
    DATA,
    DETAILS,
    FIXED_SECRET,
    HELLO,
    PASSCODE,
    PLAIN_PASSCODE_REQUEST,
    REPLY,
    SESSION,
    decrypt,
    encrypt,
    pack,
    unpack,
)
from custom_components.aircore.device import checksum16

from .data import MAC, SENSOR_WORKING, STATE_SAMPLE

PASSCODE_VALUE = b"Zx9Qw7Er5T"
NAME = b"AC-898A"
READ = 0x02
SELECTOR_SETTINGS = 0x11


class FakeAplus:
    """A module on 127.0.0.1 with a TCP port and a UDP port of its own."""

    def __init__(self, mac: str = MAC, port: int = 0) -> None:
        self.mac = bytes.fromhex(mac)
        self.settings = bytes(STATE_SAMPLE)
        self.sensor = bytes(SENSOR_WORKING)
        self.reversed_mac = False
        self.echo = True
        self.mute = False
        self.push = 0
        self.garbage = False
        self.answer_hello = True
        self.passcode = PASSCODE_VALUE
        # Whether the module builds the session key from the fixed value, not the passcode;
        # or what else it builds it from, if anything.
        self.fixed_secret = False
        # Whether the module builds the session key from the value the firmware carries,
        # the one the client tries only as a last resort while adding.
        self.firmware_secret = False
        # Whether the module drops every frame of the unit that comes without a counter
        # of the session inside the encryption, the way the newer firmware is thought to.
        self.counted_required = False
        # Whether the frames of the unit come back under the type of the request itself,
        # the way the module answers them over Bluetooth.
        self.answer_under_request = False
        # What the module answers to the plain passcode request, if anything.
        self.plain_reply: bytes | None = None
        self.plain_hang_up = False
        # How many plain requests go unanswered before the module answers one.
        self.plain_silent = 0
        self.plain_asked = 0
        self.session_requests = 0
        # The secret every session request was built from, in the order they came.
        self.secrets: list[bytes] = []
        # The module hands its passcode out once after a power-up.
        self.passcode_ready = True
        # What the module tells about itself, if anything; and whether it holds the
        # answer to a passcode request back until the next message comes.
        self.details: bytes | None = None
        self.slow_passcode = False
        # Whether a new session is confirmed with "ok" under its key.
        self.confirm_session = False
        self._passcode_owed = 0
        self.asked = 0
        self.sessions = 0
        self.requests: list[bytes] = []

        self._key: bytes | None = None
        self._client: socket.socket | None = None
        self._tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._tcp.bind(("127.0.0.1", port))
        self._tcp.listen(2)
        self._tcp.settimeout(0.05)
        self._udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._udp.bind(("127.0.0.1", 0))
        self._udp.settimeout(0.05)
        self.host, self.port = self._tcp.getsockname()
        self.udp_port = self._udp.getsockname()[1]
        self._stop = threading.Event()
        self._threads = [
            threading.Thread(target=self._serve, name="fake-aplus", daemon=True),
            threading.Thread(target=self._greet, name="fake-aplus-hello", daemon=True),
        ]
        for thread in self._threads:
            thread.start()

    def close(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=1)
        self.hang_up()
        self._tcp.close()
        self._udp.close()

    def power_cycle(self) -> None:
        """Switched off and on at the mains: the passcode can be asked for once more."""
        self.hang_up()
        self.passcode_ready = True

    def pair_again(self) -> None:
        """Put through pairing anew: another passcode, handed out once."""
        self.passcode = b"N3wPa55c0d"
        self.power_cycle()

    def hang_up(self) -> None:
        """Drop the client the way the module drops an idle connection."""
        if self._client is not None:
            self._client.close()
            self._client = None

    def _greet(self) -> None:
        while not self._stop.is_set():
            try:
                packet, addr = self._udp.recvfrom(1024)
            except OSError:
                continue
            parsed = unpack(packet)
            if parsed is None or parsed[0] != HELLO or not self.answer_hello:
                continue
            body = bytes([0x01, 0x11, 0x10]) + bytes(4) + bytes([6]) + self.mac
            body += bytes([len(NAME)]) + NAME
            self._udp.sendto(pack(REPLY + HELLO, parsed[1], body), addr)

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                client, _ = self._tcp.accept()
            except OSError:
                continue
            client.settimeout(0.05)
            self._client, self._key, buffer = client, None, b""
            while not self._stop.is_set() and self._client is client:
                try:
                    chunk = client.recv(4096)
                except TimeoutError:
                    continue
                except OSError:
                    break
                if not chunk:
                    break
                buffer += chunk
                if buffer.startswith(PLAIN_PASSCODE_REQUEST):
                    buffer = buffer[len(PLAIN_PASSCODE_REQUEST) :]
                    self.plain_asked += 1
                    if self.plain_reply is not None and self.plain_asked > self.plain_silent:
                        client.sendall(self.plain_reply)
                    if self.plain_hang_up:
                        break
                while len(buffer) >= 4 and len(buffer) >= int.from_bytes(buffer[2:4], "little"):
                    length = int.from_bytes(buffer[2:4], "little")
                    message, buffer = buffer[:length], buffer[length:]
                    try:
                        self._handle(client, *unpack(message))
                    except OSError:
                        break
            client.close()

    def _handle(self, client: socket.socket, kind: int, serial: int, payload: bytes) -> None:
        if self._passcode_owed:
            self._hand_out_passcode(client, self._passcode_owed)
            self._passcode_owed = 0
        if kind == PASSCODE:
            self.asked += 1
            if self.passcode_ready:
                self.passcode_ready = False
                if self.slow_passcode:
                    self._passcode_owed = serial
                else:
                    self._hand_out_passcode(client, serial)
        elif kind == DETAILS and self.details is not None:
            client.sendall(pack(REPLY + DETAILS, serial, self.details))
        elif kind == SESSION:
            self.session_requests += 1
            address = self.mac[::-1] if self.reversed_mac else self.mac
            # A passcode the client cannot guess, for a module that refuses its key;
            # the value of the firmware, for a module that takes it only.
            if self.firmware_secret:
                secret = FIXED_SECRET
            elif self.fixed_secret:
                secret = b"not a key the client tries"
            else:
                secret = self.passcode
            self.secrets.append(secret)
            key = decrypt(hashlib.md5(secret + address).digest(), payload[:32])
            # A key that does not check out is wiped; the module says nothing either way.
            valid = key is not None and hashlib.md5(key).digest() == payload[32:48]
            self._key = key if valid else None
            self.sessions += valid
            if valid and self.confirm_session:
                client.sendall(pack(REPLY + SESSION, serial, encrypt(key, b"ok")))
        elif kind == DATA and self._key is not None:
            frame = decrypt(self._key, payload)
            if frame is None:
                return
            # A module that counts its frames takes the counter ahead of the frame of
            # the unit, and counts its way back the same way.
            counted = self.counted_required
            body = frame[2:] if counted else frame
            if not self._acceptable(body):
                return
            self.requests.append(body)
            if self.garbage:
                client.sendall(b"not a message at all")
                return
            if self.mute:
                return
            if self.push:
                # What the module sends of its own accord: a notice of another type and
                # a frame of the unit nobody asked for.
                self.push -= 1
                client.sendall(pack(REPLY + 12, 0, b"notice"))
                client.sendall(pack(REPLY + DATA, 0, encrypt(self._key, b"not a frame")))
                client.sendall(pack(REPLY + DATA, 0, encrypt(self._key, self.sensor)))
            answer = self._answer(body)
            if counted:
                answer = frame[:2] + answer
            kind_back = DATA if self.answer_under_request else REPLY + DATA
            client.sendall(pack(kind_back, serial if self.echo else 0, encrypt(self._key, answer)))

    def _hand_out_passcode(self, client: socket.socket, serial: int) -> None:
        client.sendall(pack(REPLY + PASSCODE, serial, bytes([len(self.passcode)]) + self.passcode))

    @staticmethod
    def _acceptable(frame: bytes) -> bool:
        """The three checks the module makes before a frame goes to the unit."""
        if len(frame) < 10 or frame[:2] != b"\xbb\x00":
            return False
        if checksum16(frame[:-2]) != int.from_bytes(frame[-2:], "big"):
            return False
        return int.from_bytes(frame[6:8], "little") + 10 == len(frame)

    def _answer(self, frame: bytes) -> bytes:
        if frame[0x06] == READ:
            return self.settings if frame[0x08] == SELECTOR_SETTINGS else self.sensor
        settings = bytearray(frame)
        settings[0x02] = 0x07
        settings[0x09] = SELECTOR_SETTINGS
        self.settings = bytes(settings)
        return self.settings


def plain_reply(passcode: bytes, command: int = 7) -> bytes:
    """The answer of a module to the plain passcode request."""
    return (
        bytes.fromhex("00000003")
        + bytes([4 + len(passcode), 0])
        + command.to_bytes(2, "big")
        + len(passcode).to_bytes(2, "big")
        + passcode
    )
