"""Reading the passcode of a newer module from the AUX Home cloud."""

import asyncio
import base64
import json

import aiohttp
from cryptography.hazmat.primitives import padding, serialization
from cryptography.hazmat.primitives.asymmetric import padding as rsa_padding
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import pytest

from custom_components.aircore.auxhome import (
    ACCOUNT_KEY,
    COUNTRIES,
    DEVICES_PATH,
    HOSTS,
    LOGIN_PATH,
    MODULE_FIRMWARE_PATH,
    PUBLIC_KEY_PATH,
    REGIONS,
    AuxHomeAccountMissing,
    AuxHomeAuthError,
    AuxHomeClient,
    AuxHomeError,
    AuxHomeLockedError,
    AuxHomeNoPasscode,
    AuxHomeRefused,
    AuxHomeUnitMissing,
    describe_unit,
    encrypt_password,
    find_unit,
    scramble_account,
    unit_keys,
)

from .data import MAC

KEY = rsa.generate_private_key(public_exponent=65537, key_size=1024)
PUBLIC = base64.b64encode(
    KEY.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
).decode()
UNIT = {
    "deviceId": "d1",
    "mac": MAC.upper(),
    "passcode": "Zx9Qw7Er5T",
    "wifi_soft_version": "00071069",
}


def test_account_is_scrambled_the_way_the_app_does() -> None:
    plain = Cipher(algorithms.AES(ACCOUNT_KEY), modes.ECB()).decryptor()
    data = plain.update(base64.b64decode(scramble_account("owner@example.com"))) + plain.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    assert unpadder.update(data) + unpadder.finalize() == b"owner@example.com"


def test_password_is_encrypted_under_the_key_of_the_server() -> None:
    """A password longer than one RSA block goes in several blocks."""
    password = "p" * 150
    data = base64.b64decode(encrypt_password(PUBLIC, password))
    blocks = [data[i : i + 128] for i in range(0, len(data), 128)]
    plain = b"".join(KEY.decrypt(block, rsa_padding.PKCS1v15()) for block in blocks)
    assert len(blocks) == 2
    assert plain == password.encode()


def test_key_that_cannot_be_read() -> None:
    with pytest.raises(AuxHomeError):
        encrypt_password(base64.b64encode(b"not a key").decode(), "secret")


def test_unit_is_found_wherever_the_reply_puts_it() -> None:
    shared = {"homes": [{"name": "Home", "devices": [{"deviceId": "d0", "mac": "aa"}, UNIT]}]}
    assert find_unit([UNIT], MAC) is UNIT
    assert find_unit(shared, MAC.upper()) is UNIT
    assert find_unit([{"deviceId": "d0", "mac": "aa"}], MAC) is None


def test_countries_are_named_by_three_letters() -> None:
    assert COUNTRIES["PE"] == "PER"
    assert COUNTRIES["RU"] == "RUS"
    assert len(COUNTRIES) == 249


class FakeResponse:
    def __init__(self, status: int, text: str) -> None:
        self.status = status
        self._text = text

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc) -> None:
        return None

    async def text(self) -> str:
        return self._text


class FakeCloud:
    """Stands in for the HTTP session: answers by path and notes every request.

    A reply may also be a dict of hosts, for a path that each regional server answers
    in its own way.

    Plain asyncio.run is used instead of the test plugin: its older releases take the
    thread that shuts down an event loop for a thread the test left behind.
    """

    def __init__(self, replies: dict[str, object]) -> None:
        self.replies = replies
        self.calls: list[tuple[str, str, dict]] = []
        self.hosts: list[str] = []

    def request(self, method: str, url: str, **kwargs) -> FakeResponse:
        host = next(host for host in HOSTS.values() if url.startswith(host + "/"))
        path = url.removeprefix(host)
        self.calls.append((method, path, kwargs))
        self.hosts.append(host)
        reply = self.replies.get(path, (404, {"code": 404, "message": "not found"}))
        if isinstance(reply, dict) and host in reply:
            reply = reply[host]
        if isinstance(reply, Exception):
            raise reply
        status, body = reply if isinstance(reply, tuple) else (200, reply)
        return FakeResponse(status, body if isinstance(body, str) else json.dumps(body))


def _cloud(login, devices=None) -> FakeCloud:
    replies = {PUBLIC_KEY_PATH: {"code": 200, "data": PUBLIC}, LOGIN_PATH: login}
    if devices is not None:
        replies[DEVICES_PATH] = devices
    return FakeCloud(replies)


