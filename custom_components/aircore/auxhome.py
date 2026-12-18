"""The passcode of a newer module, read once from the AUX Home cloud.

A newer module hands its passcode out once, when it enters setup mode. A unit set up in
the AUX Home app has already given it to the app, and the module sends the same passcode
to AUX's cloud when it registers there. The cloud lists it with every device of the
account, so signing in once is enough to add the unit; from then on the integration
talks to the module locally and the account is not kept.

The sign-in: the server hands out an RSA key for the password, the email is scrambled
with a fixed key, and the country of the account goes along with it. An account lives on
one of four regional servers, which all speak the same API; the others answer that the
account does not exist. The server of the country is asked first, then
the rest in turn, so an account made under another country is found as well.
"""

from __future__ import annotations

import base64
from collections.abc import Iterable
import contextlib
import json
import logging
import time
from typing import Any, NamedTuple

import aiohttp
from cryptography.hazmat.primitives import padding, serialization
from cryptography.hazmat.primitives.asymmetric import padding as rsa_padding
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

_LOGGER = logging.getLogger(__name__)

# The regional servers of AUX Home; China has a cloud of its own. The Russian server
# answers without a region prefix.
HOSTS = {
    "eu": "https://eu-smthome-api.aux-global.com",
    "us": "https://us-smthome-api.aux-global.com",
    "sg": "https://sg-smthome-api.aux-global.com",
    "ru": "https://smthome-api.aux-global.com",
}
# The region of each country served outside Europe; every other country is served from
# Europe.
REGIONS = {
    **dict.fromkeys(("USA", "CAN", "MEX", "BRA", "ARG", "COL", "PRY", "PER", "DOM", "PRI"), "us"),
    **dict.fromkeys(
        ("THA", "MMR", "KHM", "LAO", "VNM", "PHL", "MYS", "SGP", "BRN", "IDN", "TLS", "TWN"),
        "sg",
    ),
    "CHN": "sg",
    "RUS": "ru",
}
PUBLIC_KEY_PATH = "/app/auth/getPubkey"
LOGIN_PATH = "/app/auth/login/pwd"
DEVICES_PATH = "/app/user_device"
MODULE_FIRMWARE_PATH = "/app/device/wifi_software/upgradeInfo"
USER_AGENT = "AUXAC/2.3.2 (iPhone; iOS 18.6.2; Scale/3.00)"
# The token sent before the sign-in gives one of its own; it names no user.
APP_TOKEN = (
    "MDczZTVlYzk2NTJjNGM2N2JjOWE1ZmI0YWU2NGRhMzZAZGUyMTRjNDZmOGY2NGZjMmEzNjQ1ODM5YmI1OTQyZjU="
)
ACCOUNT_KEY = b"4083aux63e3444a2"
TIMEOUT = aiohttp.ClientTimeout(total=30)
# The cloud names countries by three letters; Home Assistant keeps two.
COUNTRIES = {
    "AD": "AND",
    "AE": "ARE",
    "AF": "AFG",
    "AG": "ATG",
    "AI": "AIA",
    "AL": "ALB",
    "AM": "ARM",
    "AO": "AGO",
    "AQ": "ATA",
    "AR": "ARG",
    "AS": "ASM",
    "AT": "AUT",
    "AU": "AUS",
    "AW": "ABW",
    "AX": "ALA",
    "AZ": "AZE",
    "BA": "BIH",
    "BB": "BRB",
    "BD": "BGD",
    "BE": "BEL",
    "BF": "BFA",
    "BG": "BGR",
    "BH": "BHR",
    "BI": "BDI",
    "BJ": "BEN",
    "BL": "BLM",
    "BM": "BMU",
    "BN": "BRN",
    "BO": "BOL",
    "BQ": "BES",
    "BR": "BRA",
    "BS": "BHS",
    "BT": "BTN",
    "BV": "BVT",
    "BW": "BWA",
    "BY": "BLR",
    "BZ": "BLZ",
    "CA": "CAN",
    "CC": "CCK",
    "CD": "COD",
    "CF": "CAF",
    "CG": "COG",
    "CH": "CHE",
    "CI": "CIV",
    "CK": "COK",
    "CL": "CHL",
    "CM": "CMR",
    "CN": "CHN",
    "CO": "COL",
    "CR": "CRI",
    "CU": "CUB",
    "CV": "CPV",
    "CW": "CUW",
    "CX": "CXR",
    "CY": "CYP",
    "CZ": "CZE",
    "DE": "DEU",
    "DJ": "DJI",
    "DK": "DNK",
    "DM": "DMA",
    "DO": "DOM",
    "DZ": "DZA",
    "EC": "ECU",
    "EE": "EST",
    "EG": "EGY",
    "EH": "ESH",
    "ER": "ERI",
    "ES": "ESP",
    "ET": "ETH",
    "FI": "FIN",
    "FJ": "FJI",
    "FK": "FLK",
    "FM": "FSM",
    "FO": "FRO",
    "FR": "FRA",
    "GA": "GAB",
    "GB": "GBR",
    "GD": "GRD",
    "GE": "GEO",
    "GF": "GUF",
    "GG": "GGY",
    "GH": "GHA",
    "GI": "GIB",
    "GL": "GRL",
    "GM": "GMB",
    "GN": "GIN",
    "GP": "GLP",
    "GQ": "GNQ",
    "GR": "GRC",
    "GS": "SGS",
    "GT": "GTM",
    "GU": "GUM",
    "GW": "GNB",
    "GY": "GUY",
    "HK": "HKG",
    "HM": "HMD",
    "HN": "HND",
    "HR": "HRV",
    "HT": "HTI",
    "HU": "HUN",
    "ID": "IDN",
    "IE": "IRL",
    "IL": "ISR",
    "IM": "IMN",
    "IN": "IND",
    "IO": "IOT",
    "IQ": "IRQ",
    "IR": "IRN",
    "IS": "ISL",
    "IT": "ITA",
    "JE": "JEY",
    "JM": "JAM",
    "JO": "JOR",
    "JP": "JPN",
    "KE": "KEN",
    "KG": "KGZ",
    "KH": "KHM",
    "KI": "KIR",
    "KM": "COM",
    "KN": "KNA",
    "KP": "PRK",
    "KR": "KOR",
    "KW": "KWT",
    "KY": "CYM",
    "KZ": "KAZ",
    "LA": "LAO",
    "LB": "LBN",
    "LC": "LCA",
    "LI": "LIE",
    "LK": "LKA",
    "LR": "LBR",
    "LS": "LSO",
    "LT": "LTU",
    "LU": "LUX",
    "LV": "LVA",
    "LY": "LBY",
    "MA": "MAR",
    "MC": "MCO",
    "MD": "MDA",
    "ME": "MNE",
    "MF": "MAF",
    "MG": "MDG",
    "MH": "MHL",
    "MK": "MKD",
    "ML": "MLI",
    "MM": "MMR",
    "MN": "MNG",
    "MO": "MAC",
    "MP": "MNP",
    "MQ": "MTQ",
    "MR": "MRT",
    "MS": "MSR",
    "MT": "MLT",
    "MU": "MUS",
    "MV": "MDV",
    "MW": "MWI",
    "MX": "MEX",
    "MY": "MYS",
    "MZ": "MOZ",
    "NA": "NAM",
    "NC": "NCL",
    "NE": "NER",
    "NF": "NFK",
    "NG": "NGA",
    "NI": "NIC",
    "NL": "NLD",
    "NO": "NOR",
    "NP": "NPL",
    "NR": "NRU",
    "NU": "NIU",
    "NZ": "NZL",
    "OM": "OMN",
    "PA": "PAN",
    "PE": "PER",
    "PF": "PYF",
    "PG": "PNG",
    "PH": "PHL",
    "PK": "PAK",
    "PL": "POL",
    "PM": "SPM",
    "PN": "PCN",
    "PR": "PRI",
    "PS": "PSE",
    "PT": "PRT",
    "PW": "PLW",
    "PY": "PRY",
    "QA": "QAT",
    "RE": "REU",
    "RO": "ROU",
    "RS": "SRB",
    "RU": "RUS",
    "RW": "RWA",
    "SA": "SAU",
    "SB": "SLB",
    "SC": "SYC",
    "SD": "SDN",
    "SE": "SWE",
    "SG": "SGP",
    "SH": "SHN",
    "SI": "SVN",
    "SJ": "SJM",
    "SK": "SVK",
    "SL": "SLE",
    "SM": "SMR",
    "SN": "SEN",
    "SO": "SOM",
    "SR": "SUR",
    "SS": "SSD",
    "ST": "STP",
    "SV": "SLV",
    "SX": "SXM",
    "SY": "SYR",
    "SZ": "SWZ",
    "TC": "TCA",
    "TD": "TCD",
    "TF": "ATF",
    "TG": "TGO",
    "TH": "THA",
    "TJ": "TJK",
    "TK": "TKL",
    "TL": "TLS",
    "TM": "TKM",
    "TN": "TUN",
    "TO": "TON",
    "TR": "TUR",
    "TT": "TTO",
    "TV": "TUV",
    "TW": "TWN",
    "TZ": "TZA",
    "UA": "UKR",
    "UG": "UGA",
    "UM": "UMI",
    "US": "USA",
    "UY": "URY",
    "UZ": "UZB",
    "VA": "VAT",
    "VC": "VCT",
    "VE": "VEN",
    "VG": "VGB",
    "VI": "VIR",
    "VN": "VNM",
    "VU": "VUT",
    "WF": "WLF",
    "WS": "WSM",
    "YE": "YEM",
    "YT": "MYT",
    "ZA": "ZAF",
    "ZM": "ZMB",
    "ZW": "ZWE",
}
# Codes of a refused sign-in: a wrong email or password, an account the server does not
# keep, and too many attempts. 9022 warns that the account is locked after a few more
# failed attempts; it is no lock, and it comes also from a server that does not keep the
# account, so it is taken like any wrong email or password.
REFUSED = {60009, 9022}
ACCOUNT_MISSING = {60107}
LOCKED = {9021}


