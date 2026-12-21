"""Local transport of the newer AUX WiFi modules.

Units sold in the last few years carry a module (firmware 52xxx and 62xxx) that no
longer speaks the Broadlink protocol on UDP port 80. It keeps a TCP server on port
12416 instead. The air conditioner behind it is the same: the frames that travel to its
board are the ones the older modules carry, so only the road to the unit differs and
everything about decoding its state is inherited.

The vendor documents none of this and its own app talks to these modules through the
cloud. The message layout and the session handshake were read out of the module
firmware and checked by running its own routines against the code below, then against
a real unit; few units have been tried so far, so every step is logged.

A message is `a5 a5`, the total length, a type and a serial number (all little-endian
16-bit), the payload, and a CRC-16 of everything before it (big-endian). The module
answers a request of type N with type 0x1000 + N.

A session is opened with a key made of the passcode of the module and its MAC: the
client picks a session key, sends it encrypted with that key, and from then on frames
for the unit travel encrypted with the session key.

The passcode is the catch. The module hands it out to whoever asks on the local
network, but only once: after it is powered on (firmware 52xxx) or only after it is set
up (firmware 62xxx and the modules of the AUX Home app, which keeps it in its cloud).
Some firmware also makes a new one when the module is set up again. Whoever asks a
second time gets silence. So the passcode is taken when the unit is added and kept with
the entry; it is asked for again only when there is none or the kept one stopped
working.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import hashlib
import logging
import os
import socket
from typing import TypedDict, cast

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from .const import APLUS_PORT, DEFAULT_PORT, DEVICE_TYPE, MANUAL_PROBE_TIMEOUT
from .device import (
    AcAuthError,
    AcDevice,
    AcError,
    AcNoAnswerError,
    Found,
    _resolve,
    _udp_endpoint,
)

_LOGGER = logging.getLogger(__name__)

MAGIC = b"\xa5\xa5"
REPLY = 0x1000
HELLO = 2
PASSCODE = 5
SESSION = 7
DETAILS = 8
DATA = 11

# The module takes a hello on this UDP port and answers from another socket of its own,
# so the answer does not get through a firewall that only lets replies back in.
HELLO_PORT = 12414
MAX_MESSAGE = 4096
# A session is confirmed by reading the settings, the same request the polling sends.
SETTINGS_REQUEST = bytes.fromhex("bb0006800000020011012b7e")
SESSION_TIMEOUT = 3.0
# The length of a passcode; a longer one is also tried cut to this.
MAX_PASSCODE = 10
# The module also hands its passcode out to a request of eight plain bytes on the same
# TCP port, outside the framed messages. The answer: a 4-byte header, a length, a flag,
# the command 7 (big-endian), the length of the passcode (big-endian) and the passcode;
# or the framed answer to a passcode request.
PLAIN_PASSCODE_REQUEST = bytes.fromhex("0000000303000006")
# A value the firmware of the newer modules carries instead of a passcode. The
# Bluetooth road builds the guard of its session from it, so a module that counts its
# frames may build the key of the network session from it too. Tried only while a unit
# is added, after the passcode.
FIXED_SECRET = bytes.fromhex("31e6f76259c08feb78e0")
PLAIN_PASSCODE_REPLY = 7
PLAIN_HEADER = 10
PLAIN_ATTEMPTS = 3
DISCOVERY_TIMEOUT = 3.0


class AcSessionLost(AcAuthError):
    """The module closed the connection: the session has to be opened again."""


class AcPasscodeError(AcAuthError):
    """The module keeps its passcode to itself: it was already handed out."""

    final = True


class Probed(TypedDict):
    """An address where a newer module listens; the MAC is None when nothing tells it."""

    host: str
    mac: str | None
    port: int


class _Link(asyncio.Protocol):
    """The TCP connection to a module: what it sent and whether it is still open.

    What has arrived is kept here until it is read, so that it can also be thrown away
    unread when it came unasked.
    """

    def __init__(self) -> None:
        self.transport: asyncio.Transport | None = None
        self.received = bytearray()
        self.closed = False
        self.error: Exception | None = None
        self._waiter: asyncio.Future[None] | None = None

    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        self.transport = cast(asyncio.Transport, transport)

    def data_received(self, data: bytes) -> None:
        self.received += data
        self._wake()

    def eof_received(self) -> bool | None:
        self.closed = True
        self._wake()
        return None

    def connection_lost(self, exc: Exception | None) -> None:
        self.closed = True
        if self.error is None:
            self.error = exc
        self._wake()

    def _wake(self) -> None:
        if self._waiter is not None and not self._waiter.done():
            self._waiter.set_result(None)

    async def read(self) -> bytes:
        """The next bytes, up to the longest message, once there are any.

        Empty when the module closed the connection; the error when it broke.
        """
        while not self.received and not self.closed:
            self._waiter = asyncio.get_running_loop().create_future()
            try:
                await self._waiter
            finally:
                self._waiter = None
        if self.received:
            chunk = bytes(self.received[:MAX_MESSAGE])
            del self.received[:MAX_MESSAGE]
            return chunk
        if self.error is not None:
            raise self.error
        return b""

    def write(self, data: bytes) -> None:
        # Once the module has closed the connection nothing more goes out; the next
        # read tells the caller so.
        if self.transport is not None and not self.closed:
            self.transport.write(data)

    def close(self) -> None:
        if self.transport is not None:
            self.transport.close()


async def _open_link[P: asyncio.Protocol](
    host: str, port: int, timeout: float, factory: Callable[[], P]
) -> P:
    """Connect to a TCP port; a connection that is not taken in time is an OSError."""
    try:
        async with asyncio.timeout(timeout):
            _, protocol = await asyncio.get_running_loop().create_connection(factory, host, port)
    except TimeoutError as err:
        if err.args:
            raise
        # Worded the way the socket library words a connection that timed out.
        raise TimeoutError("timed out") from err
    return protocol


def _plain_answer_complete(data: bytes) -> bool:
    """Whether an answer to the plain passcode request has come in whole."""
    if data[:2] == MAGIC:
        return len(data) >= 4 and len(data) >= int.from_bytes(data[2:4], "little")
    return len(data) >= PLAIN_HEADER and len(data) >= PLAIN_HEADER + int.from_bytes(
        data[8:10], "big"
    )


def crc16(data: bytes) -> int:
    """CRC-16/CCITT-FALSE, the checksum that closes every message."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def pack(kind: int, serial: int, payload: bytes = b"") -> bytes:
    """Build a message."""
    head = MAGIC + (len(payload) + 10).to_bytes(2, "little")
    head += kind.to_bytes(2, "little") + serial.to_bytes(2, "little") + payload
    return head + crc16(head).to_bytes(2, "big")