def _passcode(cloud: FakeCloud) -> bytes:
    client = AuxHomeClient(cloud, "PER")
    return asyncio.run(client.secrets("owner@example.com", "secret", MAC)).passcode


def test_passcode_is_read_for_the_unit() -> None:
    cloud = _cloud(
        {"code": 200, "data": {"token": {"token": "t0ken"}}},
        {"code": 200, "data": [{"deviceId": "d0", "mac": "aa"}, UNIT]},
    )

    assert _passcode(cloud) == b"Zx9Qw7Er5T"

    (_, _, sign_in), (_, _, devices) = cloud.calls[1], cloud.calls[2]
    assert sign_in["json"]["publicKeyBase64"] == PUBLIC
    assert "secret" not in str(sign_in["json"])
    assert devices["headers"]["Authorization"] == "bearer t0ken"
    assert devices["headers"]["country"] == "PER"


@pytest.mark.parametrize(
    ("login", "failure"),
    [
        ({"code": 60009, "message": "wrong password"}, AuxHomeAuthError),
        ((401, {"code": 401}), AuxHomeAuthError),
        ({"code": 9021, "message": "locked"}, AuxHomeLockedError),
        ((429, {"code": 429}), AuxHomeLockedError),
        ((502, "<html>bad gateway</html>"), AuxHomeError),
        ({"code": 200, "data": {}}, AuxHomeError),
        (aiohttp.ClientError("offline"), AuxHomeError),
    ],
)
def test_sign_in_that_fails(login, failure) -> None:
    with pytest.raises(failure):
        _passcode(_cloud(login))


@pytest.mark.parametrize(
    ("devices", "failure"),
    [
        ({"code": 200, "data": [{"deviceId": "d0", "mac": "aa"}]}, AuxHomeUnitMissing),
        ({"code": 200, "data": [{**UNIT, "passcode": ""}]}, AuxHomeNoPasscode),
        ({"code": 500, "message": "busy"}, AuxHomeError),
    ],
)
def test_unit_without_a_passcode(devices, failure) -> None:
    cloud = _cloud({"code": 200, "data": {"token": {"token": "t"}}}, devices)

    with pytest.raises(failure):
        _passcode(cloud)


MISSING = {"code": 60107, "message": "Account does not exist"}
SIGNED_IN = {"code": 200, "data": {"token": {"token": "t0ken"}}}
KEY_REPLY = {"code": 200, "data": PUBLIC}
EU, US, SG, RU = HOSTS["eu"], HOSTS["us"], HOSTS["sg"], HOSTS["ru"]


def test_server_of_the_country_is_asked_first() -> None:
    cloud = _cloud(
        {**dict.fromkeys(HOSTS.values(), MISSING), US: SIGNED_IN}, {"code": 200, "data": [UNIT]}
    )

    assert _passcode(cloud) == b"Zx9Qw7Er5T"

    # Peru is served from the Americas: neither the key nor the units are asked elsewhere.
    assert set(cloud.hosts) == {US}


def test_account_made_under_another_country_is_found() -> None:
    cloud = _cloud(
        {US: MISSING, EU: MISSING, SG: SIGNED_IN, RU: MISSING},
        {"code": 200, "data": [UNIT]},
    )

    assert _passcode(cloud) == b"Zx9Qw7Er5T"

    # The units are asked for on the server that kept the account.
    assert cloud.hosts == [US] * 2 + [EU] * 2 + [SG] * 3


def test_server_that_cannot_be_reached_is_passed_over() -> None:
    cloud = _cloud(
        {**dict.fromkeys(HOSTS.values(), MISSING), EU: SIGNED_IN}, {"code": 200, "data": [UNIT]}
    )
    cloud.replies[PUBLIC_KEY_PATH] = {
        **dict.fromkeys(HOSTS.values(), KEY_REPLY),
        US: aiohttp.ClientError("down"),
    }

    assert _passcode(cloud) == b"Zx9Qw7Er5T"


def test_account_that_no_server_keeps() -> None:
    cloud = _cloud(MISSING)

    with pytest.raises(AuxHomeAuthError, match="no AUX Home server"):
        _passcode(cloud)

    assert set(cloud.hosts) == set(HOSTS.values())


def test_server_that_cannot_be_reached_may_keep_the_account() -> None:
    cloud = _cloud(MISSING)
    cloud.replies[PUBLIC_KEY_PATH] = {
        **dict.fromkeys(HOSTS.values(), KEY_REPLY),
        US: aiohttp.ClientError("down"),
    }

    with pytest.raises(AuxHomeError) as failure:
        _passcode(cloud)

    assert not isinstance(failure.value, AuxHomeAuthError)