# Fields of a unit in the device list that are not written to the log: the passcode
# and anything naming the account, the network or a place.
PRIVATE_WORDS = (
    "pass",
    "pwd",
    "key",
    "token",
    "secret",
    "ssid",
    "email",
    "phone",
    "user",
    "owner",
    "account",
    "address",
    "city",
    "location",
)
PRIVATE_ENDINGS = ("ip", "lat", "lng", "lon", "latitude", "longitude")


def _private(key: str) -> bool:
    name = key.lower()
    return any(word in name for word in PRIVATE_WORDS) or name.endswith(PRIVATE_ENDINGS)


def _hidden(value: Any) -> str:
    if isinstance(value, str):
        return f"<hidden, {len(value)} characters>"
    return "<hidden>" if value not in (None, "") else "<empty>"


def describe_unit(unit: dict[str, Any]) -> str:
    """The fields of a unit in the device list for the log.

    A private field is shown by its name and the length of its value only: which
    fields the cloud keeps for a unit tells what it may need, the values are not for a
    log.
    """
    shown = {key: _hidden(value) if _private(str(key)) else value for key, value in unit.items()}
    return json.dumps(shown, ensure_ascii=False, sort_keys=True, default=str)[:4000]


# At most this many keys of a unit are tried, each one costs a few seconds of silence.
MAX_UNIT_KEYS = 4
MAX_KEY_LENGTH = 64


