"""Protocol of air conditioners with a Broadlink WiFi module.

Communication runs over UDP, on the event loop of Home Assistant; the payload is
encrypted with AES-128-CBC using a key issued by the device during authentication.
State decoding matches public implementations; on top of that it reads the state of the
refrigeration circuit: compressor activity and output, the thermometers of both units and
defrosting. Those were derived from day-long packet dumps, checked against the public
description of the AUX serial protocol and verified against the actual state of the units.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import ipaddress
import json
import logging
import random
import socket
import time
from typing import NotRequired, TypedDict

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from .const import (
    AC_DEVICE_TYPES,
    ATTEMPTS,
    COIL_TEMP_MAX,
    COMPRESSOR_LOAD_FULL,
    COMPRESSOR_TEMP_MAX,
    DEFAULT_PORT,
    DEFROST_BITS,
    DEVICE_TYPE,
    FAN_SPEEDS,
    FIRMWARE_TIMEOUT,
    INITIAL_IV,
    INITIAL_KEY,
    MANUAL_PROBE_TIMEOUT,
    MAX_TEMP,
    MIN_TEMP,
    OUTDOOR_TEMP_MAX,
    POWER_LIMIT_MAX,
    POWER_LIMIT_MIN,
    RESEARCH_TIMEOUT,
    RETRY_PAUSE,
    TCL_DEVICE_TYPES,
    TCL_MAGIC,
    THERMOMETER_OFFSET,
    UNNAMED_SETTINGS,
)

_LOGGER = logging.getLogger(__name__)

# Parts of a field name that mark a network name, a password or a key: such a field of a
# state written to the log is left out.
SECRET_WORDS = ("ssid", "pass", "pwd", "psk", "key", "token", "secret")


# What a module locked in the vendor app answers the request for a session with.
LOCKED_ERROR = 0xFFFF


class AcError(Exception):
    """Communication with the air conditioner failed."""

    # A failure that asking again right away cannot change is not worth a retry.
    final = False


class AcAuthError(AcError):
    """The device rejected the request as unauthorised."""

    # The error code of the reply, when the device sent one.
    code: int | None = None


class AcLockedError(AcAuthError):
    """The module refuses every session: it is locked in the vendor app.

    Newer Broadlink modules can be locked from the app that set them up; a locked module
    answers the request for a session with error 0xffff and says so in byte 0x7F of its
    hello. Asking again changes nothing until the lock is switched off.
    """

    final = True


class AcNoAnswerError(AcError):
    """Nothing came back: the device is offline or the network does not reach it."""


class Found(TypedDict):
    """A unit that answered on the network: where it is and what it is."""

    host: str
    mac: str
    # The Broadlink device type, told by the older modules.
    devtype: NotRequired[int]
    # The port of the local channel, told for the newer modules.
    port: NotRequired[int]
    # Whether an older module says it is locked in the vendor app.
    locked: NotRequired[bool]


@dataclass
class AcState:
    """Device state decoded from a reply."""

    power: bool = False
    mode: int = 0
    target_temperature: float = 24.0
    fan_speed: int = 5
    mute: bool = False
    turbo: bool = False
    sleep: bool = False
    ifeel: bool = False
    health: bool = False
    clean: bool = False
    eco: bool = False
    aux_heat: bool = False
    display: bool = True
    mildew: bool = False
    power_limit: bool = False
    power_limit_value: int = 0
    # Functions of some models only; a unit without them drops the bit.
    child_lock: bool = False
    comfort_wind: bool = False
    windless: bool = False
    fresh_air: bool = False
    presence: bool = False
    air_quality_light: bool = False
    fixation_vertical: int = 0
    fixation_horizontal: int = 0
    ambient_temperature: float | None = None
    compressor: bool = False
    compressor_load: int | None = None
    coil_temperature: float | None = None
    outdoor_temperature: float | None = None
    outdoor_coil_temperature: float | None = None
    compressor_temperature: float | None = None
    defrost: bool = False
    # The fault code the unit reports, 0 when there is none.
    fault_code: int | None = None
    raw_state: bytes | None = field(default=None, repr=False)
    raw_sensor: bytes | None = field(default=None, repr=False)


def fan_mode_name(state: AcState) -> str:
    """Fan speed as a single value: mute and turbo are separate flags on the device."""
    if state.mute:
        return "mute"
    if state.turbo:
        return "turbo"
    return FAN_SPEEDS.get(state.fan_speed, "auto")


def _aes(key: bytes, iv: bytes, data: bytes, encrypt: bool) -> bytes:
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    worker = cipher.encryptor() if encrypt else cipher.decryptor()
    if len(data) % 16:
        data = data + bytes(16 - len(data) % 16)
    return worker.update(data) + worker.finalize()


def checksum16(payload: bytes) -> int:
    """Payload checksum, computed the way the device does it."""
    total = 0
    padded = payload + b"\x00"
    for i in range(0, len(payload), 2):
        total += (payload[i] << 8) + padded[i + 1]
    total = (total >> 16) + (total & 0xFFFF)
    return ~total & 0xFFFF


class AcDevice:
    """A single device: transport, authentication and state decoding."""

    transport = "broadlink"
    # What a newer module hands out once and has to be kept; the older ones have none.
    passcode: bytes | None = None
    # Whether the frames for the unit carry a counter of the session inside the
    # encryption. Kept from the time the unit was added; only a newer module over TCP
    # has a way without it, so the rest never set it.
    counted = False

    def __init__(
        self,
        host: str,
        mac: str,
        port: int = DEFAULT_PORT,
        timeout: float = 5.0,
        devtype: int = DEVICE_TYPE,
    ) -> None:
        self.host = host
        self.port = port
        self.mac = mac.replace(":", "").replace("-", "").lower()
        self.timeout = timeout
        # The Broadlink type of the unit: every packet carries it, so a unit of another
        # type is spoken to under its own.
        self.devtype = devtype
        self._key = INITIAL_KEY
        self._iv = INITIAL_IV
        self._id = bytes(4)
        self._counter = random.randint(0, 0xFFFF)
        self._authenticated = False
        self._busy = asyncio.Lock()
        self._retries = 0

    @property
    def answered_first_time(self) -> bool:
        """Whether the last read came back on the first try.

        A reply that needed retries arrives from a device whose link is unstable, and
        such packets have been seen carrying stale bytes in the sensor block.
        """
        return self._retries == 0

    @property
    def authenticated(self) -> bool:
        return self._authenticated

    def close(self) -> None:
        """Release what the transport holds; this one keeps nothing between requests."""

    def _mac_bytes(self) -> bytes:
        return bytes.fromhex(self.mac)

    def _build_packet(self, command: int, payload: bytes) -> bytes:
        self._counter = (self._counter + 1) & 0xFFFF
        header = bytearray(0x38)
        header[0x00:0x08] = bytes([0x5A, 0xA5, 0xAA, 0x55, 0x5A, 0xA5, 0xAA, 0x55])
        header[0x24] = self.devtype & 0xFF
        header[0x25] = self.devtype >> 8
        header[0x26] = command
        header[0x28] = self._counter & 0xFF
        header[0x29] = self._counter >> 8
        header[0x2A:0x30] = self._mac_bytes()
        header[0x30:0x34] = self._id

        checksum = 0xBEAF
        for byte in payload:
            checksum = (checksum + byte) & 0xFFFF
        header[0x34] = checksum & 0xFF
        header[0x35] = checksum >> 8

        encrypted = _aes(self._key, self._iv, payload, True)
        packet = bytearray(header + encrypted)

        total = 0xBEAF
        for byte in packet:
            total = (total + byte) & 0xFFFF
        packet[0x20] = total & 0xFF
        packet[0x21] = total >> 8
        return bytes(packet)

    async def _send(self, command: int, payload: bytes, timeout: float | None = None) -> bytes:
        response = await self._roundtrip(self._build_packet(command, payload), timeout)

        if len(response) < 0x38:
            raise AcError("reply too short")

        error = response[0x22] | (response[0x23] << 8)
        if error:
            failure = AcAuthError(f"device returned error {error:#06x}")
            failure.code = error
            raise failure

        return _aes(self._key, self._iv, response[0x38:], False)

    async def _roundtrip(self, packet: bytes, timeout: float | None = None) -> bytes:
        """Send one datagram to the device and return the first one it answers with."""
        try:
            address = await _resolve(self.host, self.port)
        except OSError as err:
            raise AcNoAnswerError(f"device {self.host} cannot be reached: {err}") from err
        transport, datagrams = await _udp_endpoint()
        try:
            transport.sendto(packet, address)
            async with asyncio.timeout(self.timeout if timeout is None else timeout):
                received = await datagrams.received.get()
        except TimeoutError as err:
            raise AcNoAnswerError(f"device {self.host} did not respond") from err
        finally:
            transport.close()
        if isinstance(received, Exception):
            # No route, network down: the request never reached the device, which for
            # the caller is the same as silence.
            raise AcNoAnswerError(f"device {self.host} cannot be reached: {received}") from received
        return received[0]

    async def authenticate(self) -> None:
        """Obtain a session key. Without it the device answers nothing."""
        payload = bytearray(0x50)
        payload[0x04:0x13] = b"1" * 15
        payload[0x1E] = 0x01
        payload[0x2D] = 0x01
        payload[0x30:0x37] = b"Test  1"

        self._key = INITIAL_KEY
        self._iv = INITIAL_IV
        self._id = bytes(4)

        try:
            decrypted = await self._send(0x65, bytes(payload))
        except AcAuthError as err:
            if err.code == LOCKED_ERROR:
                raise AcLockedError(
                    f"device returned error {LOCKED_ERROR:#06x} to the request for a "
                    "session: the module is locked in the vendor app"
                ) from err
            raise
        if len(decrypted) < 0x14:
            raise AcAuthError("authentication reply too short")

        self._id = decrypted[0x00:0x04]
        self._key = decrypted[0x04:0x14]
        self._authenticated = True
        _LOGGER.debug("%s: authenticated", self.mac)

    async def _request(self, payload: bytes) -> bytes:
        if not self._authenticated:
            await self.authenticate()
        try:
            return await self._send(0x6A, payload)
        except AcAuthError:
            self._authenticated = False
            await self.authenticate()
            return await self._send(0x6A, payload)

    @staticmethod
    def _wrap(payload: bytes) -> bytes:
        body = bytearray(32)
        body[0] = len(payload) + 2
        body[2 : 2 + len(payload)] = payload
        crc = checksum16(payload)
        body[len(payload) + 2] = (crc >> 8) & 0xFF
        body[len(payload) + 3] = crc & 0xFF
        return bytes(body)

    async def _attempt(self, payload: bytes, what: str) -> bytes:
        """Send a request, retrying while the device stays silent.

        Communication is UDP over WiFi, so single packets go missing now and then. One
        lost packet is not worth reporting as a failure: without a retry every such loss
        would take the entities to unavailable until the next poll.
        """
        error: AcError | None = None
        for attempt in range(ATTEMPTS):
            if attempt:
                await asyncio.sleep(RETRY_PAUSE)
            try:
                return await self._request(payload)
            except AcError as err:
                if err.final:
                    raise
                error = err
                _LOGGER.debug("%s: no answer, retry %s (%s)", self.mac, attempt + 1, what)
        # The loop runs at least once, so an error is always at hand here.
        assert error is not None
        raise error

    async def _read(self, selector: int, minimum: int, what: str) -> bytes:
        """Read a data block.

        Three things get in the way of an answer and all pass on their own: a lost packet,
        a device busy with another request, and a reply to the previous request arriving
        late. The transport is UDP, so a late sensor reply can land in the middle of a
        settings read and would be decoded as settings — the selector echoed by the
        device is checked to tell the blocks apart. Either way the request is repeated.
        """
        request = self._wrap(
            bytes([0xBB, 0x00, 0x06, 0x80, 0x00, 0x00, 0x02, 0x00, selector, 0x01])
        )
        last = b""
        error: AcError | None = None
        self._retries = 0
        for attempt in range(ATTEMPTS):
            if attempt:
                await asyncio.sleep(RETRY_PAUSE)
            try:
                answer = await self._request(request)
            except AcError as err:
                if err.final:
                    raise
                error = err
                self._retries += 1
                _LOGGER.debug("%s: no answer, retry %s (%s)", self.mac, attempt + 1, what)
                continue
            if len(answer) >= minimum and answer[0x04] == 0x07:
                if answer[0x0B] == selector:
                    return answer[2:]
                _LOGGER.debug(
                    "%s: reply carries selector %#04x instead of %#04x, retry %s (%s)",
                    self.mac,
                    answer[0x0B],
                    selector,
                    attempt + 1,
                    what,
                )
            last = answer
            self._retries += 1
            _LOGGER.debug("%s: device busy, retry %s (%s)", self.mac, attempt + 1, what)
        if error is not None and not last:
            raise error
        raise AcError(f"device did not return {what}: {last[:8].hex()}")

    async def read_firmware_version(self) -> int:
        """Firmware version of the WiFi module, the number the vendor app shows.

        The question goes to the module itself, not to the air conditioner behind it, so
        it travels bare, without the frame the unit's own commands are wrapped in. It is
        asked once and not repeated: the answer is a line on the device page, and a
        module that does not know the request must not hold up everything else.
        """
        async with self._busy:
            if not self._authenticated:
                await self.authenticate()
            answer = await self._send(
                0x6A, bytes([0x68]) + bytes(15), min(self.timeout, FIRMWARE_TIMEOUT)
            )
        if len(answer) < 6 or answer[0] != 0x68:
            raise AcError(f"device did not return the firmware version: {answer[:8].hex()}")
        return answer[4] | (answer[5] << 8)

    async def read_state(self) -> bytes:
        """Device settings: mode, target temperature, fan."""
        async with self._busy:
            return await self._read(0x11, 0x17, "settings")

    async def read_sensor(self) -> bytes:
        """Sensor block: room temperature and compressor data."""
        async with self._busy:
            return await self._read(0x21, 0x24, "sensor data")

    async def write_state(self, state: AcState) -> None:
        """Send settings to the device.

        The device serves one request at a time and refuses anything that arrives while
        it is busy, so a command landing in the middle of a poll would wait out a retry
        pause. Requests of our own are lined up instead of racing.

        The frame is built from scratch, so a bit left out of it is switched off by
        every write: whatever the app or the remote switched on has to be carried over.
        That goes for the bits nobody has named yet too — a function of another model
        lives there, so they are sent back the way the unit last reported them.
        """
        target = min(max(state.target_temperature, MIN_TEMP), MAX_TEMP)
        temperature = int(target)
        half = 1 if (target - temperature) >= 0.5 else 0

        payload = bytearray(23)
        payload[0x00] = 0xBB
        payload[0x02] = 0x06
        payload[0x03] = 0x80
        payload[0x06] = 0x0F
        payload[0x08] = 0x01
        payload[0x09] = 0x01
        payload[0x0A] = ((temperature - 8) << 3) | (state.fixation_vertical & 0x07)
        payload[0x0B] = (state.fixation_horizontal & 0x07) << 5
        payload[0x0C] = (half << 7) | 0x0F
        payload[0x0D] = (state.fan_speed & 0x07) << 5
        payload[0x0E] = (int(state.mute) << 7) | (int(state.turbo) << 6)
        payload[0x0F] = (
            ((state.mode & 0x07) << 5)
            | (int(state.fresh_air) << 4)
            | (int(state.ifeel) << 3)
            | (int(state.sleep) << 2)
            | int(state.presence)
        )
        payload[0x12] = (
            (int(state.power) << 5)
            | (int(state.aux_heat) << 4)
            | (int(state.eco) << 3)
            | (int(state.clean) << 2)
            | (int(state.health) << 1)
            | int(state.windless)
        )
        payload[0x14] = (
            (int(state.comfort_wind) << 7)
            | (int(state.child_lock) << 5)
            | (int(state.display) << 4)
            | (int(state.mildew) << 3)
        )
        payload[0x16] = int(state.air_quality_light) << 4
        if state.power_limit:
            limit = min(max(state.power_limit_value, POWER_LIMIT_MIN), POWER_LIMIT_MAX)
            payload[0x15] = 0x80 | limit

        reported = state.raw_state
        if reported is not None and len(reported) >= len(payload):
            for index, mask in UNNAMED_SETTINGS.items():
                payload[index] = (payload[index] & ~mask) | (reported[index] & mask)

        async with self._busy:
            await self._attempt(self._wrap(bytes(payload)), "settings write")

    def parse_state(self, data: bytes, state: AcState) -> AcState:
        """Decode a settings reply."""
        state.target_temperature = 8 + (data[0x0A] >> 3) + (0.5 if data[0x0C] >> 7 else 0)
        state.power = bool(data[0x12] >> 5 & 1)
        state.mode = data[0x0F] >> 5 & 0x07
        state.sleep = bool(data[0x0F] >> 2 & 1)
        state.ifeel = bool(data[0x0F] >> 3 & 1)
        state.fan_speed = data[0x0D] >> 5 & 0x07
        state.mute = bool(data[0x0E] >> 7 & 1)
        state.turbo = bool(data[0x0E] >> 6 & 1)
        state.display = bool(data[0x14] >> 4 & 1)
        state.mildew = bool(data[0x14] >> 3 & 1)
        state.health = bool(data[0x12] >> 1 & 1)
        state.clean = bool(data[0x12] >> 2 & 1)
        state.eco = bool(data[0x12] >> 3 & 1)
        state.aux_heat = bool(data[0x12] >> 4 & 1)
        state.windless = bool(data[0x12] & 1)
        state.presence = bool(data[0x0F] & 1)
        state.fresh_air = bool(data[0x0F] >> 4 & 1)
        state.child_lock = bool(data[0x14] >> 5 & 1)
        state.comfort_wind = bool(data[0x14] >> 7 & 1)
        state.air_quality_light = bool(len(data) > 0x16 and data[0x16] >> 4 & 1)
        # The shortest reply that is still taken ends one byte before the limit.
        limit = data[0x15] if len(data) > 0x15 else 0
        state.power_limit = bool(limit >> 7 & 1)
        state.power_limit_value = limit & 0x7F
        state.fixation_vertical = data[0x0A] & 0x07
        state.fixation_horizontal = data[0x0B] >> 5 & 0x07
        state.raw_state = data
        return state

    def parse_sensor(self, data: bytes, state: AcState) -> AcState:
        """Decode a sensor reply.

        Every thermometer of the unit takes one byte that reads 32 above the degrees
        Celsius. Room air is byte 15 with tenths in byte 31, the indoor coil is repeated
        in bytes 16-18, outdoor air is byte 20, the outdoor coil byte 21 and the
        compressor byte 22. Bytes 24/25/28 are active only while the compressor runs,
        and byte 12 tells that the outdoor unit is defrosting.
        """
        if len(data) < 34:
            raise AcError("sensor reply too short")

        whole = data[0x0F] & 0x1F
        if data[0x0F] > 63:
            whole += 32
        state.ambient_temperature = whole + data[0x1F] / 10

        raw_load = data[0x18]
        if state.power or raw_load == 0:
            state.compressor = bool(raw_load)
            state.compressor_load = min(round(raw_load * 100 / COMPRESSOR_LOAD_FULL), 100)
        else:
            state.compressor = False
            state.compressor_load = 0
            _LOGGER.debug(
                "%s: compressor reported active while the device is off (%s) — "
                "reported as idle, the raw value is residual or belongs to another model",
                self.mac,
                raw_load,
            )

        state.defrost = bool(data[0x0C] & DEFROST_BITS)
        state.fault_code = data[0x1D]

        if not self.answered_first_time:
            _LOGGER.debug(
                "%s: the reply took %s retries, so the thermometers of the circuit are "
                "not trusted — the previous readings are kept",
                self.mac,
                self._retries,
            )
        else:
            state.coil_temperature = self._thermometer(data[0x10], COIL_TEMP_MAX, "coil")
            state.outdoor_temperature = self._thermometer(data[0x14], OUTDOOR_TEMP_MAX, "outdoor")
            state.outdoor_coil_temperature = self._thermometer(
                data[0x15], COIL_TEMP_MAX, "outdoor coil"
            )
            state.compressor_temperature = self._thermometer(
                data[0x16] & 0x7F, COMPRESSOR_TEMP_MAX, "compressor"
            )

        state.raw_sensor = data
        return state

    def _thermometer(self, raw: int, highest: float, what: str) -> float | None:
        """One thermometer of the circuit, or nothing when it cannot be believed.

        A unit that has no such thermometer sends zero. A reading above what the part
        can reach comes from a corrupted packet: the values jump at once and return a
        second later, and such a jump must not reach the history.
        """
        if raw == 0:
            return None
        value = float(raw - THERMOMETER_OFFSET)
        if value > highest:
            _LOGGER.debug(
                "%s: %s temperature %s is beyond what is physically possible — "
                "corrupted packet, reading discarded",
                self.mac,
                what,
                value,
            )
            return None
        return value


class _Datagrams(asyncio.DatagramProtocol):
    """Lines up what a UDP socket receives, and the errors it reports, in arrival order."""

    def __init__(self) -> None:
        self.received: asyncio.Queue[tuple[bytes, tuple[str, int]] | Exception] = asyncio.Queue()

    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        self.received.put_nowait((data, addr))

    def error_received(self, exc: Exception) -> None:
        self.received.put_nowait(exc)

    def send_errors(self) -> list[Exception]:
        """Take out the errors reported so far; what was received stays lined up.

        A send that fails is reported at once, so right after a send this is its error.
        """
        errors: list[Exception] = []
        kept: list[tuple[bytes, tuple[str, int]]] = []
        while not self.received.empty():
            item = self.received.get_nowait()
            if isinstance(item, Exception):
                errors.append(item)
            else:
                kept.append(item)
        for item in kept:
            self.received.put_nowait(item)
        return errors


async def _udp_endpoint(*options: int) -> tuple[asyncio.DatagramTransport, _Datagrams]:
    """A UDP socket on the event loop, with these socket options switched on."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for option in options:
            sock.setsockopt(socket.SOL_SOCKET, option, 1)
        return await asyncio.get_running_loop().create_datagram_endpoint(_Datagrams, sock=sock)
    except BaseException:
        sock.close()
        raise