NO_PERMISSION = {"code": 60500, "message": "没有权限"}


def test_refusal_of_one_server_does_not_end_the_sign_in() -> None:
    cloud = _cloud(
        {US: NO_PERMISSION, EU: SIGNED_IN, SG: MISSING, RU: MISSING},
        {"code": 200, "data": [UNIT]},
    )

    assert _passcode(cloud) == b"Zx9Qw7Er5T"


def test_refusal_is_told_with_the_words_of_the_server() -> None:
    cloud = _cloud({**dict.fromkeys(HOSTS.values(), MISSING), US: NO_PERMISSION})

    with pytest.raises(AuxHomeRefused) as failure:
        _passcode(cloud)

    # Not taken for a wrong password: the code and the message are kept for the form.
    assert not isinstance(failure.value, AuxHomeAuthError)
    assert (failure.value.code, failure.value.message) == (60500, "没有权限")


WRONG = {"code": 60009, "message": "Incorrect account or password"}


def test_account_kept_elsewhere_is_found_past_incorrect_account_or_password() -> None:
    """Every server answers so for an account it does not keep, as for a wrong password."""
    cloud = _cloud({US: WRONG, EU: WRONG, SG: WRONG, RU: SIGNED_IN}, {"code": 200, "data": [UNIT]})

    assert _passcode(cloud) == b"Zx9Qw7Er5T"


def test_wrong_password_is_told_once_every_server_refused_it() -> None:
    cloud = _cloud(WRONG)

    with pytest.raises(AuxHomeAuthError) as failure:
        _passcode(cloud)

    assert not isinstance(failure.value, AuxHomeAccountMissing)
    assert set(cloud.hosts) == set(HOSTS.values())


def test_locked_account_is_not_tried_on_other_servers() -> None:
    cloud = _cloud({"code": 9021, "message": "locked"})

    with pytest.raises(AuxHomeLockedError):
        _passcode(cloud)

    assert set(cloud.hosts) == {US}


def test_lock_warning_is_a_wrong_password_and_the_other_servers_are_asked() -> None:
    """Code 9022 warns of a lock to come and may come from a server without the account."""
    cloud = _cloud(
        {"code": 9022, "message": "Account will be locked after 5 consecutive failed attempts."}
    )

    with pytest.raises(AuxHomeAuthError) as failure:
        _passcode(cloud)

    assert not isinstance(failure.value, AuxHomeAccountMissing)
    assert set(cloud.hosts) == set(HOSTS.values())


def test_server_that_cannot_be_reached_comes_before_a_wrong_password() -> None:
    cloud = _cloud(WRONG)
    cloud.replies[PUBLIC_KEY_PATH] = {
        **dict.fromkeys(HOSTS.values(), KEY_REPLY),
        RU: aiohttp.ClientError("down"),
    }

    with pytest.raises(AuxHomeError) as failure:
        _passcode(cloud)

    assert not isinstance(failure.value, AuxHomeAuthError)


def test_regions_name_countries_and_servers_that_exist() -> None:
    assert set(REGIONS) <= set(COUNTRIES.values())
    assert set(REGIONS.values()) <= set(HOSTS)


def test_cloud_that_sends_no_key() -> None:
    cloud = FakeCloud({PUBLIC_KEY_PATH: {"code": 200, "data": None}})

    with pytest.raises(AuxHomeError, match="no sign-in key"):
        asyncio.run(AuxHomeClient(cloud, "PER").sign_in("owner@example.com", "secret"))


def test_unit_is_described_without_what_is_private() -> None:
    unit = {
        **UNIT,
        "deviceSupport": [34, 38],
        "modelId": "KFR-35GW",
        "description": "kept",
        "ssid": "Home WiFi",
        "userId": "u1",
        "deviceIp": "192.168.1.5",
        "lat": 1.5,
    }

    described = json.loads(describe_unit(unit))

    assert described["deviceSupport"] == [34, 38]
    assert described["modelId"] == "KFR-35GW"
    assert described["description"] == "kept"
    assert described["passcode"] == "<hidden, 10 characters>"
    assert described["ssid"] == "<hidden, 9 characters>"
    assert described["lat"] == "<hidden>"
    for value in ("Zx9Qw7Er5T", "Home WiFi", "u1", "192.168.1.5", "1.5"):
        assert value not in json.dumps(described)