def unpack(message: bytes) -> tuple[int, int, bytes] | None:
    """Type, serial number and payload of a message, or None when it is damaged."""
    if len(message) < 10 or message[:2] != MAGIC:
        return None
    if int.from_bytes(message[2:4], "little") != len(message):
        return None
    if crc16(message[:-2]) != int.from_bytes(message[-2:], "big"):
        return None
    kind = int.from_bytes(message[4:6], "little")
    return kind, int.from_bytes(message[6:8], "little"), message[8:-2]


def encrypt(key: bytes, data: bytes) -> bytes:
    """AES-128-CBC with a zero vector and the padding the module expects."""
    pad = 16 - len(data) % 16
    cipher = Cipher(algorithms.AES(key), modes.CBC(bytes(16))).encryptor()
    return cipher.update(data + bytes([pad]) * pad) + cipher.finalize()


def decrypt(key: bytes, data: bytes) -> bytes | None:
    """The plain text, or None when the data was not encrypted with this key."""
    if not data or len(data) % 16:
        return None
    cipher = Cipher(algorithms.AES(key), modes.CBC(bytes(16))).decryptor()
    plain = cipher.update(data) + cipher.finalize()
    pad = plain[-1]
    if not 1 <= pad <= 16 or plain[-pad:] != bytes([pad]) * pad:
        return None
    return plain[:-pad]


