"""Setting up the WiFi of a newer module over Bluetooth, and taking its passcode.

A newer module in setup mode (the remote's WiFi reset, the same step the vendor app asks
for) advertises over Bluetooth as ``AC-XXXX``. It takes the network to join in a plain
message on its write characteristic and answers on the notify one with its MAC and its
passcode: setup mode is the one moment the module hands the passcode out. The module
stays unbound from any vendor account, so the vendor app can still add it later.

The messages are the frames of the local channel, ``a5 a5 | length | type | serial |
payload | CRC-16``, one frame per write without response and one per notification.
The setup message carries five length-prefixed fields, as the AUX Home app sends them:
network name, network password, an access code the app uses (left empty) and the two
addresses of the AUX Home cloud the module registers with. The addresses are written to
the module for good, so those of the region of the country of Home Assistant are sent,
the cloud the AUX Home app of that country uses; the defaults of the firmware lead to the
cloud of the Chinese app.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import TYPE_CHECKING

from .aplus import REPLY, pack, unpack
from .auxhome import region_of
from .device import AcError

if TYPE_CHECKING:
    from bleak.backends.device import BLEDevice

_LOGGER = logging.getLogger(__name__)


def _uuid(short: int) -> str:
    return f"0000{short:04x}-0000-1000-8000-00805f9b34fb"


SERVICE_UUID = _uuid(0xFEB3)
WRITE_UUID = _uuid(0xFED7)
NOTIFY_UUID = _uuid(0xFED8)
ADVERT_UUID = _uuid(0x2B61)

SETUP = 1
# The addresses of the AUX Home cloud per region of the app, as the module is to reach
# them. Russia has a single address in the app that resolves; the -api and -m2m names
# the app also carries for it do not.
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

    Two bytes of result (the AUX Home app logs them as a result and an error code; both
    are zero on the units seen so far), the MAC preceded by its length, then the passcode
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
