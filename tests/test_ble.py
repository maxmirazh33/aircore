"""Setting up the WiFi of a newer module over Bluetooth, against a module in a fake link."""

import asyncio
from unittest.mock import patch

import pytest

from custom_components.aircore.aplus import REPLY, pack, unpack
from custom_components.aircore.ble import (
    CLOUDS,
    NOTIFY_UUID,
    SETUP,
    WRITE_UUID,
    AcBluetoothError,
    AcBluetoothNoPasscode,
    AcBluetoothPasscodeRefused,
    BleAcDevice,
    read_advert,
    read_setup_reply,
    set_up,
    setup_message,
)
from custom_components.aircore.device import AcNoAnswerError, AcState

from .data import MAC, SENSOR_WORKING, STATE_SAMPLE
from .fake_ble import FakeBleModule

BleakError = pytest.importorskip("bleak.exc").BleakError

PASSCODE = b"Zx9Qw7Er5T"


def _fields(payload: bytes) -> list[bytes]:
    fields, at = [], 0
    while at < len(payload):
        size = payload[at]
        fields.append(payload[at + 1 : at + 1 + size])
        at += 1 + size
    return fields


def test_setup_message_carries_the_network_and_the_cloud_of_the_region() -> None:
    kind, serial, payload = unpack(setup_message("Home WiFi", "s3cret", "PE", serial=7))

    assert (kind, serial) == (SETUP, 7)
    # Five fields: no port, and the cloud of the region.
    assert _fields(payload) == [
        b"Home WiFi",
        b"s3cret",
        b"",
        b"us-smthome-api.aux-global.com",
        b"us-smthome-m2m.aux-global.com",
    ]


@pytest.mark.parametrize(
    ("country", "region"), [("DE", "eu"), ("", "eu"), ("XX", "eu"), ("TH", "sg"), ("RU", "ru")]
)
def test_cloud_of_the_region_of_the_country(country: str, region: str) -> None:
    fields = _fields(unpack(setup_message("Home WiFi", "s3cret", country))[2])

    assert tuple(fields[3:]) == CLOUDS[region]
    # Nothing leads the module to the cloud in China.
    assert all(b"aux-home.com" not in field for field in fields)


@pytest.mark.parametrize(("ssid", "password"), [("", "x"), ("n" * 33, "x"), ("net", "p" * 65)])
def test_network_that_does_not_fit(ssid: str, password: str) -> None:
    with pytest.raises(ValueError):
        setup_message(ssid, password)


def test_open_network_needs_no_password() -> None:
    assert _fields(unpack(setup_message("Cafe", ""))[2])[1] == b""


def test_advert_tells_the_mac_and_whether_the_module_is_bound() -> None:
    mac = bytes.fromhex(MAC)
    assert read_advert(bytes([0, 1, 0, 1, 0x01]) + mac + b"\x01") == (MAC, False)
    assert read_advert(bytes([0, 1, 0, 1, 0x31]) + mac + b"\x01") == (MAC, True)
    assert read_advert(b"\x00\x01") is None


def test_setup_reply() -> None:
    mac = bytes.fromhex(MAC)
    assert read_setup_reply(b"\x00\x00\x06" + mac + b"\x0a" + PASSCODE) == (MAC, PASSCODE)
    assert read_setup_reply(b"\x00\x00\x06" + mac + b"\x00") == (MAC, None)
    # The two bytes of result are logged, not judged: their meaning is not known for sure.
    assert read_setup_reply(b"\x01\x00\x06" + mac + b"\x0a" + PASSCODE) == (MAC, PASSCODE)
    with pytest.raises(AcBluetoothError):
        read_setup_reply(b"\x00\x00\x05" + mac[:5] + b"\x00")
    with pytest.raises(AcBluetoothError):
        read_setup_reply(b"\x00\x00\x06" + mac + b"\x0a" + PASSCODE[:4])


class FakeDevice:
    address = "AA:BB:CC:DD:EE:FF"
    name = "AC-898A"