class AplusAcDevice(AcDevice):
    """An air conditioner behind a newer module: the same unit, another road to it."""

    transport = "aplus"

    def __init__(
        self,
        host: str,
        mac: str,
        port: int = APLUS_PORT,
        timeout: float = 5.0,
        passcode: bytes | None = None,
        searching: bool = False,
        counted: bool = False,
    ) -> None:
        super().__init__(host, mac, port, timeout)
        self.passcode = passcode
        # Whether the unit is being added: only then is the other way to the passcode
        # tried — the plain passcode request. A unit that works keeps the plain way of
        # 1.2 while it is polled, so that a module that stalls for a while is not kept
        # waiting through it.
        self.searching = searching
        # Whether the frames for the unit travel with a counter of the session inside
        # the encryption, the way the Bluetooth road counts them. Kept from the time
        # the unit was added; a module that answers without it never sees it.
        self.counted = counted
        self._link: _Link | None = None
        self._buffer = b""
        self._serial = 0
        self._session_key = b""
        # The counter that travels inside the encryption when the frames are counted.
        self._counting = 0
        # Which byte order of the MAC the module builds its key from, and whether it
        # repeats the serial number of a request in the answer. Neither is known before
        # the first exchange; both are remembered once seen.
        self._mac_reversed = False
        self._echoes_serial: bool | None = None

    def close(self) -> None:
        """Drop the connection; the next request opens a new session."""
        if self._link is not None:
            self._link.close()
        self._link = None
        self._buffer = b""
        self._authenticated = False

    async def _connect(self) -> None:
        self.close()
        try:
            self._link = await _open_link(self.host, self.port, self.timeout, _Link)
        except OSError as err:
            raise AcNoAnswerError(
                f"device {self.host} does not accept connections on TCP port {self.port}: {err}"
            ) from err

    def _transmit(self, kind: int, payload: bytes = b"") -> int:
        if self._link is None:
            raise AcSessionLost("no connection to the module")
        self._serial = self._serial % 0xFFFF + 1
        self._link.write(pack(kind, self._serial, payload))
        return self._serial

    async def _receive(self, deadline: float) -> tuple[int, int, bytes]:
        """The next message from the module."""
        while True:
            if len(self._buffer) >= 4:
                length = int.from_bytes(self._buffer[2:4], "little")
                if self._buffer[:2] != MAGIC or not 10 <= length <= MAX_MESSAGE:
                    head = self._buffer[:16].hex()
                    self.close()
                    raise AcError(f"unexpected bytes from the module: {head}")
                if len(self._buffer) >= length:
                    message, self._buffer = self._buffer[:length], self._buffer[length:]
                    parsed = unpack(message)
                    if parsed is None:
                        raise AcError(f"damaged message from the module: {message[:16].hex()}")
                    return parsed
            left = deadline - asyncio.get_running_loop().time()
            if left <= 0 or self._link is None:
                raise AcNoAnswerError(f"device {self.host} did not respond")
            try:
                async with asyncio.timeout(left):
                    chunk = await self._link.read()
            except TimeoutError as err:
                raise AcNoAnswerError(f"device {self.host} did not respond") from err
            except OSError as err:
                self.close()
                raise AcSessionLost(f"connection to {self.host} lost: {err}") from err
            if not chunk:
                self.close()
                raise AcSessionLost(f"device {self.host} closed the connection")
            self._buffer += chunk

    async def _drain(self) -> None:
        """Throw away what arrived unasked, so that it is not taken for an answer.

        That includes what the system already holds for the connection and the event
        loop has not read in yet: it is let through until a turn brings nothing more.
        """
        thrown = bytearray(self._buffer)
        self._buffer = b""
        while self._link is not None:
            thrown += self._link.received
            self._link.received.clear()
            # One turn of the loop learns that the connection has something to read,
            # the next one reads it.
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            if self._link is None or not self._link.received:
                break
        self._note_confirmation(bytes(thrown))

    def _note_confirmation(self, data: bytes) -> None:
        """Log a session confirmation among frames thrown away; the rest goes unread."""
        while len(data) >= 4 and data[:2] == MAGIC:
            length = int.from_bytes(data[2:4], "little")
            if not 10 <= length <= MAX_MESSAGE or len(data) < length:
                return
            parsed = unpack(data[:length])
            data = data[length:]
            if parsed is not None and parsed[0] == REPLY + SESSION:
                self._log_confirmation(parsed[2])

    def _log_confirmation(self, payload: bytes) -> None:
        # The module confirms a new session with "ok" under the session key; the session
        # is proven by the answer to the request all the same.
        confirmed = decrypt(self._session_key, payload) == b"ok"
        _LOGGER.debug(
            "%s: session %s by the module",
            self.mac,
            "confirmed" if confirmed else "answered without the confirmation",
        )

    async def _ask_passcode(self) -> bytes:
        """Ask the module for its passcode; it answers once."""
        if self._link is None:
            await self._connect()
        _LOGGER.debug("%s: asking for the passcode", self.mac)
        self._transmit(PASSCODE)
        wait = min(self.timeout, SESSION_TIMEOUT)
        deadline = asyncio.get_running_loop().time() + wait
        while True:
            try:
                kind, _, payload = await self._receive(deadline)
            except AcNoAnswerError as err:
                _LOGGER.debug("%s: no answer to the passcode request in %.1f s", self.mac, wait)
                late = await self._ask_details(wait)
                if late is not None:
                    return late
                if self.searching:
                    plain = await self._ask_plain_passcode(wait)
                    if plain is not None:
                        return plain
                raise AcPasscodeError(
                    f"device {self.host} did not hand out its passcode: the module gives "
                    "it once, after a power-up or only after it is set up, and someone, most "
                    "likely the vendor app, has taken it"
                ) from err
            if kind != REPLY + PASSCODE:
                _LOGGER.debug("%s: message of type %#06x ignored", self.mac, kind)
                continue
            return self._passcode_from(payload)

    async def _ask_plain_passcode(self, wait: float) -> bytes | None:
        """Ask for the passcode with the plain request, on a connection of its own.

        A module that keeps silent on the framed request may still answer this one, and
        it is not handed out only once, so it is asked a few times. The connection of
        the session is closed first, the next step opens a new one.
        """
        self.close()
        for attempt in range(1, PLAIN_ATTEMPTS + 1):
            data = await self._plain_exchange(wait)
            if data is None:
                return None
            if data:
                return self._plain_passcode_from(data)
            _LOGGER.debug(
                "%s: no answer to the plain passcode request, attempt %s", self.mac, attempt
            )
        return None

    async def _plain_exchange(self, wait: float) -> bytes | None:
        """Send the plain request and collect the answer; None without a connection."""
        try:
            link = await _open_link(self.host, self.port, self.timeout, _Link)
        except OSError as err:
            _LOGGER.debug("%s: no connection for the plain passcode request: %s", self.mac, err)
            return None
        data = b""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + wait
        try:
            link.write(PLAIN_PASSCODE_REQUEST)
            while not _plain_answer_complete(data):
                left = deadline - loop.time()
                if left <= 0:
                    break
                try:
                    async with asyncio.timeout(left):
                        chunk = await link.read()
                except (TimeoutError, OSError):
                    break
                if not chunk:
                    break
                data += chunk
        finally:
            link.close()
        return data

    def _plain_passcode_from(self, data: bytes) -> bytes | None:
        """The passcode in an answer to the plain request, framed or plain."""
        if data[:2] == MAGIC:
            parsed = unpack(data[: int.from_bytes(data[2:4], "little")])
            if parsed is not None and parsed[0] == REPLY + PASSCODE:
                try:
                    passcode = self._passcode_from(parsed[2])
                except AcAuthError:
                    passcode = None
                if passcode:
                    return passcode
            _LOGGER.debug(
                "%s: framed answer to the plain passcode request not understood: type %s, %s bytes",
                self.mac,
                f"{parsed[0]:#06x}" if parsed is not None else "unknown",
                len(data),
            )
            return None
        if len(data) < PLAIN_HEADER:
            _LOGGER.debug("%s: plain passcode reply too short: %s", self.mac, data.hex())
            return None
        command = int.from_bytes(data[6:8], "big")
        length = int.from_bytes(data[8:10], "big")
        passcode = data[PLAIN_HEADER : PLAIN_HEADER + length]
        if command != PLAIN_PASSCODE_REPLY or not length or len(passcode) != length:
            _LOGGER.debug(
                "%s: plain passcode reply not understood: %s, %s bytes",
                self.mac,
                data[:PLAIN_HEADER].hex(),
                len(data),
            )
            return None
        _LOGGER.debug(
            "%s: passcode of %s bytes from the plain request, reply header %s",
            self.mac,
            length,
            data[:PLAIN_HEADER].hex(),
        )
        return passcode

    def _passcode_from(self, payload: bytes) -> bytes:
        if not payload or not 0 < payload[0] < len(payload):
            raise AcAuthError(f"passcode reply not understood ({len(payload)} bytes)")
        _LOGGER.debug("%s: passcode of %s bytes received", self.mac, payload[0])
        return payload[1 : 1 + payload[0]]

    async def _ask_details(self, wait: float) -> bytes | None:
        """Log what a module that keeps its passcode back says about itself.

        Only for a report: the details of a module that is not known yet show what it
        is. A passcode that arrives late is taken, not logged.
        """
        try:
            self._transmit(DETAILS)
            deadline = asyncio.get_running_loop().time() + wait
            while True:
                kind, _, payload = await self._receive(deadline)
                if kind == REPLY + PASSCODE:
                    _LOGGER.debug("%s: the passcode came late", self.mac)
                    return self._passcode_from(payload)
                _LOGGER.debug("%s: message of type %#06x: %s", self.mac, kind, payload.hex())
        except AcNoAnswerError:
            _LOGGER.debug("%s: no answer to the details request either", self.mac)
        except AcError as err:
            _LOGGER.debug("%s: details request failed: %s", self.mac, err)
        return None

    async def authenticate(self) -> None:
        """Open a session.

        The module does not confirm a session, it just stops answering when the key is
        wrong, so the session is proven by reading the settings through it. Which byte
        order of the MAC goes into the key is tried both ways.

        The passcode is asked for only when there is none. A kept one that no longer
        opens a session may have been replaced by pairing the module again, and the
        module is then ready to hand out the new one.
        """
        await self._connect()
        kept = self.passcode is not None
        if self.passcode is None:
            self.passcode = await self._ask_passcode()
        if await self._open_session(self.passcode, self.counted):
            return
        if kept:
            try:
                renewed = await self._ask_passcode()
            except AcError:
                renewed = self.passcode
            if renewed != self.passcode:
                _LOGGER.debug("%s: the module has a new passcode", self.mac)
                self.passcode = renewed
                if await self._open_session(renewed, self.counted):
                    return
        if self.searching and not self.counted:
            # A newer module may count its frames the way the Bluetooth road does: a
            # counter of the session travels inside the encryption, and a frame without
            # it is dropped without a word. The fixed value of the firmware is tried
            # with it as well, as a session key of its own; the one that opens the
            # session is kept in place of the passcode, so that polling opens it again.
            for secret, what in (
                (self.passcode, "the passcode"),
                (FIXED_SECRET, "the fixed value"),
            ):
                _LOGGER.debug("%s: trying %s with counted frames", self.mac, what)
                if await self._open_session(secret, counted=True):
                    if secret != self.passcode:
                        _LOGGER.debug(
                            "%s: session open with %s, kept in place of the passcode",
                            self.mac,
                            what,
                        )
                        self.passcode = secret
                    return
        self.close()
        raise AcAuthError(
            f"device {self.host} answered no settings request: the MAC or the passcode "
            "is not the one the module builds its key from, or the unit speaks a serial "
            "protocol this integration does not know"
        )

    async def _open_session(self, passcode: bytes, counted: bool = False) -> bool:
        """Try the passcode with the MAC in both byte orders.

        A passcode is ten characters; one that came longer is also tried cut to ten.
        """
        if await self._open_session_with(passcode, counted):
            return True
        return len(passcode) > MAX_PASSCODE and await self._open_session_with(
            passcode[:MAX_PASSCODE], counted
        )

    async def _open_session_with(self, passcode: bytes, counted: bool = False) -> bool:
        wait = min(self.timeout, SESSION_TIMEOUT)
        for flipped in (self._mac_reversed, not self._mac_reversed):
            address = self._mac_bytes()[::-1] if flipped else self._mac_bytes()
            try:
                if self._link is None:
                    await self._connect()
                self.counted = counted
                self._counting = 0
                session_key = os.urandom(16)
                opener = hashlib.md5(passcode + address).digest()
                self._transmit(
                    SESSION, encrypt(opener, session_key) + hashlib.md5(session_key).digest()
                )
                self._session_key = session_key
                answer = await self._exchange(SETTINGS_REQUEST, wait)
            except AcError as err:
                _LOGGER.debug(
                    "%s: no session with the MAC %s: %s",
                    self.mac,
                    "reversed" if flipped else "as written",
                    err,
                )
                continue
            self._mac_reversed = flipped
            self._authenticated = True
            _LOGGER.debug(
                "%s: session open, MAC %s, serial numbers %s, the unit answered %s",
                self.mac,
                "reversed" if flipped else "as written",
                "repeated" if self._echoes_serial else "not repeated",
                answer.hex(),
            )
            return True
        return False

    async def _exchange(self, frame: bytes, timeout: float) -> bytes:
        """Send a frame to the unit and return the frame it answers with.

        The module also sends frames of its own accord, to every client, when the state
        of the unit changes. An answer is told from those by the serial number of the
        request, as long as the module repeats it.
        """
        await self._drain()
        body = frame
        if self.counted:
            # The counter of the session travels inside the encryption, ahead of the
            # frame of the unit, and rises by one with every frame.
            body = self._counting.to_bytes(2, "little") + frame
            self._counting = self._counting % 0xFFFF + 1
        serial = self._transmit(DATA, encrypt(self._session_key, body))
        deadline = asyncio.get_running_loop().time() + timeout
        spare: bytes | None = None
        while True:
            try:
                kind, echoed, payload = await self._receive(deadline)
            except AcNoAnswerError:
                if spare is None:
                    raise
                # Frames did come, none carried the serial number: this module does not
                # repeat it, so from now on the first frame is taken for the answer.
                self._echoes_serial = False
                return spare
            if kind == REPLY + SESSION:
                self._log_confirmation(payload)
                continue
            # A module that counts its frames may send those of the unit back under the
            # type of the request itself, as it does over Bluetooth.
            if kind != REPLY + DATA and not (self.counted and kind == DATA):
                # Only the type is logged: a message of another kind may carry the passcode.
                _LOGGER.debug(
                    "%s: message of type %#06x, %s bytes ignored", self.mac, kind, len(payload)
                )
                continue
            plain = decrypt(self._session_key, payload)
            if plain is not None and self.counted and plain[2:3] == b"\xbb":
                # The module counts its way back as well: its answer carries a counter
                # of its own ahead of the frame.
                plain = plain[2:]
            if plain is None or plain[:1] != b"\xbb":
                _LOGGER.debug(
                    "%s: frame with serial %s is not an answer of the unit: %s %s",
                    self.mac,
                    echoed,
                    "encrypted" if plain is None else "plain",
                    (payload if plain is None else plain)[:48].hex(),
                )
                continue
            if echoed == serial:
                if self._echoes_serial is None:
                    self._echoes_serial = True
                return plain
            if self._echoes_serial is False:
                return plain
            spare = plain

    async def _request(self, payload: bytes) -> bytes:
        """Carry a request the way the older transport does: length-prefixed in and out.

        A module that dropped an idle connection is routine, so a lost session is opened
        again at once. Silence is not: the connection is closed to start clean, and the
        caller decides whether to ask again.
        """
        frame = payload[2 : 2 + payload[0]]
        if self._authenticated:
            try:
                return await self._answer(frame)
            except AcSessionLost as err:
                _LOGGER.debug("%s: %s, opening a new session", self.mac, err)
        await self.authenticate()
        return await self._answer(frame)

    async def _answer(self, frame: bytes) -> bytes:
        try:
            answer = await self._exchange(frame, self.timeout)
        except AcError:
            self.close()
            raise
        return len(answer).to_bytes(2, "little") + answer

    async def read_firmware_version(self) -> int:
        """Not available: this module has no request that returns its version alone."""
        raise AcError("the firmware version is not read from this kind of module")


