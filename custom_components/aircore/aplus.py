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
Pairing again also changes it. Whoever asks a second time gets silence. So the passcode
is taken when the unit is added and kept with the entry; it is asked for again only when
there is none or the kept one stopped working.
"""

from __future__ import annotations

import contextlib
import hashlib
import logging
import os
import socket
import time

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from .const import APLUS_PORT, DEFAULT_PORT, MANUAL_PROBE_TIMEOUT
from .device import AcAuthError, AcDevice, AcError, AcNoAnswerError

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
DISCOVERY_TIMEOUT = 3.0


class AcSessionLost(AcAuthError):
    """The module closed the connection: the session has to be opened again."""


class AcPasscodeError(AcAuthError):
    """The module keeps its passcode to itself: it was already handed out."""

    final = True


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
    ) -> None:
        super().__init__(host, mac, port, timeout)
        self.passcode = passcode
        self._sock: socket.socket | None = None
        self._buffer = b""
        self._serial = 0
        self._session_key = b""
        # Which byte order of the MAC the module builds its key from, and whether it
        # repeats the serial number of a request in the answer. Neither is known before
        # the first exchange; both are remembered once seen.
        self._mac_reversed = False
        self._echoes_serial: bool | None = None

    def close(self) -> None:
        """Drop the connection; the next request opens a new session."""
        if self._sock is not None:
            with contextlib.suppress(OSError):
                self._sock.close()
        self._sock = None
        self._buffer = b""
        self._authenticated = False

    def _connect(self) -> None:
        self.close()
        try:
            self._sock = socket.create_connection((self.host, self.port), self.timeout)
        except OSError as err:
            raise AcNoAnswerError(
                f"device {self.host} does not accept connections on TCP port {self.port}: {err}"
            ) from err

    def _transmit(self, kind: int, payload: bytes = b"") -> int:
        if self._sock is None:
            raise AcSessionLost("no connection to the module")
        self._serial = self._serial % 0xFFFF + 1
        try:
            self._sock.sendall(pack(kind, self._serial, payload))
        except OSError as err:
            self.close()
            raise AcSessionLost(f"connection to {self.host} lost: {err}") from err
        return self._serial

    def _receive(self, deadline: float) -> tuple[int, int, bytes]:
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
            left = deadline - time.monotonic()
            if left <= 0 or self._sock is None:
                raise AcNoAnswerError(f"device {self.host} did not respond")
            self._sock.settimeout(left)
            try:
                chunk = self._sock.recv(MAX_MESSAGE)
            except TimeoutError as err:
                raise AcNoAnswerError(f"device {self.host} did not respond") from err
            except OSError as err:
                self.close()
                raise AcSessionLost(f"connection to {self.host} lost: {err}") from err
            if not chunk:
                self.close()
                raise AcSessionLost(f"device {self.host} closed the connection")
            self._buffer += chunk

    def _drain(self) -> None:
        """Throw away what arrived unasked, so that it is not taken for an answer."""
        self._buffer = b""
        if self._sock is None:
            return
        self._sock.settimeout(0)
        try:
            while self._sock.recv(MAX_MESSAGE):
                pass
        except OSError:
            pass
        self._sock.settimeout(self.timeout)

    def _ask_passcode(self) -> bytes:
        """Ask the module for its passcode; it answers once."""
        if self._sock is None:
            self._connect()
        _LOGGER.debug("%s: asking for the passcode", self.mac)
        self._transmit(PASSCODE)
        wait = min(self.timeout, SESSION_TIMEOUT)
        deadline = time.monotonic() + wait
        while True:
            try:
                kind, _, payload = self._receive(deadline)
            except AcNoAnswerError as err:
                _LOGGER.debug("%s: no answer to the passcode request in %.1f s", self.mac, wait)
                late = self._ask_details(wait)
                if late is not None:
                    return late
                raise AcPasscodeError(
                    f"device {self.host} did not hand out its passcode: the module gives "
                    "it once, after a power-up or only after it is set up, and someone, most "
                    "likely the vendor app, has taken it"
                ) from err
            if kind != REPLY + PASSCODE:
                _LOGGER.debug("%s: message of type %#06x ignored", self.mac, kind)
                continue
            return self._passcode_from(payload)

    def _passcode_from(self, payload: bytes) -> bytes:
        if not payload or not 0 < payload[0] < len(payload):
            raise AcAuthError(f"passcode reply not understood ({len(payload)} bytes)")
        _LOGGER.debug("%s: passcode of %s bytes received", self.mac, payload[0])
        return payload[1 : 1 + payload[0]]

    def _ask_details(self, wait: float) -> bytes | None:
        """Log what a module that keeps its passcode back says about itself.

        Only for a report: the details of a module that is not known yet show what it
        is. A passcode that arrives late is taken, not logged.
        """
        try:
            self._transmit(DETAILS)
            deadline = time.monotonic() + wait
            while True:
                kind, _, payload = self._receive(deadline)
                if kind == REPLY + PASSCODE:
                    _LOGGER.debug("%s: the passcode came late", self.mac)
                    return self._passcode_from(payload)
                _LOGGER.debug("%s: message of type %#06x: %s", self.mac, kind, payload.hex())
        except AcNoAnswerError:
            _LOGGER.debug("%s: no answer to the details request either", self.mac)
        except AcError as err:
            _LOGGER.debug("%s: details request failed: %s", self.mac, err)
        return None

    def authenticate(self) -> None:
        """Open a session.

        The module does not confirm a session, it just stops answering when the key is
        wrong, so the session is proven by reading the settings through it. Which byte
        order of the MAC goes into the key is tried both ways.

        The passcode is asked for only when there is none. A kept one that no longer
        opens a session may have been replaced by pairing the module again, and the
        module is then ready to hand out the new one.
        """
        self._connect()
        kept = self.passcode is not None
        if self.passcode is None:
            self.passcode = self._ask_passcode()
        if self._open_session():
            return
        if kept:
            try:
                renewed = self._ask_passcode()
            except AcError:
                renewed = self.passcode
            if renewed != self.passcode:
                _LOGGER.debug("%s: the module has a new passcode", self.mac)
                self.passcode = renewed
                if self._open_session():
                    return
        self.close()
        raise AcAuthError(
            f"device {self.host} answered no settings request: the MAC or the passcode "
            "is not the one the module builds its key from, or the unit speaks a serial "
            "protocol this integration does not know"
        )

    def _open_session(self) -> bool:
        """Try the passcode with the MAC in both byte orders."""
        wait = min(self.timeout, SESSION_TIMEOUT)
        for flipped in (self._mac_reversed, not self._mac_reversed):
            address = self._mac_bytes()[::-1] if flipped else self._mac_bytes()
            try:
                if self._sock is None:
                    self._connect()
                session_key = os.urandom(16)
                opener = hashlib.md5(self.passcode + address).digest()
                self._transmit(
                    SESSION, encrypt(opener, session_key) + hashlib.md5(session_key).digest()
                )
                self._session_key = session_key
                answer = self._exchange(SETTINGS_REQUEST, wait)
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

    def _exchange(self, frame: bytes, timeout: float) -> bytes:
        """Send a frame to the unit and return the frame it answers with.

        The module also sends frames of its own accord, to every client, when the state
        of the unit changes. An answer is told from those by the serial number of the
        request, as long as the module repeats it.
        """
        self._drain()
        serial = self._transmit(DATA, encrypt(self._session_key, frame))
        deadline = time.monotonic() + timeout
        spare: bytes | None = None
        while True:
            try:
                kind, echoed, payload = self._receive(deadline)
            except AcNoAnswerError:
                if spare is None:
                    raise
                # Frames did come, none carried the serial number: this module does not
                # repeat it, so from now on the first frame is taken for the answer.
                self._echoes_serial = False
                return spare
            if kind != REPLY + DATA:
                # Only the type is logged: a message of another kind may carry the passcode.
                _LOGGER.debug(
                    "%s: message of type %#06x, %s bytes ignored", self.mac, kind, len(payload)
                )
                continue
            plain = decrypt(self._session_key, payload)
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

    def _request(self, payload: bytes) -> bytes:
        """Carry a request the way the older transport does: length-prefixed in and out.

        A module that dropped an idle connection is routine, so a lost session is opened
        again at once. Silence is not: the connection is closed to start clean, and the
        caller decides whether to ask again.
        """
        frame = payload[2 : 2 + payload[0]]
        if self._authenticated:
            try:
                return self._answer(frame)
            except AcSessionLost as err:
                _LOGGER.debug("%s: %s, opening a new session", self.mac, err)
        self.authenticate()
        return self._answer(frame)

    def _answer(self, frame: bytes) -> bytes:
        try:
            answer = self._exchange(frame, self.timeout)
        except AcError:
            self.close()
            raise
        return len(answer).to_bytes(2, "little") + answer

    def read_firmware_version(self) -> int:
        """Not available: this module has no request that returns its version alone."""
        raise AcError("the firmware version is not read from this kind of module")


def make_device(
    host: str,
    mac: str,
    port: int = DEFAULT_PORT,
    timeout: float = 5.0,
    passcode: bytes | None = None,
) -> AcDevice:
    """The device of an entry; the port tells which kind of module it has."""
    if port == APLUS_PORT:
        return AplusAcDevice(host, mac, port, timeout, passcode)
    return AcDevice(host, mac, port, timeout)


def _hello_replies(target: str, timeout: float, ports: tuple[int, ...]) -> list[dict]:
    """Send a hello and collect the modules that answered with their MAC."""
    found: dict[str, dict] = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:
        for port in ports:
            try:
                sock.sendto(pack(HELLO, 1), (target, port))
            except OSError as err:
                _LOGGER.debug("hello %s:%s: cannot send: %s", target, port, err)
        deadline = time.monotonic() + timeout
        while (left := deadline - time.monotonic()) > 0:
            sock.settimeout(left)
            try:
                response, addr = sock.recvfrom(1024)
            except OSError:
                break
            parsed = unpack(response)
            # Three bytes of a header, four of an identifier, then the MAC and the name
            # of the module, each preceded by its length.
            known = parsed is not None and parsed[0] == REPLY + HELLO
            if not known or len(parsed[2]) < 14 or parsed[2][7] != 6:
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
        sock.close()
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


def discover(
    timeout: float = DISCOVERY_TIMEOUT, ports: tuple[int, ...] = (HELLO_PORT,)
) -> list[dict]:
    """Find the newer modules on the network."""
    return _hello_replies("255.255.255.255", timeout, ports)


def probe(
    host: str,
    timeout: float = MANUAL_PROBE_TIMEOUT,
    port: int = APLUS_PORT,
    hello_ports: tuple[int, ...] = (HELLO_PORT,),
) -> dict | None:
    """Ask one address whether it is a newer module, and what its MAC is.

    The module is recognised by its TCP port. The MAC is taken from the system, which
    has just talked to the address, and from the module itself when the system cannot
    tell. None means nothing listens there; a reply without a MAC means a module is
    there but sits behind a router, where neither way reaches: the MAC has to be asked
    from the user then, because the session key is built from it.
    """
    try:
        socket.create_connection((host, port), timeout).close()
    except OSError as err:
        _LOGGER.debug("probe %s: TCP port %s is not open: %s", host, port, err)
        return None
    mac = _neighbour_mac(host)
    if mac is None:
        answered = _hello_replies(host, min(timeout, DISCOVERY_TIMEOUT), hello_ports)
        mac = answered[0]["mac"] if answered else None
    _LOGGER.debug("probe %s: a module listens on TCP port %s, MAC %s", host, port, mac)
    return {"host": host, "mac": mac, "port": APLUS_PORT}