class FakeModule:
    """The GATT side of a module in setup mode."""

    def __init__(self, passcode: bytes = PASSCODE, mtu: int = 247) -> None:
        self.mtu_size = mtu
        self.passcode = passcode
        self.notify = None
        self.written: list[bytes] = []
        self.silent = False
        self.disconnected = False
        self.noise = True

    async def start_notify(self, uuid, callback) -> None:
        assert uuid == NOTIFY_UUID
        self.notify = callback

    async def write_gatt_char(self, uuid, data, response) -> None:
        assert uuid == WRITE_UUID
        assert response is False
        self.written.append(bytes(data))
        if self.silent:
            return
        kind, serial, _ = unpack(bytes(data))
        if self.noise:
            self.notify(None, bytearray(b"not a frame"))
            self.notify(None, bytearray(pack(REPLY + 8, 0, b"info")))
        answer = b"\x00\x00\x06" + bytes.fromhex(MAC) + bytes([len(self.passcode)]) + self.passcode
        for _ in range(3):
            self.notify(None, bytearray(pack(REPLY + kind, serial, answer)))

    async def disconnect(self) -> None:
        self.disconnected = True


def _set_up(module, **kwargs):
    async def connect(*args, **kw):
        if isinstance(module, Exception):
            raise module
        return module

    with patch("bleak_retry_connector.establish_connection", side_effect=connect):
        return asyncio.run(set_up(FakeDevice(), "Home WiFi", "s3cret", **kwargs))


def test_module_takes_the_network_and_hands_out_its_passcode() -> None:
    module = FakeModule()

    assert _set_up(module, country="RU") == (MAC, PASSCODE)
    assert len(module.written) == 1
    assert module.disconnected
    assert _fields(unpack(module.written[0])[2])[3] == CLOUDS["ru"][0]


def test_module_not_in_setup_mode_keeps_the_passcode() -> None:
    module = FakeModule(passcode=b"")

    with pytest.raises(AcBluetoothNoPasscode):
        _set_up(module)
    assert module.disconnected


def test_silent_module(monkeypatch) -> None:
    monkeypatch.setattr("custom_components.aircore.ble.REPLY_TIMEOUT", 0.05)
    module = FakeModule()
    module.silent = True

    with pytest.raises(AcBluetoothError, match="did not answer"):
        _set_up(module)
    assert module.disconnected


def test_link_too_narrow_for_the_message() -> None:
    module = FakeModule(mtu=23)

    with pytest.raises(AcBluetoothError, match="bytes at a time"):
        _set_up(module)
    assert module.written == []


def test_module_out_of_reach() -> None:
    with pytest.raises(AcBluetoothError, match="cannot connect"):
        _set_up(BleakError("not found"))


def test_link_lost_during_the_exchange() -> None:
    module = FakeModule()

    async def broken(*args, **kwargs):
        raise BleakError("disconnected")

    module.write_gatt_char = broken
    with pytest.raises(AcBluetoothError, match="exchange"):
        _set_up(module)


def _run(story, device) -> None:
    async def run() -> None:
        try:
            await story()
        finally:
            device.close()

    asyncio.run(run())


def _connects(module):
    async def connect(*args, **kw):
        if isinstance(module, Exception):
            raise module
        return module

    return patch("bleak_retry_connector.establish_connection", side_effect=connect)


def test_control_reads_the_unit_over_bluetooth() -> None:
    """A bound module takes the session, the passcode and then the frames of the unit."""
    module = FakeBleModule()
    device = BleAcDevice(module, MAC, PASSCODE, timeout=0.5)

    async def story() -> None:
        assert await device.read_state() == bytes(STATE_SAMPLE)
        assert await device.read_sensor() == bytes(SENSOR_WORKING)
        # One session for both reads: the grant is asked for once.
        assert module.grants == 1
        assert device.authenticated

    with _connects(module):
        _run(story, device)
    assert module.disconnected


def test_control_ignores_the_noise_of_the_link() -> None:
    module = FakeBleModule()
    module.noise = True
    device = BleAcDevice(module, MAC, PASSCODE, timeout=0.5)

    async def story() -> None:
        assert await device.read_state() == bytes(STATE_SAMPLE)

    with _connects(module):
        _run(story, device)


def test_control_refuses_a_passcode_that_is_not_the_modules() -> None:
    """A passcode the module does not keep takes the session away and stays refused."""
    module = FakeBleModule(passcode=b"other10bcd")
    device = BleAcDevice(module, MAC, PASSCODE, timeout=0.5)

    async def story() -> None:
        with pytest.raises(AcBluetoothPasscodeRefused):
            await device.authenticate()
        assert module.refusals == 1
        assert not device.authenticated

    with _connects(module):
        _run(story, device)