def unit_keys(unit: dict[str, Any], passcode: str) -> tuple[tuple[str, bytes], ...]:
    """Fields of a unit that may hold a key of its module, each with its name.

    A module the cloud has registered may build its session key from a key of its own
    rather than from the passcode. Which field that would be is not known, so the
    password of the unit comes first when it differs from the passcode, then every
    field named like a key; each as it is and also decoded when it is hex.
    """
    found: list[tuple[str, bytes]] = []

    def offer(name: str, value: Any) -> None:
        if not isinstance(value, str) or not value or len(value) > MAX_KEY_LENGTH:
            return
        if value == passcode:
            return
        found.append((name, value.encode()))
        if len(value) % 2 == 0:
            with contextlib.suppress(ValueError):
                found.append((f"{name} (hex)", bytes.fromhex(value)))

    offer("password", unit.get("password"))
    for name, value in sorted(unit.items(), key=lambda item: str(item[0])):
        if "key" in str(name).lower():
            offer(str(name), value)
    unique: dict[bytes, str] = {}
    for name, key in found:
        unique.setdefault(key, name)
    return tuple((name, key) for key, name in unique.items())[:MAX_UNIT_KEYS]


class UnitSecrets(NamedTuple):
    """What the cloud keeps for a unit that a session may be opened with."""

    passcode: bytes
    keys: tuple[tuple[str, bytes], ...] = ()


def region_of(country: str) -> str:
    """The region of the AUX Home cloud that serves a country, named by two or three letters."""
    return REGIONS.get(COUNTRIES.get(country, country), "eu")


class AuxHomeError(Exception):
    """The cloud could not be asked."""


class AuxHomeAuthError(AuxHomeError):
    """The cloud refused the email and password."""


class AuxHomeAccountMissing(AuxHomeAuthError):
    """This server keeps no account with the email; another region may."""


class AuxHomeRefused(AuxHomeError):
    """The cloud refused the sign-in for another reason, which its message names.

    A picture check after failed attempts, an account made with a phone number or a
    social login and no password, or an account the server limits: the code and the
    message of the server are kept to be shown.
    """

    def __init__(self, code: object, message: str) -> None:
        super().__init__(f"the sign-in was refused: code {code}, {message}")
        self.code = code
        self.message = message


