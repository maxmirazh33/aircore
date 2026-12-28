"""Configuration flow for the integration."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import logging
import re
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    CountrySelector,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.translation import async_get_translations

from .aplus import AcPasscodeError, AcSessionLost, Probed, make_device
from .aplus import discover as discover_aplus
from .aplus import probe as probe_aplus
from .auxhome import (
    COUNTRIES,
    AuxHomeAuthError,
    AuxHomeClient,
    AuxHomeError,
    AuxHomeLockedError,
    AuxHomeNoPasscode,
    AuxHomeRefused,
    AuxHomeUnitMissing,
)
from .ble import (
    ADVERT_UUID,
    NO_BLUETOOTH,
    AcBluetoothError,
    AcBluetoothNoPasscode,
    BleAcDevice,
    look_up,
    read_advert,
    set_up,
)
from .const import (
    AC_DEVICE_TYPES,
    APLUS_PORT,
    CONF_COUNTED,
    CONF_DEBUG_PACKETS,
    CONF_DEVICE,
    CONF_DEVTYPE,
    CONF_EXTRA_SENSORS,
    CONF_FORGET_REFUSED,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_PASSCODE,
    CONF_PORT,
    CONF_SCAN_INTERVAL_SENSOR,
    CONF_SCAN_INTERVAL_STATE,
    CONF_TIMEOUT,
    CONF_TRANSPORT,
    DEFAULT_DEBUG_PACKETS,
    DEFAULT_EXTRA_SENSORS,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL_SENSOR,
    DEFAULT_SCAN_INTERVAL_STATE,
    DEFAULT_TIMEOUT,
    DEVICE_TYPE,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MAX_TIMEOUT,
    MIN_SCAN_INTERVAL,
    MIN_TIMEOUT,
    SEARCH_QUIET,
    SEARCH_TIMEOUT,
    TRANSPORT_BLE,
)
from .device import AcAuthError, AcError, AcLockedError, Found, discover, probe, research

if TYPE_CHECKING:
    from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
    from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

    # Home Assistant puts probatio in place of voluptuous since 2026, and types its
    # forms with it; older releases run the real voluptuous, which has the same API.
    import probatio as vol
else:
    import voluptuous as vol

_LOGGER = logging.getLogger(__name__)

CONF_EMAIL = "email"
CONF_PASSWORD = "password"
CONF_COUNTRY = "country"
CONF_SSID = "ssid"
CONF_WIFI_PASSWORD = "wifi_password"
# How long a module set up over Bluetooth is looked for on the network.
JOIN_TIMEOUT = 120
JOIN_PAUSE = 3
BLUETOOTH = "bluetooth"
# Where a passcode the module did not hand out came from, for the error that names it.
TYPED = "typed"
CLOUD = "cloud"


class BroadlinkAcConfigFlow(ConfigFlow, domain=DOMAIN):
    """Adding an air conditioner: network discovery first, manual entry as a fallback."""

    VERSION = 1

    def __init__(self) -> None:
        self._found: list[Found] = []
        self._errors: dict[str, str] = {}
        self._name = ""
        self._host = ""
        self._mac = ""
        self._port = DEFAULT_PORT
        self._devtype = DEVICE_TYPE
        # A newer module hands its passcode out once: what one attempt received has to
        # survive until the attempt that succeeds.
        self._passcode: bytes | None = None
        self._passcode_from: str | None = None
        # What the AUX Home cloud said when it refused the sign-in, for the error of the form.
        self._cloud_message = ""
        # A module that is not on WiFi yet: its Bluetooth address and the search for it on
        # the network once it has been told which one to join.
        self._ble_found: dict[str, BluetoothServiceInfoBleak] = {}
        self._ble_address = ""
        self._join_task: asyncio.Task[str | None] | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Offer the devices found on the network."""
        if user_input is not None:
            if user_input[CONF_DEVICE] == "manual":
                return await self.async_step_manual()
            if user_input[CONF_DEVICE].startswith("ble:"):
                info = self._ble_found[user_input[CONF_DEVICE][4:]]
                self._name = user_input[CONF_NAME]
                self._mac = user_input[CONF_DEVICE][4:]
                self._ble_address = info.address
                return await self.async_step_wifi()

            chosen = next((d for d in self._found if d["mac"] == user_input[CONF_DEVICE]), None)
            if chosen is None:
                return await self.async_step_manual()

            return await self._create(
                user_input[CONF_NAME],
                chosen["host"],
                chosen["mac"],
                chosen.get("port", DEFAULT_PORT),
                devtype=chosen.get("devtype", DEVICE_TYPE),
            )

        # Two generations of modules answer two different calls.
        older, newer = await asyncio.gather(
            discover(timeout=SEARCH_TIMEOUT, quiet=SEARCH_QUIET), discover_aplus()
        )
        self._found = older + newer
        configured = {entry.unique_id for entry in self._async_current_entries()}
        self._found = [d for d in self._found if d["mac"] not in configured]
        self._ble_found = {
            mac: info for mac, info in self._bluetooth_units().items() if mac not in configured
        }

        if not self._found and not self._ble_found:
            return await self.async_step_manual()

        # The list is made of the found units, so its words come from the translations
        # here rather than from the form.
        words = await async_get_translations(
            self.hass, self.hass.config.language, "selector", {DOMAIN}
        )
        prefix = f"component.{DOMAIN}.selector.unit_list.options."
        not_on_wifi = words.get(prefix + "not_on_wifi", "Bluetooth: not on WiFi yet")
        options = {d["mac"]: f"{d['host']}  ({d['mac']})" for d in self._found}
        for mac, info in self._ble_found.items():
            options[f"ble:{mac}"] = f"{info.name or mac}  ({mac}, {not_on_wifi})"
        options["manual"] = words.get(prefix + "manual", "Enter address manually")

        schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE): vol.In(options),
                vol.Required(CONF_NAME): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    def _bluetooth_units(self) -> dict[str, BluetoothServiceInfoBleak]:
        """Newer modules in setup mode that Home Assistant hears over Bluetooth.

        A module bound to a vendor account advertises too, to be controlled from close
        by; it is already on WiFi and is found there, so it is left out.
        """
        if BLUETOOTH not in self.hass.config.components:
            return {}
        from homeassistant.components.bluetooth import async_discovered_service_info

        units: dict[str, BluetoothServiceInfoBleak] = {}
        for info in async_discovered_service_info(self.hass, connectable=True):
            advert = read_advert(info.service_data.get(ADVERT_UUID, b""))
            if advert is not None and not advert[1]:
                units[advert[0]] = info
        return units

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """A newer module in setup mode, heard over Bluetooth: it waits for a network."""
        advert = read_advert(discovery_info.service_data.get(ADVERT_UUID, b""))
        if advert is None:
            return self.async_abort(reason="not_supported")
        mac, bound = advert
        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured()
        if bound:
            return self.async_abort(reason="bound_to_app")
        self._mac, self._ble_address = mac, discovery_info.address
        self.context["title_placeholders"] = {"name": discovery_info.name or mac}
        return await self.async_step_wifi()

    async def async_step_wifi(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The network a module in setup mode is to join, sent to it over Bluetooth.

        The module answers with its passcode, which is all the local connection needs
        later; it is then looked for on the network.
        """
        errors = self._errors
        self._errors = {}

        if user_input is not None:
            from homeassistant.components.bluetooth import async_ble_device_from_address

            self._name = user_input[CONF_NAME]
            device = async_ble_device_from_address(self.hass, self._ble_address, connectable=True)
            if device is None:
                errors["base"] = "bluetooth_unreachable"
            else:
                try:
                    mac, passcode = await set_up(
                        device,
                        user_input[CONF_SSID],
                        user_input.get(CONF_WIFI_PASSWORD, ""),
                        self.hass.config.country or "",
                    )
                except ValueError:
                    errors["base"] = "invalid_wifi"
                except AcBluetoothNoPasscode as err:
                    _LOGGER.debug("%s", err)
                    errors["base"] = "bluetooth_no_passcode"
                except AcBluetoothError as err:
                    _LOGGER.debug("%s", err)
                    errors["base"] = "bluetooth_failed"
                else:
                    self._mac, self._port = mac, APLUS_PORT
                    self._passcode, self._passcode_from = passcode, BLUETOOTH
                    return await self.async_step_join()

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=self._name or vol.UNDEFINED): str,
                vol.Required(CONF_SSID): str,
                vol.Optional(CONF_WIFI_PASSWORD, default=""): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(
            step_id="wifi",
            data_schema=schema,
            errors=errors,
            description_placeholders={"mac": self._mac},
        )

    async def async_step_join(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Wait for the module to come up on the network it was given."""
        if self._join_task is None:
            self._join_task = self.hass.async_create_task(self._wait_on_network())
        if not self._join_task.done():
            return self.async_show_progress(
                step_id="join",
                progress_action="join",
                progress_task=self._join_task,
                description_placeholders={"mac": self._mac},
            )
        self._host = self._join_task.result() or ""
        return self.async_show_progress_done(
            next_step_id="joined" if self._host else "module_address"
        )

    async def _wait_on_network(self) -> str | None:
        """The address the module answers from once it is on WiFi, or None if it is not heard.

        Behind a router it is not heard at all: its address is then asked for.
        """
        loop = asyncio.get_running_loop()
        deadline = loop.time() + JOIN_TIMEOUT
        while loop.time() < deadline:
            for unit in await discover_aplus():
                if unit["mac"] == self._mac:
                    return unit["host"]
            await asyncio.sleep(JOIN_PAUSE)
        return None

    async def async_step_joined(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._create(
            self._name, self._host, self._mac, APLUS_PORT, self.async_step_module_address
        )

    async def async_step_module_address(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The address of a module set up over Bluetooth that was not heard on the network.

        Home Assistant moves on from the search by itself and the page then asks for the
        step once more with nothing typed in, so an error stays until the next attempt.
        """
        errors = self._errors

        if user_input and CONF_HOST in user_input:
            self._errors = {}
            self._host = user_input[CONF_HOST].strip()
            return await self._create(
                self._name, self._host, self._mac, APLUS_PORT, self.async_step_module_address
            )

        return self.async_show_form(
            step_id="module_address",
            data_schema=vol.Schema(
                {vol.Required(CONF_HOST, default=self._host or vol.UNDEFINED): str}
            ),
            errors=errors,
            description_placeholders={"mac": self._mac},
        )

    async def async_step_integration_discovery(
        self, discovery_info: dict[str, Any]
    ) -> ConfigFlowResult:
        """A unit the integration found on the network by itself."""
        return await self._offer(
            discovery_info[CONF_HOST],
            discovery_info[CONF_MAC],
            discovery_info.get(CONF_PORT, DEFAULT_PORT),
            discovery_info.get(CONF_DEVTYPE, DEVICE_TYPE),
        )

    async def async_step_dhcp(self, discovery_info: DhcpServiceInfo) -> ConfigFlowResult:
        """A device with a Broadlink address asked the router for an address.

        Broadlink puts the same range of addresses on plugs and remotes, so the device
        is asked what it is before it is offered. The MAC is the one the router saw: a
        newer module does not tell it to a single address.
        """
        host = discovery_info.ip
        mac = discovery_info.macaddress.replace(":", "").lower()
        await self.async_set_unique_id(mac)
        self._abort_if_known(host)

        reply = await probe(host)
        if reply is not None:
            devtype = reply.get("devtype", DEVICE_TYPE)
            if devtype not in AC_DEVICE_TYPES:
                return self.async_abort(reason="not_supported")
            return await self._offer(host, mac, DEFAULT_PORT, devtype)
        if await probe_aplus(host) is None:
            return self.async_abort(reason="cannot_connect")
        return await self._offer(host, mac, APLUS_PORT)

    @callback
    def _move(self, entry: ConfigEntry, host: str) -> None:
        """Store a new address of a unit that is added.

        A loaded unit is reloaded by the update listener of its entry. A unit that was
        not reached at its old address has no listener while it waits for the next try,
        so it is set up again at once.
        """
        if (
            self.hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_HOST: host})
            and not entry.update_listeners
        ):
            self.hass.config_entries.async_schedule_reload(entry.entry_id)

    @callback
    def _abort_if_known(self, host: str) -> None:
        """Refuse a unit that is added already; it only gets the address it answered from.

        A unit controlled over Bluetooth keeps its Bluetooth address: its module is still
        on the network and answers there, but the address it answers from is not the one
        the unit is reached at.
        """
        if (
            self.unique_id is not None
            and (
                entry := self.hass.config_entries.async_entry_for_domain_unique_id(
                    DOMAIN, self.unique_id
                )
            )
            and entry.data.get(CONF_TRANSPORT) != TRANSPORT_BLE
        ):
            self._move(entry, host)
        self._abort_if_unique_id_configured()

    async def _offer(
        self, host: str, mac: str, port: int, devtype: int = DEVICE_TYPE
    ) -> ConfigFlowResult:
        """Put a found unit under «Discovered»; one that is added only gets its address."""
        await self.async_set_unique_id(mac)
        self._abort_if_known(host)
        self._host, self._mac, self._port, self._devtype = host, mac, port, devtype
        self.context["title_placeholders"] = {"name": host}
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Name a found unit: everything else about it is known."""
        errors = self._errors
        self._errors = {}

        if user_input is not None:
            return await self._create(
                user_input[CONF_NAME],
                self._host,
                self._mac,
                self._port,
                self.async_step_confirm,
                self._devtype,
            )

        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({vol.Required(CONF_NAME): str}),
            errors=errors,
            description_placeholders={"host": self._host, "mac": self._mac},
        )

    async def async_step_manual(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Manual entry when a device did not answer the network-wide probe.

        Only the address is asked for: the MAC is what the device itself replies with,
        and typing it by hand is an extra chance to make a mistake. A Broadlink device
        of another type is named as such instead of being reported as silent, and what it
        answers is written to the log for a report. An address that stays silent is then
        asked the way the newer modules are.
        """
        errors = self._errors
        self._errors = {}
        placeholders: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            found = await probe(host)
            probed: Probed | None = None
            if found is None:
                probed = await probe_aplus(host)
            if found is not None:
                devtype = found.get("devtype", DEVICE_TYPE)
                if devtype in AC_DEVICE_TYPES:
                    return await self._create(
                        user_input[CONF_NAME],
                        host,
                        found["mac"],
                        found.get("port", DEFAULT_PORT),
                        self.async_step_manual,
                        devtype,
                    )
                await research(host, found["mac"], devtype)
                errors["base"] = "unsupported_device"
                placeholders["devtype"] = f"{devtype:#06x}"
            elif probed is None:
                errors["base"] = "cannot_connect"
            elif probed["mac"] is None:
                self._name, self._host = user_input[CONF_NAME], host
                return await self.async_step_mac()
            else:
                return await self._create(
                    user_input[CONF_NAME],
                    host,
                    probed["mac"],
                    probed["port"],
                    self.async_step_manual,
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME): str,
                vol.Required(CONF_HOST): str,
            }
        )
        return self.async_show_form(
            step_id="manual",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_mac(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the MAC of a newer module that sits behind a router.

        The session key of such a module is built from its MAC. On the same network the
        MAC is learnt without asking; across a router nothing reveals it, and the module
        answers a hello in a way a firewall does not let through.
        """
        errors = self._errors
        self._errors = {}

        if user_input is not None:
            mac = re.sub(r"[\s:.-]", "", user_input[CONF_MAC]).lower()
            if re.fullmatch(r"[0-9a-f]{12}", mac):
                return await self._create(
                    self._name, self._host, mac, APLUS_PORT, self.async_step_mac
                )
            errors["base"] = "invalid_mac"

        return self.async_show_form(
            step_id="mac",
            data_schema=vol.Schema({vol.Required(CONF_MAC): str}),
            errors=errors,
            description_placeholders={"host": self._host},
        )

    async def _create(
        self,
        name: str,
        host: str,
        mac: str,
        port: int,
        retry: Callable[[], Awaitable[ConfigFlowResult]] | None = None,
        devtype: int = DEVICE_TYPE,
    ) -> ConfigFlowResult:
        """Verify the connection and create the entry.

        A failure sends the user back to the form the data came from, to correct it;
        a unit picked from the list has no form to go back to.

        The Broadlink type is stored only when it is not the usual one: an entry without
        it is a unit of type 0x4E2A, which every entry made before was.

        A unit that is already added but answers from another address has been handed a
        new one by the router: the stored address is replaced, and adding the unit again
        becomes the way to bring it back.
        """
        await self.async_set_unique_id(mac)
        self._abort_if_known(host)

        device = make_device(
            host,
            mac,
            port,
            passcode=self._passcode,
            devtype=devtype,
            searching=True,
        )
        try:
            await device.authenticate()
        except AcError as err:
            _LOGGER.debug("%s: not added: %s", host, err)
            self._passcode = device.passcode
            # A module that keeps its passcode back has handed it out already, most
            # likely to the vendor app: the passcode is asked for another way.
            if isinstance(err, AcPasscodeError):
                self._name, self._host, self._mac, self._port = name, host, mac, port
                return await self.async_step_passcode()
            # A newer module that took the connection and then kept silent is a report
            # worth filing, not a wrong address; a passcode the module did not hand out
            # itself is the first suspect.
            if isinstance(err, AcLockedError):
                reason = "module_locked"
            elif port == APLUS_PORT and self._passcode is not None:
                # The passcode is known and the module would not take it over the
                # network. Over Bluetooth it may still: the session key there is
                # guarded by the firmware, not by the passcode, and the passcode
                # unlocks the control.
                made = await self._create_over_bluetooth(name, mac)
                if isinstance(made, str):
                    reason = made
                elif made is not None:
                    return made
                else:
                    reason = (
                        f"{self._passcode_from}_passcode_refused"
                        if self._passcode_from is not None
                        else "no_session"
                    )
            elif port != APLUS_PORT:
                reason = "cannot_connect"
            elif self._passcode_from is not None:
                reason = f"{self._passcode_from}_passcode_refused"
            else:
                reason = "no_session"
            if retry is None:
                return self.async_abort(reason=reason)
            self._errors = {"base": reason}
            return await retry()
        finally:
            device.close()

        data = {CONF_HOST: host, CONF_MAC: mac, CONF_PORT: port, CONF_NAME: name}
        if device.passcode is not None:
            data[CONF_PASSCODE] = device.passcode.hex()
        if device.counted:
            data[CONF_COUNTED] = True
        if port != APLUS_PORT and devtype != DEVICE_TYPE:
            data[CONF_DEVTYPE] = devtype
        return self.async_create_entry(title=name, data=data)

    async def _create_over_bluetooth(self, name: str, mac: str) -> ConfigFlowResult | str | None:
        """Add a unit that takes its control over Bluetooth.

        The entry, when the module took the passcode there; the error to show, when the
        road could not be tried — no Bluetooth in Home Assistant, or the module out of
        its reach; None, when the module refused the passcode over Bluetooth as well.
        The module is looked up by its MAC, which is its Bluetooth address as well; the
        passcode that is already known travels with the entry.
        """
        if self._passcode is None:
            return None
        raw = mac.replace(":", "").replace("-", "").lower()
        address = ":".join(raw[at : at + 2] for at in range(0, len(raw), 2)).upper()
        ble = look_up(self.hass, address)
        if ble == NO_BLUETOOTH:
            _LOGGER.debug("%s: Home Assistant has no Bluetooth that connects", mac)
            return "passcode_refused_no_bluetooth"
        if isinstance(ble, str):
            _LOGGER.debug("%s: not seen over Bluetooth", mac)
            return "passcode_refused_bluetooth_unreached"
        device = BleAcDevice(ble, mac, self._passcode)
        try:
            await device.authenticate()
        except AcSessionLost as err:
            # The link broke on the way: the module said nothing about the passcode.
            _LOGGER.debug("%s: not reached over Bluetooth: %s", mac, err)
            return "passcode_refused_bluetooth_unreached"
        except AcAuthError as err:
            _LOGGER.debug("%s: not added over Bluetooth: %s", mac, err)
            return None
        except AcError as err:
            _LOGGER.debug("%s: not reached over Bluetooth: %s", mac, err)
            return "passcode_refused_bluetooth_unreached"
        finally:
            device.close()
        _LOGGER.debug("%s: added over Bluetooth", mac)
        return self.async_create_entry(
            title=name,
            data={
                CONF_HOST: address,
                CONF_MAC: mac,
                CONF_PORT: APLUS_PORT,
                CONF_NAME: name,
                CONF_PASSCODE: self._passcode.hex(),
                CONF_TRANSPORT: TRANSPORT_BLE,
            },
        )

    async def async_step_passcode(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The module keeps its passcode back: typed in, or read from the AUX Home cloud."""
        return self.async_show_menu(
            step_id="passcode",
            menu_options=["passcode_typed", "aux_home"],
            description_placeholders={"host": self._host, "mac": self._mac},
        )

    async def async_step_passcode_typed(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """A passcode the user has: ten characters, or twenty hex digits of its bytes."""
        errors = self._errors
        self._errors = {}

        if user_input is not None:
            text = user_input.get(CONF_PASSCODE, "").strip()
            # A flow has no way back: an empty form returns to the choice of a way.
            if not text:
                return await self.async_step_passcode()
            if re.fullmatch(r"[0-9a-fA-F]{20}", text):
                passcode = bytes.fromhex(text)
            elif text.isascii() and text.isprintable() and 0 < len(text) <= 32:
                passcode = text.encode()
            else:
                passcode = None
                errors["base"] = "invalid_passcode"
            if passcode is not None:
                self._passcode, self._passcode_from = passcode, TYPED
                return await self._create(
                    self._name, self._host, self._mac, self._port, self.async_step_passcode_typed
                )

        return self.async_show_form(
            step_id="passcode_typed",
            data_schema=vol.Schema({vol.Optional(CONF_PASSCODE): str}),
            errors=errors,
            description_placeholders={"mac": self._mac},
        )

    async def async_step_aux_home(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Sign in to AUX Home once and take the passcode the cloud lists for the unit.

        The email and the password are used for this one request and are not kept.
        """
        errors = self._errors
        self._errors = {}

        if user_input is not None and not (
            user_input.get(CONF_EMAIL) or user_input.get(CONF_PASSWORD)
        ):
            # A flow has no way back: an empty form returns to the choice of a way.
            return await self.async_step_passcode()
        if user_input is not None and not (
            user_input.get(CONF_EMAIL) and user_input.get(CONF_PASSWORD)
        ):
            errors["base"] = "invalid_auth"
        elif user_input is not None:
            country = user_input[CONF_COUNTRY]
            client = AuxHomeClient(
                async_get_clientsession(self.hass), COUNTRIES.get(country, country)
            )
            try:
                secrets = await client.secrets(
                    user_input[CONF_EMAIL], user_input[CONF_PASSWORD], self._mac
                )
            except AuxHomeAuthError:
                errors["base"] = "invalid_auth"
            except AuxHomeLockedError:
                errors["base"] = "account_locked"
            except AuxHomeUnitMissing:
                errors["base"] = "unit_not_on_account"
            except AuxHomeNoPasscode:
                errors["base"] = "no_cloud_passcode"
            except AuxHomeRefused as err:
                errors["base"] = "cloud_refused"
                self._cloud_message = f"{err.message or 'no message'} (code {err.code})"
            except AuxHomeError as err:
                _LOGGER.debug("AUX Home: %s", err)
                errors["base"] = "cloud_unreachable"
            else:
                self._passcode, self._passcode_from = secrets.passcode, CLOUD
                return await self._create(
                    self._name, self._host, self._mac, self._port, self.async_step_aux_home
                )

        schema = vol.Schema(
            {
                vol.Optional(CONF_EMAIL): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="username")
                ),
                vol.Optional(CONF_PASSWORD): TextSelector(
                    TextSelectorConfig(
                        type=TextSelectorType.PASSWORD, autocomplete="current-password"
                    )
                ),
                vol.Required(CONF_COUNTRY, default=self.hass.config.country or vol.UNDEFINED): (
                    CountrySelector()
                ),
            }
        )
        return self.async_show_form(
            step_id="aux_home",
            data_schema=schema,
            errors=errors,
            description_placeholders={"mac": self._mac, "cloud_message": self._cloud_message},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address of a unit that is added.

        A unit the router moved is normally found again on its own; this form is for a
        unit behind a router, where nothing finds it. The address must lead to the same
        unit: another one answering there is refused instead of taking over the entry.
        """
        entry = self._get_reconfigure_entry()
        if entry.data.get(CONF_TRANSPORT) == TRANSPORT_BLE:
            # Reached by its Bluetooth address, which does not change: there is nothing
            # to enter, and an address on the network would cut the unit off.
            return self.async_abort(reason="reconfigure_bluetooth")
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            mac = entry.data[CONF_MAC]
            port = entry.data.get(CONF_PORT, DEFAULT_PORT)
            reply = await probe_aplus(host) if port == APLUS_PORT else await probe(host)
            if reply is None:
                errors["base"] = "cannot_connect"
            elif reply["mac"] is not None and reply["mac"] != mac:
                errors["base"] = "another_unit"
            else:
                passcode = entry.data.get(CONF_PASSCODE)
                device = make_device(
                    host,
                    mac,
                    port,
                    passcode=bytes.fromhex(passcode) if passcode is not None else None,
                    devtype=entry.data.get(CONF_DEVTYPE, DEVICE_TYPE),
                )
                try:
                    await device.authenticate()
                except AcError as err:
                    _LOGGER.debug("%s: address not changed: %s", host, err)
                    if isinstance(err, AcLockedError):
                        errors["base"] = "module_locked"
                    else:
                        errors["base"] = "no_session" if port == APLUS_PORT else "cannot_connect"
                else:
                    self._move(entry, host)
                    return self.async_abort(reason="reconfigure_successful")
                finally:
                    device.close()

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str}),
                user_input or {CONF_HOST: entry.data[CONF_HOST]},
            ),
            errors=errors,
            description_placeholders={"name": entry.title},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return BroadlinkAcOptionsFlow()


class BroadlinkAcOptionsFlow(OptionsFlow):
    """Runtime options: polling rates, debugging, extra sensors."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        coordinator = getattr(self.config_entry, "runtime_data", None)
        capabilities = coordinator.capabilities if coordinator is not None else None
        if user_input is not None:
            chosen = dict(user_input)
            if chosen.pop(CONF_FORGET_REFUSED, False) and capabilities is not None:
                await capabilities.async_forget()
            return self.async_create_entry(title="", data=chosen)

        options = self.config_entry.options
        interval = vol.All(int, vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL))
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SCAN_INTERVAL_STATE,
                    default=options.get(CONF_SCAN_INTERVAL_STATE, DEFAULT_SCAN_INTERVAL_STATE),
                ): interval,
                vol.Optional(
                    CONF_SCAN_INTERVAL_SENSOR,
                    default=options.get(CONF_SCAN_INTERVAL_SENSOR, DEFAULT_SCAN_INTERVAL_SENSOR),
                ): interval,
                vol.Optional(
                    CONF_EXTRA_SENSORS,
                    default=options.get(CONF_EXTRA_SENSORS, DEFAULT_EXTRA_SENSORS),
                ): bool,
                vol.Optional(
                    CONF_TIMEOUT,
                    default=options.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
                ): vol.All(int, vol.Range(min=MIN_TIMEOUT, max=MAX_TIMEOUT)),
                vol.Optional(
                    CONF_DEBUG_PACKETS,
                    default=options.get(CONF_DEBUG_PACKETS, DEFAULT_DEBUG_PACKETS),
                ): bool,
            }
        )
        refused = sorted(capabilities.refused) if capabilities is not None else []
        if refused:
            schema = schema.extend({vol.Optional(CONF_FORGET_REFUSED, default=False): bool})
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            description_placeholders={"refused": await self._names(refused) or "—"},
        )

    async def _names(self, fields: list[str]) -> str:
        """The functions as the device page names them, in the language of the user."""
        strings = await async_get_translations(
            self.hass, self.hass.config.language, "entity", [DOMAIN]
        )
        return ", ".join(
            strings.get(f"component.{DOMAIN}.entity.switch.{field}.name", field) for field in fields
        )