async def _resolve(host: str, port: int) -> tuple[str, int]:
    """The address a datagram goes to; a name is looked up without holding the event loop."""
    try:
        ipaddress.IPv4Address(host)
    except ValueError:
        found = await asyncio.get_running_loop().getaddrinfo(
            host, port, family=socket.AF_INET, type=socket.SOCK_DGRAM
        )
        return str(found[0][4][0]), port
    return host, port


def _local_ip() -> str:
    """Address the host is reachable at on the local network.

    Inside a container the hostname resolves to 127.0.1.1 and devices would never reply
    there, so the address is discovered with a throwaway outbound connection.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return str(sock.getsockname()[0])
    except OSError:
        return "0.0.0.0"
    finally:
        sock.close()


def _probe_packet(address: str) -> bytes:
    """The hello packet every Broadlink device answers with its address, MAC and type."""
    packet = bytearray(0x30)
    timezone_offset = int(-time.timezone / 3600)
    now = time.localtime()

    packet[0x08] = timezone_offset & 0xFF if timezone_offset >= 0 else (0xFF + timezone_offset + 1)
    packet[0x09] = 0xFF if timezone_offset < 0 else 0
    packet[0x0A] = 0xFF if timezone_offset < 0 else 0
    packet[0x0B] = 0xFF if timezone_offset < 0 else 0
    packet[0x0C] = now.tm_year & 0xFF
    packet[0x0D] = now.tm_year >> 8
    packet[0x0E] = now.tm_min
    packet[0x0F] = now.tm_hour
    packet[0x10] = int(str(now.tm_year)[2:])
    packet[0x11] = now.tm_wday
    packet[0x12] = now.tm_mday
    packet[0x13] = now.tm_mon
    try:
        packet[0x18:0x1C] = bytes(reversed(socket.inet_aton(address)))
    except OSError:
        packet[0x18:0x1C] = bytes(4)
    packet[0x26] = 6

    checksum = 0xBEAF
    for byte in packet:
        checksum = (checksum + byte) & 0xFFFF
    packet[0x20] = checksum & 0xFF
    packet[0x21] = checksum >> 8
    return bytes(packet)


async def _scan(
    target: str,
    timeout: float,
    local_ip: str | None = None,
    first_only: bool = False,
    port: int = DEFAULT_PORT,
    quiet: float | None = None,
) -> list[Found]:
    """Send one probe and collect the Broadlink devices that answered, whatever their type.

    Every reply is logged: when a unit cannot be added, the log is the only place that
    tells a silent network from a device of a type the integration does not speak to.

    Devices answer a probe within a fraction of a second, so once one has answered, the
    rest of the timeout is spent waiting for nobody. With `quiet` the search ends when
    that many seconds have passed since the latest reply.
    """
    packet = _probe_packet(local_ip or _local_ip())
    found: dict[str, Found] = {}

    try:
        address = await _resolve(target, port)
    except OSError as err:
        _LOGGER.debug("probe %s: cannot send: %s", target, err)
        return []
    loop = asyncio.get_running_loop()
    transport, datagrams = await _udp_endpoint(socket.SO_REUSEADDR, socket.SO_BROADCAST)
    try:
        transport.sendto(packet, address)
        if errors := datagrams.send_errors():
            _LOGGER.debug("probe %s: cannot send: %s", target, errors[0])
            return []
        deadline = loop.time() + timeout
        while (left := deadline - loop.time()) > 0:
            try:
                async with asyncio.timeout(left):
                    received = await datagrams.received.get()
            except TimeoutError:
                break
            if isinstance(received, Exception):
                raise received
            response, addr = received
            if len(response) < 0x40:
                _LOGGER.debug(
                    "probe %s: reply from %s is too short (%s bytes), ignored",
                    target,
                    addr[0],
                    len(response),
                )
                continue
            devtype = response[0x34] | response[0x35] << 8
            mac = bytes(reversed(response[0x3A:0x40])).hex()
            unit: Found = {"host": addr[0], "mac": mac, "devtype": devtype}
            if len(response) > 0x7F:
                unit["locked"] = bool(response[0x7F])
            _LOGGER.debug(
                "probe %s: reply from %s, MAC %s, device type %#06x, locked: %s",
                target,
                addr[0],
                mac,
                devtype,
                _yes_no(unit.get("locked")),
            )
            found[mac] = unit
            if first_only:
                break
            if quiet is not None:
                deadline = min(deadline, loop.time() + quiet)
    finally:
        transport.close()

    if not found:
        _LOGGER.debug("probe %s: no reply on UDP port %s within %s s", target, port, timeout)
    return list(found.values())


async def discover(
    timeout: float = 6.0,
    local_ip: str | None = None,
    attempts: int = 2,
    quiet: float | None = None,
) -> list[Found]:
    """Discover air conditioners on the network.

    Devices answer the probe with their address, MAC and type, so entering them by hand
    is unnecessary. Only air conditioners are returned; other Broadlink gear is filtered
    out; the air conditioners of other types are taken experimentally, see
    `EXPERIMENTAL_DEVICE_TYPES`. `quiet` is for a search somebody is waiting for, see `_scan`.
    """
    found: list[Found] = []
    for _ in range(max(1, attempts)):
        found = [
            device
            for device in await _scan("255.255.255.255", timeout, local_ip, quiet=quiet)
            if device.get("devtype") in AC_DEVICE_TYPES
        ]
        if found:
            break

    return found


async def probe(
    host: str, timeout: float = MANUAL_PROBE_TIMEOUT, port: int = DEFAULT_PORT
) -> Found | None:
    """Ask a single address what it is.

    Aimed at one address the probe also works past a router that drops broadcasts. The
    reply is returned whatever the device type, so the caller can tell an address nothing
    answers from apart from a Broadlink device that is not a supported air conditioner.
    """
    found = await _scan(host, timeout, first_only=True, port=port)
    return found[0] if found else None


async def research(
    host: str,
    mac: str,
    devtype: int,
    port: int = DEFAULT_PORT,
    timeout: float = RESEARCH_TIMEOUT,
) -> None:
    """Write to the log what a Broadlink device of an unknown type answers.

    A heat pump, a dehumidifier or an air conditioner of a type nobody has seen yet
    cannot be decoded, but its answers are what support for it is built from. The device
    is asked the way an air conditioner is: the hello, a session, then the settings and
    the sensor frame, each once and briefly. The bytes are written raw, at warning level,
    so they show up without debug logging. Nothing here raises: whatever goes wrong
    becomes part of the line.

    A module of the Intelligent AC app speaks JSON over the same channel, so it is asked
    one read of its whole state instead, and the line tells whether the module says it
    is locked. Nothing is ever written to any of them.
    """
    device = AcDevice(host, mac, port, timeout, devtype)
    reply = b""
    try:
        reply = await device._roundtrip(_probe_packet(_local_ip()), timeout)
        parts = [f"hello: {_answered(reply)}"]
    except (AcError, OSError) as err:
        parts = [f"hello: {_silence(err)}"]
    tcl = devtype in TCL_DEVICE_TYPES
    # A module bound in the app may be locked: the hello says so in byte 0x7F, and such a
    # module refuses the session.
    parts.append(f"locked: {_yes_no(bool(reply[0x7F]) if len(reply) > 0x7F else None)}")
    if tcl:
        questions = {"state": _tcl_get()}
    else:
        questions = {
            name: device._wrap(
                bytes([0xBB, 0x00, 0x06, 0x80, 0x00, 0x00, 0x02, 0x00, selector, 0x01])
            )
            for name, selector in (("settings", 0x11), ("sensor", 0x21))
        }
    try:
        await device.authenticate()
    except (AcError, OSError) as err:
        refusal = f"no session, {_silence(err)}"
        parts += [f"{name}: {refusal}" for name in questions]
    else:
        for name, frame in questions.items():
            try:
                answer = await device._send(0x6A, frame, timeout)
            except (AcError, OSError) as err:
                parts.append(f"{name}: {_silence(err)}")
            else:
                parts.append(f"{name}: {_tcl_state(answer) if tcl else _answered(answer)}")
    _LOGGER.warning(
        "AirCore: device type 0x%04X at %s is not supported yet. What it answered — %s — "
        "please open an issue «Another device» with this line and the model of the device",
        devtype,
        host,
        ", ".join(parts),
    )


def _yes_no(flag: bool | None) -> str:
    return "unknown" if flag is None else "yes" if flag else "no"


def _tcl_get() -> bytes:
    """The JSON frame that asks a module of the Intelligent AC app for its whole state.

    Its length counts from the magic on; the checksum adds up everything but itself and
    the length, starting from 0xBEAF. Action 1 reads, and the empty body asks for all.
    """
    body = b"{}"
    frame = bytearray(14 + len(body))
    frame[0:2] = (12 + len(body)).to_bytes(2, "little")
    frame[2:6] = TCL_MAGIC
    frame[8] = 0x01
    frame[9] = 0x0B
    frame[10:14] = len(body).to_bytes(4, "little")
    frame[14:] = body
    checksum = (0xBEAF + sum(frame[2:6]) + sum(frame[8:])) & 0xFFFF
    frame[6:8] = checksum.to_bytes(2, "little")
    return bytes(frame)


def _tcl_state(data: bytes) -> str:
    """The JSON a module of the Intelligent AC app answered, or the raw bytes.

    The text is written again from the decoded value, so whatever it holds stays on one
    line, and the fields named like a network, a password or a key are left out.
    """
    length = int.from_bytes(data[0:2], "little")
    body = data[14 : 2 + length]
    if data[2:6] != TCL_MAGIC or len(body) != length - 12:
        return _answered(data)
    try:
        state = json.loads(body)
    except ValueError:
        return _answered(data)
    return json.dumps(_without_secrets(state), separators=(",", ":"))


def _without_secrets(value: object) -> object:
    if isinstance(value, dict):
        return {
            key: _without_secrets(item)
            for key, item in value.items()
            if not any(word in str(key).lower() for word in SECRET_WORDS)
        }
    if isinstance(value, list):
        return [_without_secrets(item) for item in value]
    return value


def _answered(data: bytes) -> str:
    return data.hex() if data else "empty"


def _silence(err: Exception) -> str:
    if isinstance(err, AcNoAnswerError):
        return "did not answer"
    return f"failed ({err})"
