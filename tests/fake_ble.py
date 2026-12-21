"""The GATT side of a newer module that is bound to the vendor account.

It answers the way the firmware of 62031 does, as far as the control road goes: a
session opens with a key the client chose and guarded with the fixed value and the MAC,
the passcode check unlocks the control, and the frames of the unit travel encrypted
after that, counted, one per notification.
"""

import hashlib
import sys
import types
from unittest.mock import patch

from custom_components.aircore.aplus import MAGIC, REPLY, crc16, decrypt, encrypt
from custom_components.aircore.ble import CONTROL, NOTIFY_UUID, PASSCODE, SESSION, WRITE_UUID

from .data import MAC, SENSOR_WORKING, STATE_SAMPLE

SELECTOR_SETTINGS = 0x11
SELECTOR_SENSOR = 0x21


class FakeBleModule:
    """The module side of the Bluetooth road: sessions, grants and unit frames."""

    def __init__(
        self,
        mac: str = MAC,
        passcode: bytes = b"Zx9Qw7Er5T",
        mtu: int = 247,
        settings: bytes = STATE_SAMPLE,
        sensor: bytes = SENSOR_WORKING,
    ) -> None:
        self.address = ":".join(mac[at : at + 2] for at in range(0, len(mac), 2)).upper()
        self.name = "AC-898A"
        self.mac = mac
        self.passcode = passcode
        self.mtu_size = mtu
        self.settings = bytes(settings)
        self.sensor = bytes(sensor)
        self.notify = None
        self.written: list[bytes] = []
        self.disconnected = False
        self.noise = False
        self.session_key: bytes | None = None
        self.granted = False
        self.rx_counter = -1
        self.tx_counter = 0
        self.grants = 0
        self.refusals = 0
        # Whether the right to control has run out: the module then ignores the frames
        # of the unit until a new session takes the passcode again.
        self.expired = False
        # Whether every frame of the unit is answered twice, the second one late.
        self.twice = False
        self.notify_fails = False

    async def start_notify(self, uuid, callback) -> None:
        assert uuid == NOTIFY_UUID
        if self.notify_fails:
            from bleak.exc import BleakError

            raise BleakError("notifications refused")
        self.notify = callback

    async def write_gatt_char(self, uuid, data, response) -> None:
        assert uuid == WRITE_UUID
        assert response is False
        self.written.append(bytes(data))
        self._handle(bytes(data))

    async def disconnect(self) -> None:
        self.disconnected = True

    def _send(self, kind: int, plain: bytes) -> None:
        """Answer the way the module does: counter inside, encrypted.

        The session and the passcode come back as 0x1000 + N; the frames of the unit
        come back under the type of the request itself, as the module really sends them.
        """
        if self.noise:
            self.notify(None, bytearray(b"not a frame at all"))
        payload = encrypt(self.session_key, self.tx_counter.to_bytes(2, "little") + plain)
        self.tx_counter = self.tx_counter % 0xFFFF + 1
        frame = MAGIC + (len(payload) + 8).to_bytes(2, "little")
        answer_type = kind if kind == CONTROL else REPLY + kind
        frame += answer_type.to_bytes(2, "little") + payload
        self.notify(None, bytearray(frame + crc16(frame).to_bytes(2, "big")))

    def _handle(self, frame: bytes) -> None:
        assert crc16(frame) == 0, "the module checks the checksum of the whole frame"
        kind = int.from_bytes(frame[4:6], "little")
        if kind == SESSION:
            opener = hashlib.md5(
                bytes.fromhex("31e6f76259c08feb78e0") + bytes.fromhex(self.mac)
            ).digest()
            key = decrypt(opener, frame[8:40])
            taken = key is not None and frame[0x28:0x38] == hashlib.md5(key[:16]).digest()
            self.session_key = key[:16] if taken else None
            self.granted = False
            self.rx_counter = -1
            self.tx_counter = 0
            self._send(SESSION, b"OK" if taken else b"no")
        elif kind == PASSCODE:
            plain = decrypt(self.session_key, frame[6:-2])
            counter, sub, size = plain[:2], plain[2], plain[3]
            self._count(counter)
            if sub == 2 and size == 0x0A and plain[4:14] == self.passcode:
                self.granted = True
                self.expired = False
                self.grants += 1
                self._send(PASSCODE, b"\x00\x00\x00")
            else:
                self.refusals += 1
                self._send(PASSCODE, bytes([5, 0, 0]))
                # A passcode that is not its own takes the session away as well.
                self.session_key = None
        elif kind == CONTROL:
            plain = decrypt(self.session_key, frame[6:-2])
            self._count(plain[:2])
            assert self.granted, "the module ignores the frames of the unit without a grant"
            if self.expired:
                return
            # The selector of a request sits at the ninth byte of the frame of the unit.
            answer = self.settings if plain[10] == SELECTOR_SETTINGS else self.sensor
            self._send(CONTROL, answer)
            if self.twice:
                self._send(CONTROL, answer)

    def _count(self, counter: bytes) -> None:
        seen = int.from_bytes(counter, "little")
        assert 0 < seen - self.rx_counter <= 63, (
            f"the counter went {self.rx_counter} -> {seen}, the module drops that"
        )
        self.rx_counter = seen


def bluetooth_sees(module, scanners: int = 1, set_up: bool = True):
    """The Bluetooth of Home Assistant reduced to the lookups AirCore makes.

    ``scanners`` is how many adapters and proxies can connect; without the Bluetooth
    integration set up, its lookups raise, as they do in Home Assistant.
    """
    stub = types.ModuleType("homeassistant.components.bluetooth")

    def scanner_count(hass, connectable=True) -> int:
        if not set_up:
            raise RuntimeError("BluetoothManager has not been set")
        return scanners

    stub.async_scanner_count = scanner_count
    stub.async_ble_device_from_address = lambda hass, address, connectable=True: module
    return patch.dict(sys.modules, {"homeassistant.components.bluetooth": stub})