def test_fields_named_like_a_key_are_offered_as_keys() -> None:
    unit = {
        **UNIT,
        "devKey": "00112233445566778899aabbccddeeff",
        "productKey": "abc",
        "keyIdx": 3,
        "secretKey": "",
        "aesKey": "Zx9Qw7Er5T",
        "name": "not a key",
    }

    assert unit_keys(unit, "Zx9Qw7Er5T") == (
        ("devKey", b"00112233445566778899aabbccddeeff"),
        ("devKey (hex)", bytes.fromhex("00112233445566778899aabbccddeeff")),
        ("productKey", b"abc"),
    )


def test_firmware_of_the_module_is_logged_with_the_debug_log(caplog) -> None:
    caplog.set_level("DEBUG", logger="custom_components.aircore")
    cloud = _cloud(
        {"code": 200, "data": {"token": {"token": "t0ken"}}},
        {"code": 200, "data": [UNIT]},
    )
    cloud.replies[MODULE_FIRMWARE_PATH] = {
        "code": 200,
        "data": {"version": "00062031", "url": "https://example.com/fw.bin"},
    }

    assert _passcode(cloud) == b"Zx9Qw7Er5T"

    asked = [call for call in cloud.calls if call[1] == MODULE_FIRMWARE_PATH]
    assert asked[0][2]["params"] == {"deviceId": "d1"}
    assert asked[0][2]["headers"]["Authorization"] == "bearer t0ken"
    assert '"version": "00062031"' in caplog.text


def test_firmware_of_the_module_that_the_cloud_does_not_tell(caplog) -> None:
    caplog.set_level("DEBUG", logger="custom_components.aircore")
    cloud = _cloud(
        {"code": 200, "data": {"token": {"token": "t0ken"}}},
        {"code": 200, "data": [UNIT, {"mac": "aa"}]},
    )
    cloud.replies[MODULE_FIRMWARE_PATH] = {"code": 65001, "message": "Device does not exist"}

    assert _passcode(cloud) == b"Zx9Qw7Er5T"
    assert "AUX Home tells no firmware of the module" in caplog.text


def test_firmware_of_the_module_is_not_asked_for_without_the_debug_log() -> None:
    cloud = _cloud(
        {"code": 200, "data": {"token": {"token": "t0ken"}}},
        {"code": 200, "data": [UNIT]},
    )

    assert _passcode(cloud) == b"Zx9Qw7Er5T"
    assert all(call[1] != MODULE_FIRMWARE_PATH for call in cloud.calls)


def test_unit_without_an_id_is_not_asked_about_its_firmware(caplog) -> None:
    caplog.set_level("DEBUG", logger="custom_components.aircore")
    unit = {key: value for key, value in UNIT.items() if key != "deviceId"}
    cloud = _cloud(
        {"code": 200, "data": {"token": {"token": "t0ken"}}},
        {"code": 200, "data": [unit]},
    )

    assert _passcode(cloud) == b"Zx9Qw7Er5T"
    assert all(call[1] != MODULE_FIRMWARE_PATH for call in cloud.calls)


def test_password_that_differs_from_the_passcode_is_tried_first() -> None:
    unit = {**UNIT, "password": "Pa55w0rdXY", "productKey": "abc"}

    assert unit_keys(unit, "Zx9Qw7Er5T") == (
        ("password", b"Pa55w0rdXY"),
        ("productKey", b"abc"),
    )
    hex_password = {**UNIT, "password": "0a1b2c3d4e"}
    assert unit_keys(hex_password, "Zx9Qw7Er5T") == (
        ("password", b"0a1b2c3d4e"),
        ("password (hex)", bytes.fromhex("0a1b2c3d4e")),
    )
    assert unit_keys({**UNIT, "password": "Zx9Qw7Er5T"}, "Zx9Qw7Er5T") == ()


def test_keys_of_a_unit_are_handed_over_with_the_passcode(caplog) -> None:
    caplog.set_level("DEBUG", logger="custom_components.aircore")
    cloud = _cloud(
        {"code": 200, "data": {"token": {"token": "t0ken"}}},
        {"code": 200, "data": [{**UNIT, "devKey": "k3y"}]},
    )
    client = AuxHomeClient(cloud, "PER")

    secrets = asyncio.run(client.secrets("owner@example.com", "secret", MAC))

    assert secrets.passcode == b"Zx9Qw7Er5T"
    assert secrets.keys == (("devKey", b"k3y"),)
    assert "to try as a key if the passcode fails: devKey" in caplog.text
    assert "k3y" not in caplog.text
