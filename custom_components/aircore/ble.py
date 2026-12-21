"""Setting up the WiFi of a newer module over Bluetooth, and controlling a bound one.

A newer module in setup mode (the remote's WiFi reset, the same step the vendor app asks
for) advertises over Bluetooth as ``AC-XXXX``. It takes the network to join in a plain
message on its write characteristic and answers on the notify one with its MAC and its
passcode: setup mode is the one moment the module hands the passcode out. The module
stays unbound from any vendor account, so the vendor app can still add it later.

A module that is bound to the vendor account answers no passcode request on the network
and takes no session with the passcode its cloud lists. Over Bluetooth it does take
control, and the key of that road is not secret: the client picks the session key and
the module only checks the opener against MD5 of a fixed value of the firmware and the
MAC, which the advertisement carries. The passcode from the cloud, sent in one short
message once the session is open, unlocks the control for 32 minutes. The link is held
between polls, and the session is opened anew every half hour, before that runs out,
and whenever the module falls silent.

The messages are the frames of the local channel, ``a5 a5 | length | type | serial |
payload | CRC-16``, one frame per write without response and one per notification —
with two differences from the road over the network: the length counts the checksum in,
and the frames that carry the passcode or the frames of the unit have no serial number
of their own; the counter that keeps them apart travels inside the encryption.

The setup message carries five length-prefixed fields: network name, network password,
an access code (left empty) and the two addresses of the AUX Home cloud the module
registers with. The addresses are written to the module for good, so those of the region
of the country of Home Assistant are sent; the defaults of the firmware lead to the cloud
in China.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import logging
import os
from typing import TYPE_CHECKING, Any

from .aplus import (
    MAGIC,
    MAX_PASSCODE,
    PASSCODE,
    REPLY,
    SESSION,
    SESSION_TIMEOUT,
    AcSessionLost,
    crc16,
    decrypt,
    encrypt,
    pack,
    unpack,
)
from .auxhome import region_of
from .device import AcAuthError, AcDevice, AcError, AcNoAnswerError

if TYPE_CHECKING:
    from collections.abc import Callable

    from bleak.backends.device import BLEDevice
    from bleak_retry_connector import BleakClientWithServiceCache
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


# Why a module is not found over Bluetooth: Home Assistant has no Bluetooth that can
# connect, or it has, and the module is not in sight of it.
NO_BLUETOOTH = "no_bluetooth"
NOT_SEEN = "not_seen"


def look_up(hass: HomeAssistant, address: str) -> BLEDevice | str:
    """The module as the Bluetooth of Home Assistant sees it now, or why it does not.

    Without the Bluetooth integration set up, its lookups raise instead of answering.
    """
    try:
        from homeassistant.components.bluetooth import (
            async_ble_device_from_address,
            async_scanner_count,
        )
    except ImportError:
        return NO_BLUETOOTH
    try:
        if not async_scanner_count(hass, connectable=True):
            return NO_BLUETOOTH
        found = async_ble_device_from_address(hass, address, connectable=True)
    except RuntimeError:
        return NO_BLUETOOTH
    return NOT_SEEN if found is None else found


def _uuid(short: int) -> str:
    return f"0000{short:04x}-0000-1000-8000-00805f9b34fb"


SERVICE_UUID = _uuid(0xFEB3)
WRITE_UUID = _uuid(0xFED7)
NOTIFY_UUID = _uuid(0xFED8)
ADVERT_UUID = _uuid(0x2B61)

SETUP = 1
# The addresses of the AUX Home cloud per region, as the module is to reach them. Russia
# has one address for both: ru-smthome-api and ru-smthome-m2m do not resolve.
CLOUDS = {
    "eu": (b"eu-smthome-api.aux-global.com", b"eu-smthome-m2m.aux-global.com"),
    "us": (b"us-smthome-api.aux-global.com", b"us-smthome-m2m.aux-global.com"),
    "sg": (b"sg-smthome-api.aux-global.com", b"sg-smthome-m2m.aux-global.com"),
    "ru": (b"ru-smthome.aux-global.com", b"ru-smthome.aux-global.com"),
}
MAX_SSID = 32
MAX_PASSWORD = 64
# The module answers three times, 100 ms apart; the first answer is enough.
REPLY_TIMEOUT = 10.0
# Bit 4 of the status byte in the advertisement: the module is bound to a vendor account.
BOUND = 0x10


class AcBluetoothError(AcError):
    """The module could not be set up over Bluetooth."""


class AcBluetoothNoPasscode(AcBluetoothError):
    """The module took the network but kept its passcode: it was not in setup mode."""


class AcBluetoothPasscodeRefused(AcAuthError):
    """The module did not take the passcode the cloud lists, over Bluetooth.

    Trying the same passcode again opens a session and loses it once more, so the
    answer is final.
    """

    final = True


def read_advert(service_data: bytes) -> tuple[str, bool] | None:
    """MAC and whether the module is bound, from its service data; None if not ours.

    Four bytes of the state of the unit, the status byte, the MAC and a closing 01.
    """
    if len(service_data) < 11:
        return None
    return service_data[5:11].hex(), bool(service_data[4] & BOUND)


def _field(value: bytes) -> bytes:
    return bytes([len(value)]) + value


def setup_message(ssid: str, password: str, country: str = "", serial: int = 0) -> bytes:
    """The frame that tells the module which network to join and which cloud to use."""
    name, secret = ssid.encode(), password.encode()
    if not 0 < len(name) <= MAX_SSID or len(secret) > MAX_PASSWORD:
        raise ValueError("network name of 1-32 bytes and password of up to 64 bytes")
    http, m2m = CLOUDS[region_of(country)]
    payload = _field(name) + _field(secret) + _field(b"") + _field(http) + _field(m2m)
    return pack(SETUP, serial, payload)


def read_setup_reply(payload: bytes) -> tuple[str, bytes | None]:
    """MAC and passcode from the answer to the setup message.

    Two bytes of result (taken for a result and an error code; both are zero on the
    units seen so far), the MAC preceded by its length, then the passcode
    preceded by its length; a module that was not in setup mode sends a passcode of
    length 0.
    """
    if len(payload) >= 2:
        _LOGGER.debug("setup answer: result %02x, error code %02x", payload[0], payload[1])
    if len(payload) < 10 or payload[2] != 6:
        raise AcBluetoothError(f"setup answer not understood: {payload.hex()}")
    mac = payload[3:9].hex()
    size = payload[9]
    if size == 0:
        return mac, None
    if len(payload) < 10 + size:
        raise AcBluetoothError(f"setup answer cut short: {len(payload)} bytes")
    return mac, payload[10 : 10 + size]


async def set_up(
    device: BLEDevice, ssid: str, password: str, country: str = ""
) -> tuple[str, bytes]:
    """Send the network to the module over Bluetooth and return its MAC and passcode.

    ``device`` is the BLEDevice Home Assistant knows the module by; ``country`` picks the
    region of the cloud the module is told to use. The module joins the network after it
    has answered, so the answer is all that is waited for here.
    """
    # Imported here: Bluetooth comes with Home Assistant, the tests of the rest do not
    # need it.
    from bleak.exc import BleakError
    from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

    frame = setup_message(ssid, password, country)
    answers: asyncio.Queue[bytes] = asyncio.Queue()
    try:
        client = await establish_connection(
            BleakClientWithServiceCache, device, device.name or device.address, max_attempts=3
        )
    except (BleakError, TimeoutError) as err:
        raise AcBluetoothError(f"cannot connect to {device.address} over Bluetooth: {err}") from err
    try:
        if client.mtu_size - 3 < len(frame):
            raise AcBluetoothError(
                f"the Bluetooth link carries {client.mtu_size - 3} bytes at a time, the setup "
                f"message is {len(frame)}"
            )
        await client.start_notify(NOTIFY_UUID, lambda _, data: answers.put_nowait(bytes(data)))
        await client.write_gatt_char(WRITE_UUID, frame, response=False)
        _LOGGER.debug("%s: network sent over Bluetooth, %s bytes", device.address, len(frame))
        async with asyncio.timeout(REPLY_TIMEOUT):
            while True:
                parsed = unpack(await answers.get())
                if parsed is None:
                    continue
                kind, _, payload = parsed
                if kind != REPLY + SETUP:
                    _LOGGER.debug("%s: message of type %#06x ignored", device.address, kind)
                    continue
                mac, passcode = read_setup_reply(payload)
                break
    except TimeoutError as err:
        raise AcBluetoothError(f"{device.address} did not answer the setup message") from err
    except BleakError as err:
        raise AcBluetoothError(f"Bluetooth exchange with {device.address} failed: {err}") from err
    finally:
        with contextlib.suppress(BleakError):
            await client.disconnect()
    if passcode is None:
        raise AcBluetoothNoPasscode(
            f"{mac} took the network but kept its passcode: it was not in setup mode"
        )
    _LOGGER.debug("%s: passcode of %s bytes received over Bluetooth", mac, len(passcode))
    return mac, passcode


# Controlling a unit through a module that is bound to the vendor account.

CONTROL = 11
# Sub-command 2 of the passcode message: the passcode check that unlocks the control.
GRANT = 2
# What the module answers when the passcode is not the one it keeps.
GRANT_REFUSED = 5
# The answer the module sends when the session key was taken: a counter, then OK.
SESSION_TAKEN = b"OK"
# The fixed value of the firmware, ten raw bytes: with the MAC it guards the session.
SESSION_SOURCE = bytes.fromhex("31e6f76259c08feb78e0")
# The longest frame of the channel is the one that opens a session.
SESSION_FRAME = 58
# How the module answers a message of type N over Bluetooth.
BLE_REPLY = REPLY
# The passcode unlocks the control for 32 minutes; the session is opened anew a little
# before that, so a poll never meets a module that has locked it again.
GRANT_LIFETIME = 30 * 60


def _frame(kind: int, payload: bytes) -> bytes:
    """Build a message of the Bluetooth channel.

    Two differences from the road over the network: the length counts the checksum in,
    and the checksum closes a frame that is taken as a whole — read back, it is zero.
    """
    body = MAGIC + (len(payload) + 8).to_bytes(2, "little") + kind.to_bytes(2, "little")
    body += payload
    return body + crc16(body).to_bytes(2, "big")


def _parse(message: bytes) -> tuple[int, bytes] | None:
    """Type and payload of a message from the module, or None when it is damaged."""
    if len(message) < 8 or message[:2] != MAGIC:
        return None
    if int.from_bytes(message[2:4], "little") != len(message):
        return None
    if crc16(message) != 0:
        return None
    return int.from_bytes(message[4:6], "little"), message[6:-2]


class BleAcDevice(AcDevice):
    """A unit behind a module that is bound to the vendor account: the Bluetooth road.

    The passcode from the cloud is what unlocks the control here; the session key is
    chosen by this device and guarded by nothing secret. The link is held between polls;
    the session is opened anew when the passcode is about to lose its effect, and after
    the module fell silent.
    """

    transport = "ble"

    # A bound module is not controlled without its passcode.
    passcode: bytes

    def __init__(
        self,
        ble_device: BLEDevice,
        mac: str,
        passcode: bytes,
        timeout: float = 5.0,
        lookup: Callable[[], BLEDevice | None] | None = None,
    ) -> None:
        """``lookup`` gives the module as Home Assistant sees it now, before each link.

        The adapter or proxy that reaches the module may change while it is polled, and
        a link through the one that saw it first would then fail.
        """
        if not passcode:
            raise ValueError("a bound module is controlled over Bluetooth with its passcode")
        super().__init__(ble_device.address, mac, timeout=timeout)
        self.ble_device = ble_device
        self.passcode = passcode
        self._lookup = lookup
        self._client: BleakClientWithServiceCache | None = None
        self._answers: asyncio.Queue[bytes] = asyncio.Queue()
        self._session_key = b""
        self._granted_at = 0.0
        # The links being dropped, held until they are: a task nobody holds may vanish.
        self._dropping: set[asyncio.Task[Any]] = set()
        # The counter inside the encryption: the module takes the next one only when it
        # is greater than the last and no more than 63 ahead.
        self._counter = 0

    def close(self) -> None:
        """Drop the Bluetooth link; the next request opens a new session."""
        client, self._client = self._client, None
        self._session_key = b""
        self._authenticated = False
        # What a link that is gone left behind belongs to no session that follows.
        self._answers = asyncio.Queue()
        if client is not None:

            async def drop() -> None:
                with contextlib.suppress(Exception):
                    await client.disconnect()

            with contextlib.suppress(RuntimeError):
                task = asyncio.get_running_loop().create_task(drop())
                self._dropping.add(task)
                task.add_done_callback(self._dropping.discard)

    async def _connect(self) -> None:
        """Open the Bluetooth link.

        The module carries a whole frame per write: a link that carries less than the
        session frame is of no use.
        """
        from bleak.exc import BleakError
        from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

        self.close()
        if self._lookup is not None and (seen := self._lookup()) is not None:
            self.ble_device = seen
        try:
            client = await establish_connection(
                BleakClientWithServiceCache,
                self.ble_device,
                self.ble_device.name or self.ble_device.address,
                max_attempts=3,
            )
        except (BleakError, TimeoutError) as err:
            raise AcNoAnswerError(
                f"device {self.ble_device.address} cannot be reached over Bluetooth: {err}"
            ) from err
        if client.mtu_size - 3 < SESSION_FRAME:
            with contextlib.suppress(BleakError):
                await client.disconnect()
            raise AcBluetoothError(
                f"the Bluetooth link to {self.ble_device.address} carries "
                f"{client.mtu_size - 3} bytes at a time, a session needs {SESSION_FRAME}"
            )
        answers = self._answers
        try:
            await client.start_notify(NOTIFY_UUID, lambda _, data: answers.put_nowait(bytes(data)))
        except BleakError as err:
            with contextlib.suppress(BleakError):
                await client.disconnect()
            raise AcNoAnswerError(
                f"device {self.ble_device.address} took no notifications over Bluetooth: {err}"
            ) from err
        self._client = client

    async def _write(self, message: bytes) -> None:
        """Send one frame; a broken link is a lost session."""
        from bleak.exc import BleakError

        if self._client is None:
            raise AcSessionLost(f"the Bluetooth link to {self.mac} is closed")
        try:
            await self._client.write_gatt_char(WRITE_UUID, message, response=False)
        except (BleakError, AttributeError) as err:
            self.close()
            raise AcSessionLost(f"the Bluetooth link to {self.mac} was lost: {err}") from err

    async def _reply(self, kinds: tuple[int, ...], key: bytes, timeout: float) -> bytes:
        """The decrypted payload of the next message of these kinds, counter included."""
        deadline = asyncio.get_running_loop().time() + timeout
        while True:
            left = deadline - asyncio.get_running_loop().time()
            if left <= 0:
                raise AcNoAnswerError(f"device {self.host} did not respond")
            try:
                raw = await asyncio.wait_for(self._answers.get(), left)
            except TimeoutError as err:
                raise AcNoAnswerError(f"device {self.host} did not respond") from err
            parsed = _parse(raw)
            if parsed is None:
                _LOGGER.debug("%s: damaged message over Bluetooth ignored", self.mac)
                continue
            got, ciphertext = parsed
            if got not in kinds:
                # Only the type is logged: a message of another kind may carry the passcode.
                _LOGGER.debug(
                    "%s: message of type %#06x, %s bytes ignored", self.mac, got, len(ciphertext)
                )
                continue
            plain = decrypt(key, ciphertext)
            if plain is None:
                _LOGGER.debug("%s: message of type %#06x did not decrypt", self.mac, got)
                continue
            return plain

    async def authenticate(self) -> None:
        """Open a Bluetooth session and unlock the control with the passcode.

        The session key is chosen here and guarded only by the fixed value of the
        firmware and the MAC; the module answers OK encrypted with the key it has just
        taken. The passcode travels in the passcode message, and the module revokes the
        session when it is not the one it keeps — there is no lockout, but nothing is
        gained by trying the same passcode again.
        """
        await self._connect()
        key = os.urandom(16)
        opener = hashlib.md5(SESSION_SOURCE + self._mac_bytes()).digest()
        await self._write(
            _frame(
                SESSION,
                (1).to_bytes(2, "little") + encrypt(opener, key) + hashlib.md5(key).digest(),
            )
        )
        plain = await self._reply((BLE_REPLY + SESSION,), key, min(self.timeout, SESSION_TIMEOUT))
        # The OK comes after the counter of the module; a module that took no key
        # answers encrypted with a zero key, which reads as something else.
        if plain[2:4] != SESSION_TAKEN:
            self.close()
            raise AcAuthError(
                f"device {self.ble_device.address} did not take the session over Bluetooth"
            )
        self._session_key = key
        self._counter = 0
        code = self.passcode[:MAX_PASSCODE]
        grant = self._counter.to_bytes(2, "little") + bytes([GRANT, len(code)]) + code
        self._counter += 1
        await self._write(_frame(PASSCODE, encrypt(key, grant)))
        answer = await self._reply((BLE_REPLY + PASSCODE,), key, min(self.timeout, SESSION_TIMEOUT))
        status = answer[2] if len(answer) > 2 else GRANT_REFUSED
        if status != 0:
            self.close()
            raise AcBluetoothPasscodeRefused(
                f"device {self.ble_device.address} did not take the passcode over Bluetooth: "
                "the passcode the cloud lists is not the one the module keeps"
            )
        self._authenticated = True
        self._granted_at = asyncio.get_running_loop().time()
        _LOGGER.debug("%s: Bluetooth session open, the passcode taken", self.mac)

    async def _exchange(self, frame: bytes) -> bytes:
        """Send a frame to the unit and return the frame it answers with.

        The module sends frames of its own accord as well, and its answers carry no
        serial number over Bluetooth: the first frame of the unit that comes back is
        taken for the answer.
        """
        # An answer that came too late for the previous request is no answer to this one.
        while not self._answers.empty():
            self._answers.get_nowait()
        plain = self._counter.to_bytes(2, "little") + frame
        self._counter = self._counter % 0xFFFF + 1
        await self._write(_frame(CONTROL, encrypt(self._session_key, plain)))
        while True:
            # The module answers the session and the passcode with 0x1000 + N, but the
            # frames of the unit come back under the type of the request itself.
            plain = await self._reply(
                (BLE_REPLY + CONTROL, CONTROL), self._session_key, self.timeout
            )
            if plain[2:3] == b"\xbb":
                return plain[2:]
            _LOGGER.debug("%s: a frame of the unit ignored: %s", self.mac, plain[2:10].hex())

    async def _request(self, payload: bytes) -> bytes:
        """Carry a request the way the older transport does: length-prefixed in and out.

        A link that dropped is routine, so a lost session is opened again at once. So is
        a session whose passcode is about to lose its effect. Silence is not: the link is
        dropped to start clean, and the caller decides whether to ask again.
        """
        frame = payload[2 : 2 + payload[0]]
        if (
            self._authenticated
            and asyncio.get_running_loop().time() - self._granted_at >= GRANT_LIFETIME
        ):
            _LOGGER.debug("%s: the passcode is about to lose its effect, new session", self.mac)
            self.close()
        if not self._authenticated:
            await self.authenticate()
        try:
            answer = await self._answer(frame)
        except AcSessionLost as err:
            _LOGGER.debug("%s: %s, opening a new session", self.mac, err)
            await self.authenticate()
            answer = await self._answer(frame)
        return len(answer).to_bytes(2, "little") + answer

    async def _answer(self, frame: bytes) -> bytes:
        try:
            return await self._exchange(frame)
        except AcNoAnswerError:
            self.close()
            raise

    async def read_firmware_version(self) -> int:
        """Not available: this road carries no request that returns the version alone."""
        raise AcError("the firmware version is not read from this kind of module")