class AuxHomeLockedError(AuxHomeError):
    """The cloud locked the account after too many attempts."""


class AuxHomeUnitMissing(AuxHomeError):
    """The account has no unit with this MAC."""


class AuxHomeNoPasscode(AuxHomeError):
    """The unit is on the account, but the cloud lists no passcode for it."""


def scramble_account(email: str) -> str:
    """The email the way the server takes it: AES-128-ECB with a fixed key."""
    padder = padding.PKCS7(128).padder()
    data = padder.update(email.encode()) + padder.finalize()
    encryptor = Cipher(algorithms.AES(ACCOUNT_KEY), modes.ECB()).encryptor()
    return base64.b64encode(encryptor.update(data) + encryptor.finalize()).decode()


def encrypt_password(public_key: str, password: str) -> str:
    """The password under the RSA key the server has just handed out."""
    try:
        key = serialization.load_der_public_key(base64.b64decode(public_key))
    except ValueError as err:
        raise AuxHomeError("the cloud sent a sign-in key that cannot be read") from err
    if not isinstance(key, RSAPublicKey):
        raise AuxHomeError("the cloud sent a sign-in key that is not RSA")
    data = password.encode()
    # PKCS#1 v1.5 leaves 11 bytes of each block to the padding.
    size = key.key_size // 8 - 11
    blocks = [
        key.encrypt(data[offset : offset + size], rsa_padding.PKCS1v15())
        for offset in range(0, max(len(data), 1), size)
    ]
    return base64.b64encode(b"".join(blocks)).decode()


def find_unit(data: Any, mac: str) -> dict[str, Any] | None:
    """The device with this MAC, wherever the reply puts it.

    Units of the account come as a plain list; shared ones may come grouped inside
    other objects, so the whole reply is looked through.
    """
    wanted = mac.replace(":", "").lower()

    def walk(node: Any, depth: int) -> dict[str, Any] | None:
        if depth > 6:
            return None
        if isinstance(node, dict):
            if str(node.get("mac", "")).replace(":", "").lower() == wanted:
                return node
            nodes: Iterable[Any] = node.values()
        elif isinstance(node, list):
            nodes = node
        else:
            return None
        for child in nodes:
            if (found := walk(child, depth + 1)) is not None:
                return found
        return None

    return walk(data, 0)