def make_device(
    host: str,
    mac: str,
    port: int = DEFAULT_PORT,
    timeout: float = 5.0,
    passcode: bytes | None = None,
    devtype: int = DEVICE_TYPE,
    searching: bool = False,
    counted: bool = False,
) -> AcDevice:
    """The device of an entry; the port tells which kind of module it has.

    The Broadlink type matters to an older module only: a newer one never sees it.
    """
    if port == APLUS_PORT:
        return AplusAcDevice(host, mac, port, timeout, passcode, searching, counted)
    return AcDevice(host, mac, port, timeout, devtype)


async def _hello_replies(target: str, timeout: float, ports: tuple[int, ...]) -> list[Found]:
    """Send a hello and collect the modules that answered with their MAC."""
    found: dict[str, Found] = {}
    loop = asyncio.get_running_loop()
    transport, datagrams = await _udp_endpoint(socket.SO_BROADCAST)
    try:
        for port in ports:
            try:
                address = await _resolve(target, port)
            except OSError as err:
                _LOGGER.debug("hello %s:%s: cannot send: %s", target, port, err)
                continue
            transport.sendto(pack(HELLO, 1), address)
            for failure in datagrams.send_errors():
                _LOGGER.debug("hello %s:%s: cannot send: %s", target, port, failure)
        deadline = loop.time() + timeout
        while (left := deadline - loop.time()) > 0:
            try:
                async with asyncio.timeout(left):
                    received = await datagrams.received.get()
            except TimeoutError:
                break
            if isinstance(received, Exception):
                break
            response, addr = received
            parsed = unpack(response)
            # Three bytes of a header, four of an identifier, then the MAC and the name
            # of the module, each preceded by its length.
            if (
                parsed is None
                or parsed[0] != REPLY + HELLO
                or len(parsed[2]) < 14
                or parsed[2][7] != 6
            ):
                _LOGGER.debug(
                    "hello %s: reply from %s ignored: %s", target, addr[0], response.hex()
                )
                continue
            mac = parsed[2][8:14].hex()
            _LOGGER.debug(
                "hello %s: reply from %s, MAC %s: %s", target, addr[0], mac, parsed[2].hex()
            )
            found[mac] = {"host": addr[0], "mac": mac, "port": APLUS_PORT}
            if target != "255.255.255.255":
                break
    finally:
        transport.close()
    return list(found.values())


