"""Configuration flow for the integration."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from functools import partial
import logging
import re

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    CountrySelector,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
import voluptuous as vol

from .aplus import AcPasscodeError, make_device
from .aplus import discover as discover_aplus
from .aplus import probe as probe_aplus
from .auxhome import (
    COUNTRIES,
    AuxHomeAuthError,
    AuxHomeClient,
    AuxHomeError,
    AuxHomeLockedError,
    AuxHomeNoPasscode,
    AuxHomeUnitMissing,
)
from .const import (
    APLUS_PORT,
    CONF_DEBUG_PACKETS,
    CONF_DEVICE,
    CONF_EXTRA_SENSORS,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_PASSCODE,
    CONF_PORT,
    CONF_SCAN_INTERVAL_SENSOR,
    CONF_SCAN_INTERVAL_STATE,
    CONF_TIMEOUT,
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
)
from .device import AcError, discover, probe

_LOGGER = logging.getLogger(__name__)

CONF_EMAIL = "email"
CONF_PASSWORD = "password"
CONF_COUNTRY = "country"
# Where a passcode the module did not hand out came from, for the error that names it.
TYPED = "typed"
CLOUD = "cloud"


class BroadlinkAcConfigFlow(ConfigFlow, domain=DOMAIN):
    """Adding an air conditioner: network discovery first, manual entry as a fallback."""

    VERSION = 1

    def __init__(self) -> None:
        self._found: list[dict] = []
        self._errors: dict[str, str] = {}
        self._name = ""
        self._host = ""
        self._mac = ""
        self._port = DEFAULT_PORT
        # A newer module hands its passcode out once: what one attempt received has to
        # survive until the attempt that succeeds.
        self._passcode: bytes | None = None
        self._passcode_from: str | None = None

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        """Offer the devices found on the network."""
        if user_input is not None:
            if user_input[CONF_DEVICE] == "manual":
                return await self.async_step_manual()

            chosen = next((d for d in self._found if d["mac"] == user_input[CONF_DEVICE]), None)
            if chosen is None:
                return await self.async_step_manual()

            return await self._create(
                user_input[CONF_NAME],
                chosen["host"],
                chosen["mac"],
                chosen.get("port", DEFAULT_PORT),
            )

        # Two generations of modules answer two different calls.
        older, newer = await asyncio.gather(
            self.hass.async_add_executor_job(partial(discover, quiet=SEARCH_QUIET)),
            self.hass.async_add_executor_job(discover_aplus),
        )
        self._found = older + newer
        configured = {entry.unique_id for entry in self._async_current_entries()}
        self._found = [d for d in self._found if d["mac"] not in configured]

        if not self._found:
            return await self.async_step_manual()

        options = {d["mac"]: f"{d['host']}  ({d['mac']})" for d in self._found}
        options["manual"] = "Enter address manually"

        schema = vol.Schema(
            {
                vol.Required(CONF_DEVICE): vol.In(options),
                vol.Required(CONF_NAME): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    async def async_step_integration_discovery(self, discovery_info: dict) -> FlowResult:
        """A unit the integration found on the network by itself."""
        return await self._offer(
            discovery_info[CONF_HOST],
            discovery_info[CONF_MAC],
            discovery_info.get(CONF_PORT, DEFAULT_PORT),
        )

    async def async_step_dhcp(self, discovery_info) -> FlowResult:
        """A device with a Broadlink address asked the router for an address.

        Broadlink puts the same range of addresses on plugs and remotes, so the device
        is asked what it is before it is offered. The MAC is the one the router saw: a
        newer module does not tell it to a single address.
        """
        host = discovery_info.ip
        mac = discovery_info.macaddress.replace(":", "").lower()
        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})

        reply = await self.hass.async_add_executor_job(probe, host)
        if reply is not None:
            if reply.get("devtype", DEVICE_TYPE) != DEVICE_TYPE:
                return self.async_abort(reason="not_supported")
            return await self._offer(host, mac, DEFAULT_PORT)
        if await self.hass.async_add_executor_job(probe_aplus, host) is None:
            return self.async_abort(reason="cannot_connect")
        return await self._offer(host, mac, APLUS_PORT)

    async def _offer(self, host: str, mac: str, port: int) -> FlowResult:
        """Put a found unit under «Discovered»; one that is added only gets its address."""
        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})
        self._host, self._mac, self._port = host, mac, port
        self.context["title_placeholders"] = {"name": host}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict | None = None) -> FlowResult:
        """Name a found unit: everything else about it is known."""
        errors = self._errors
        self._errors = {}

        if user_input is not None:
            return await self._create(
                user_input[CONF_NAME], self._host, self._mac, self._port, self.async_step_confirm
            )

        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({vol.Required(CONF_NAME): str}),
            errors=errors,
            description_placeholders={"host": self._host, "mac": self._mac},
        )

    async def async_step_manual(self, user_input: dict | None = None) -> FlowResult:
        """Manual entry when a device did not answer the network-wide probe.

        Only the address is asked for: the MAC is what the device itself replies with,
        and typing it by hand is an extra chance to make a mistake. A Broadlink device
        of another type is named as such instead of being reported as silent. An address
        that stays silent is then asked the way the newer modules are.
        """
        errors = self._errors
        self._errors = {}
        placeholders: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            reply = await self.hass.async_add_executor_job(probe, host)
            if reply is None:
                reply = await self.hass.async_add_executor_job(probe_aplus, host)
            if reply is None:
                errors["base"] = "cannot_connect"
            elif reply["mac"] is None:
                self._name, self._host = user_input[CONF_NAME], host
                return await self.async_step_mac()
            elif reply.get("devtype", DEVICE_TYPE) != DEVICE_TYPE:
                errors["base"] = "unsupported_device"
                placeholders["devtype"] = f"{reply['devtype']:#06x}"
            else:
                return await self._create(
                    user_input[CONF_NAME],
                    host,
                    reply["mac"],
                    reply.get("port", DEFAULT_PORT),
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

    async def async_step_mac(self, user_input: dict | None = None) -> FlowResult:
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
        retry: Callable[[], Awaitable[FlowResult]] | None = None,
    ) -> FlowResult:
        """Verify the connection and create the entry.

        A failure sends the user back to the form the data came from, to correct it;
        a unit picked from the list has no form to go back to.

        A unit that is already added but answers from another address has been handed a
        new one by the router: the stored address is replaced, and adding the unit again
        becomes the way to bring it back.
        """
        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})

        device = make_device(host, mac, port, passcode=self._passcode)
        try:
            await self.hass.async_add_executor_job(device.authenticate)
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
            if port != APLUS_PORT:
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
        return self.async_create_entry(title=name, data=data)

    async def async_step_passcode(self, user_input: dict | None = None) -> FlowResult:
        """The module keeps its passcode back: typed in, or read from the AUX Home cloud."""
        return self.async_show_menu(
            step_id="passcode",
            menu_options=["passcode_typed", "aux_home"],
            description_placeholders={"host": self._host, "mac": self._mac},
        )

    async def async_step_passcode_typed(self, user_input: dict | None = None) -> FlowResult:
        """A passcode the user has: ten characters, or twenty hex digits of its bytes."""
        errors = self._errors
        self._errors = {}

        if user_input is not None:
            text = user_input[CONF_PASSCODE].strip()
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
            data_schema=vol.Schema({vol.Required(CONF_PASSCODE): str}),
            errors=errors,
            description_placeholders={"mac": self._mac},
        )

    async def async_step_aux_home(self, user_input: dict | None = None) -> FlowResult:
        """Sign in to AUX Home once and take the passcode the cloud lists for the unit.

        The email and the password are used for this one request and are not kept.
        """
        errors = self._errors
        self._errors = {}

        if user_input is not None:
            country = user_input[CONF_COUNTRY]
            client = AuxHomeClient(
                async_get_clientsession(self.hass), COUNTRIES.get(country, country)
            )
            try:
                passcode = await client.passcode(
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
            except AuxHomeError as err:
                _LOGGER.debug("AUX Home: %s", err)
                errors["base"] = "cloud_unreachable"
            else:
                self._passcode, self._passcode_from = passcode, CLOUD
                return await self._create(
                    self._name, self._host, self._mac, self._port, self.async_step_aux_home
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_EMAIL): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="username")
                ),
                vol.Required(CONF_PASSWORD): TextSelector(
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
            description_placeholders={"mac": self._mac},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return BroadlinkAcOptionsFlow()


class BroadlinkAcOptionsFlow(OptionsFlow):
    """Runtime options: polling rates, debugging, extra sensors."""

    async def async_step_init(self, user_input: dict | None = None) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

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
        return self.async_show_form(step_id="init", data_schema=schema)
