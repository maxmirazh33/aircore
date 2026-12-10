"""Reading the passcode of a newer module from the AUX Home cloud."""

import asyncio
import base64

from cryptography.hazmat.primitives import padding, serialization
from cryptography.hazmat.primitives.asymmetric import padding as rsa_padding
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import pytest

from custom_components.aircore.auxhome import (
    ACCOUNT_KEY,
    COUNTRIES,
    DEVICES_PATH,
    HOST,
    LOGIN_PATH,
    PUBLIC_KEY_PATH,
    AuxHomeAuthError,
    AuxHomeClient,
    AuxHomeError,
    AuxHomeLockedError,
    AuxHomeNoPasscode,
    AuxHomeUnitMissing,
    encrypt_password,
    find_unit,
    scramble_account,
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


@pytest.fixture
async def session(aioclient_mock):
    """A session that answers from the mock and is closed after the test.

    No running Home Assistant is needed: the older test plugins take the shutdown thread
    of its executor for a thread the test left behind.
    """
    client_session = aioclient_mock.create_session(asyncio.get_running_loop())
    yield client_session
    await client_session.close()


def _cloud(aioclient_mock, login: dict, devices: dict | None = None) -> None:
    aioclient_mock.get(HOST + PUBLIC_KEY_PATH, json={"code": 200, "data": PUBLIC})
    aioclient_mock.post(HOST + LOGIN_PATH, **login)
    if devices is not None:
        aioclient_mock.get(HOST + DEVICES_PATH, json=devices)


async def test_passcode_is_read_for_the_unit(aioclient_mock, session) -> None:
    _cloud(
        aioclient_mock,
        {"json": {"code": 200, "data": {"token": {"token": "t0ken"}}}},
        {"code": 200, "data": [{"deviceId": "d0", "mac": "aa"}, UNIT]},
    )
    client = AuxHomeClient(session, "PER")

    assert await client.passcode("owner@example.com", "secret", MAC) == b"Zx9Qw7Er5T"

    sign_in, devices = aioclient_mock.mock_calls[1], aioclient_mock.mock_calls[2]
    assert sign_in[2]["publicKeyBase64"] == PUBLIC
    assert "secret" not in str(sign_in[2])
    assert devices[3]["Authorization"] == "bearer t0ken"
    assert devices[3]["country"] == "PER"


@pytest.mark.parametrize(
    ("login", "failure"),
    [
        ({"json": {"code": 60009, "message": "wrong password"}}, AuxHomeAuthError),
        ({"status": 401, "json": {"code": 401}}, AuxHomeAuthError),
        ({"json": {"code": 9021, "message": "locked"}}, AuxHomeLockedError),
        ({"status": 429, "json": {"code": 429}}, AuxHomeLockedError),
        ({"status": 502, "text": "<html>bad gateway</html>"}, AuxHomeError),
        ({"json": {"code": 200, "data": {}}}, AuxHomeError),
    ],
)
async def test_sign_in_that_fails(aioclient_mock, session, login, failure) -> None:
    _cloud(aioclient_mock, login)
    client = AuxHomeClient(session, "PER")

    with pytest.raises(failure):
        await client.passcode("owner@example.com", "secret", MAC)


@pytest.mark.parametrize(
    ("devices", "failure"),
    [
        ({"code": 200, "data": [{"deviceId": "d0", "mac": "aa"}]}, AuxHomeUnitMissing),
        ({"code": 200, "data": [{**UNIT, "passcode": ""}]}, AuxHomeNoPasscode),
        ({"code": 500, "message": "busy"}, AuxHomeError),
    ],
)
async def test_unit_without_a_passcode(aioclient_mock, session, devices, failure) -> None:
    _cloud(aioclient_mock, {"json": {"code": 200, "data": {"token": {"token": "t"}}}}, devices)
    client = AuxHomeClient(session, "PER")

    with pytest.raises(failure):
        await client.passcode("owner@example.com", "secret", MAC)


async def test_cloud_that_sends_no_key(aioclient_mock, session) -> None:
    aioclient_mock.get(HOST + PUBLIC_KEY_PATH, json={"code": 200, "data": None})
    client = AuxHomeClient(session, "PER")

    with pytest.raises(AuxHomeError, match="no sign-in key"):
        await client.sign_in("owner@example.com", "secret")