def _neighbour_mac(host: str, table: str = "/proc/net/arp") -> str | None:
    """MAC of an address on the local network, as the system itself has learnt it."""
    try:
        with open(table, encoding="ascii") as lines:
            rows = [line.split() for line in lines]
    except OSError:
        return None
    for row in rows:
        if len(row) >= 4 and row[0] == host and row[2] != "0x0":
            mac = row[3].replace(":", "").lower()
            if len(mac) == 12 and mac.strip("0"):
                return mac
    return None


async def discover(
    timeout: float = DISCOVERY_TIMEOUT, ports: tuple[int, ...] = (HELLO_PORT,)
) -> list[Found]:
    """Find the newer modules on the network."""
    return await _hello_replies("255.255.255.255", timeout, ports)


async def probe(
    host: str,
    timeout: float = MANUAL_PROBE_TIMEOUT,
    port: int = APLUS_PORT,
    hello_ports: tuple[int, ...] = (HELLO_PORT,),
) -> Probed | None:
    """Ask one address whether it is a newer module, and what its MAC is.

    The module is recognised by its TCP port. The MAC is taken from the system, which
    has just talked to the address, and from the module itself when the system cannot
    tell. None means nothing listens there; a reply without a MAC means a module is
    there but sits behind a router, where neither way reaches: the MAC has to be asked
    from the user then, because the session key is built from it.
    """
    try:
        link = await _open_link(host, port, timeout, _Link)
    except OSError as err:
        _LOGGER.debug("probe %s: TCP port %s is not open: %s", host, port, err)
        return None
    link.close()
    # The table is a file: it is read off the event loop.
    mac = await asyncio.get_running_loop().run_in_executor(None, _neighbour_mac, host)
    if mac is None:
        answered = await _hello_replies(host, min(timeout, DISCOVERY_TIMEOUT), hello_ports)
        mac = answered[0]["mac"] if answered else None
    _LOGGER.debug("probe %s: a module listens on TCP port %s, MAC %s", host, port, mac)
    return {"host": host, "mac": mac, "port": APLUS_PORT}