class AuxHomeClient:
    """One sign-in, one list of devices: nothing is kept afterwards."""

    def __init__(self, session: aiohttp.ClientSession, country: str) -> None:
        self._session = session
        self._country = country
        self._host = HOSTS["eu"]

    async def _call(self, method: str, path: str, token: str = APP_TOKEN, **kwargs: Any) -> Any:
        headers = {
            "Accept": "*/*",
            "Accept-Language": "en-US",
            "aid": "1",
            "os": "2",
            "country": self._country,
            "User-Agent": USER_AGENT,
            "Authorization": f"bearer {token}",
        }
        try:
            async with self._session.request(
                method, self._host + path, headers=headers, timeout=TIMEOUT, **kwargs
            ) as response:
                status, text = response.status, await response.text()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise AuxHomeError(f"the AUX Home cloud cannot be reached: {err}") from err
        try:
            reply = json.loads(text)
        except ValueError as err:
            raise AuxHomeError(f"{path}: the reply is not JSON (HTTP {status})") from err
        code = reply.get("code") if isinstance(reply, dict) else None
        if status < 400 and code == 200:
            return reply.get("data")
        message = reply.get("message", "") if isinstance(reply, dict) else ""
        _LOGGER.debug(
            "AUX Home %s%s: HTTP %s, code %s, %s", self._host, path, status, code, message
        )
        if path == LOGIN_PATH:
            if code in ACCOUNT_MISSING:
                raise AuxHomeAccountMissing(f"no account with this email: {message}")
            if code in LOCKED or status == 429:
                raise AuxHomeLockedError(f"the account is locked for now: {message}")
            if code in REFUSED or status in (401, 403):
                raise AuxHomeAuthError(f"the email or the password was refused: {message}")
            if status < 500 and code is not None:
                raise AuxHomeRefused(code, message)
        raise AuxHomeError(f"{path} failed: HTTP {status}, code {code}, {message}")

    def hosts(self) -> list[str]:
        """The servers to ask: the one of the country first, then the others."""
        own = HOSTS[region_of(self._country)]
        return [own, *(host for host in HOSTS.values() if host != own)]

    async def sign_in(self, email: str, password: str) -> str:
        """Sign in on the regional server that keeps the account, and stay with it.

        A server answers «incorrect account or password» alike to a wrong password and
        to an account it does not keep, so that answer is passed over too, and so is a
        server that cannot be reached or refuses for a reason of its own: an account kept
        by another server is still found. Only a locked account ends the sign-in at once.
        If no server signs in, a refusal of its own is reported first, then a server that
        could not be reached, as it may keep the account, then the wrong email or password.
        """
        refused: AuxHomeRefused | None = None
        unreachable: AuxHomeError | None = None
        wrong: AuxHomeAuthError | None = None
        for host in self.hosts():
            self._host = host
            try:
                token = await self._sign_in_here(email, password)
            except AuxHomeAccountMissing:
                continue
            except AuxHomeLockedError:
                raise
            except AuxHomeAuthError as err:
                wrong = wrong or err
                continue
            except AuxHomeRefused as err:
                _LOGGER.debug("AUX Home: %s refused the sign-in: %s", host, err)
                refused = refused or err
                continue
            except AuxHomeError as err:
                _LOGGER.debug("AUX Home: %s is passed over: %s", host, err)
                unreachable = err
                continue
            _LOGGER.debug("AUX Home: the account is kept by %s", host)
            return token
        if refused is not None:
            raise refused
        if unreachable is not None:
            raise unreachable
        if wrong is not None:
            raise wrong
        raise AuxHomeAuthError("no AUX Home server keeps an account with this email")

    async def _sign_in_here(self, email: str, password: str) -> str:
        public_key = await self._call("GET", PUBLIC_KEY_PATH)
        if not isinstance(public_key, str) or not public_key:
            raise AuxHomeError("the cloud sent no sign-in key")
        data = await self._call(
            "POST",
            LOGIN_PATH,
            json={
                "password": encrypt_password(public_key, password),
                "account": scramble_account(email.strip()),
                "ts": str(int(time.time() * 1000)),
                "publicKeyBase64": public_key,
            },
        )
        try:
            token: str = data["token"]["token"]
        except (KeyError, TypeError) as err:
            raise AuxHomeError("the sign-in reply carries no token") from err
        return token

    async def secrets(self, email: str, password: str, mac: str) -> UnitSecrets:
        """The passcode the cloud lists for the unit with this MAC, and its keys."""
        token = await self.sign_in(email, password)
        devices = await self._call("GET", DEVICES_PATH, token, params={"getStatus": "1"})
        unit = find_unit(devices, mac)
        if unit is None:
            raise AuxHomeUnitMissing(f"no unit with the MAC {mac} on this account")
        passcode = unit.get("passcode") or unit.get("password")
        if not isinstance(passcode, str) or not passcode:
            raise AuxHomeNoPasscode(f"the cloud lists no passcode for {mac}")
        _LOGGER.debug(
            "%s: passcode of %s characters from AUX Home, module firmware %s",
            mac,
            len(passcode),
            unit.get("wifi_soft_version"),
        )
        # What the cloud tells about the unit besides the passcode — its model and the
        # functions it has — is not read yet; the log keeps it for building that.
        _LOGGER.debug("%s: AUX Home lists the unit as %s", mac, describe_unit(unit))
        keys = unit_keys(unit, passcode)
        if keys:
            _LOGGER.debug(
                "%s: fields of the unit to try as a key if the passcode fails: %s",
                mac,
                ", ".join(name for name, _ in keys),
            )
        if _LOGGER.isEnabledFor(logging.DEBUG):
            await self._log_module_firmware(token, unit, mac)
        return UnitSecrets(passcode.encode(), keys)

    async def _log_module_firmware(self, token: str, unit: dict[str, Any], mac: str) -> None:
        """Log the firmware the cloud has for the module of the unit, for a report.

        The listing of a unit does not tell the firmware of its module for every kind of
        module; the cloud does when asked for an update. Asked only with the debug log
        on, and nothing is lost when it does not answer.
        """
        device_id = unit.get("deviceId") or unit.get("did")
        if not isinstance(device_id, str) or not device_id:
            return
        try:
            firmware = await self._call(
                "GET", MODULE_FIRMWARE_PATH, token, params={"deviceId": device_id}
            )
        except AuxHomeError as err:
            _LOGGER.debug("%s: AUX Home tells no firmware of the module: %s", mac, err)
            return
        _LOGGER.debug(
            "%s: AUX Home firmware of the module: %s",
            mac,
            json.dumps(firmware, ensure_ascii=False, sort_keys=True, default=str)[:2000],
        )