def test_control_needs_a_link_that_carries_a_session() -> None:
    module = FakeBleModule(mtu=40)
    device = BleAcDevice(module, MAC, PASSCODE)

    async def story() -> None:
        with pytest.raises(AcBluetoothError, match="carries 37 bytes"):
            await device.authenticate()
        assert module.disconnected

    with _connects(module):
        _run(story, device)


def test_control_of_a_module_that_is_not_there() -> None:
    device = BleAcDevice(FakeBleModule(), MAC, PASSCODE)

    async def story() -> None:
        with pytest.raises(AcNoAnswerError):
            await device.authenticate()

    with _connects(TimeoutError("no answer")):
        _run(story, device)


def test_control_without_a_passcode_is_not_built() -> None:
    with pytest.raises(ValueError):
        BleAcDevice(FakeBleModule(), MAC, b"")


def test_session_is_held_between_polls_for_hours() -> None:
    """A real module kept answering for hours: the clock alone opens no new session."""
    module = FakeBleModule()
    device = BleAcDevice(module, MAC, PASSCODE, timeout=0.5)

    async def story() -> None:
        assert await device.read_state() == bytes(STATE_SAMPLE)
        loop = asyncio.get_running_loop()
        now = loop.time
        with patch.object(loop, "time", lambda: now() + 12 * 3600):
            assert await device.read_state() == bytes(STATE_SAMPLE)
        assert module.grants == 1
        assert not module.disconnected

    with _connects(module):
        _run(story, device)


def test_module_that_fell_silent_gets_a_new_session(monkeypatch) -> None:
    """Silence drops the link, so the next try opens a session and takes the passcode."""
    monkeypatch.setattr("custom_components.aircore.device.RETRY_PAUSE", 0)
    module = FakeBleModule()
    device = BleAcDevice(module, MAC, PASSCODE, timeout=0.2)

    async def story() -> None:
        assert await device.read_state() == bytes(STATE_SAMPLE)
        module.expired = True
        assert await device.read_state() == bytes(STATE_SAMPLE)
        assert module.grants == 2

    with _connects(module):
        _run(story, device)


def test_command_the_module_ignores_goes_out_again_in_a_new_session(monkeypatch) -> None:
    """A module that has locked the control again loses no command."""
    monkeypatch.setattr("custom_components.aircore.device.RETRY_PAUSE", 0)
    module = FakeBleModule()
    device = BleAcDevice(module, MAC, PASSCODE, timeout=0.2)

    async def story() -> None:
        state = device.parse_state(await device.read_state(), AcState())
        module.expired = True
        await device.write_state(state)
        assert module.grants == 2
        assert not module.expired

    with _connects(module):
        _run(story, device)


def test_late_answer_is_not_taken_for_the_next_one() -> None:
    """A second answer to a request that came late is dropped before the next request."""
    module = FakeBleModule()
    module.twice = True
    device = BleAcDevice(module, MAC, PASSCODE, timeout=0.5)

    async def story() -> None:
        assert await device.read_state() == bytes(STATE_SAMPLE)
        assert await device.read_sensor() == bytes(SENSOR_WORKING)
        assert device.answered_first_time

    with _connects(module):
        _run(story, device)


def test_module_that_takes_no_notifications() -> None:
    module = FakeBleModule()
    module.notify_fails = True
    device = BleAcDevice(module, MAC, PASSCODE)

    async def story() -> None:
        with pytest.raises(AcNoAnswerError, match="notifications"):
            await device.authenticate()
        assert module.disconnected

    with _connects(module):
        _run(story, device)


def test_module_is_looked_up_anew_before_each_link() -> None:
    """The adapter or proxy that reaches the module may change while it is polled."""
    first, now = FakeBleModule(), FakeBleModule()
    device = BleAcDevice(first, MAC, PASSCODE, timeout=0.5, lookup=lambda: now)
    reached = []

    async def connect(client_class, ble_device, *args, **kw):
        reached.append(ble_device)
        return ble_device

    async def story() -> None:
        assert await device.read_state() == bytes(STATE_SAMPLE)

    with patch("bleak_retry_connector.establish_connection", side_effect=connect):
        _run(story, device)
    assert reached == [now]
