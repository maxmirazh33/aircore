"""Which functions of a unit can be used now, and which the unit lacks.

The frames of an AUX board carry every function any model has, and the unit says
nothing about which of them it actually has. Two things narrow that down.

A function works only in some states of the unit: economy mode only while cooling,
auxiliary heat only while heating, self-clean only while the unit is off, nothing but
the lock while the child lock is on. Outside of them the unit drops the function at
once, so switching it on is refused with the reason, and the switch stays.

And a unit drops a function it does not have. Each time a function is switched on in a
state where it works, the unit is read back twice within seconds; a function it has
dropped by then is remembered as one it lacks, and its control is no longer offered.
The «Check functions» button does the same for every function that fits the state. A
function the unit has reported on is one it has: it is never taken for missing, and a
mark goes once the unit reports the function on — set from the remote, say. The options
of the integration forget all marks.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Any, NamedTuple

from homeassistant.helpers.storage import Store

from .const import DOMAIN, MODE_COOL, MODE_DRY, MODE_FAN, MODE_HEAT

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .device import AcState

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1


@dataclass(frozen=True)
class Rule:
    """When a function can be used.

    ``power``: True while the unit is on, False while it is off, None either way.
    ``modes``: the modes it works in while the unit is on; None for all of them.
    ``not_with``: functions that rule it out while they are on.
    ``needs``: functions it works only with.
    """

    power: bool | None = True
    modes: frozenset[int] | None = None
    not_with: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()


class Obstacle(NamedTuple):
    """Why a function cannot be switched on now.

    ``reason``: needs_power_on, needs_power_off, needs_mode, not_with or needs_other.
    ``modes``: the modes it works in, for needs_mode.
    ``other``: the function in the way, for not_with, or the one it needs, for needs_other.
    """

    reason: str
    modes: tuple[int, ...] = ()
    other: str = ""


# The functions with a switch of their own, by the field of the state they drive.
RULES: dict[str, Rule] = {
    "display": Rule(power=None),
    # The unit takes the remote's thermometer only while it runs.
    "ifeel": Rule(),
    "health": Rule(),
    "sleep": Rule(modes=frozenset({MODE_COOL, MODE_DRY, MODE_HEAT})),
    "eco": Rule(modes=frozenset({MODE_COOL}), not_with=("power_limit",)),
    "aux_heat": Rule(modes=frozenset({MODE_HEAT})),
    "power_limit": Rule(not_with=("eco",)),
    "clean": Rule(power=False),
    # Units keep it while running too: it is the drying that follows the next shutdown.
    "mildew": Rule(power=None),
    "child_lock": Rule(),
    "comfort_wind": Rule(modes=frozenset({MODE_COOL, MODE_DRY, MODE_FAN})),
    "windless": Rule(modes=frozenset({MODE_COOL})),
    "fresh_air": Rule(power=None, not_with=("clean",)),
    "presence": Rule(),
    # The light of a model with a fresh air module, which shows how clean the air is.
    "air_quality_light": Rule(power=None, needs=("fresh_air",)),
}


def obstacle(field: str, state: AcState) -> Obstacle | None:
    """What keeps the function from being switched on now, if anything."""
    if state.child_lock and field != "child_lock":
        # A locked unit takes nothing but the lock itself.
        return Obstacle("not_with", other="child_lock")
    rule = RULES.get(field)
    if rule is None:
        return None
    if rule.power is True and not state.power:
        return Obstacle("needs_power_on")
    if rule.power is False and state.power:
        return Obstacle("needs_power_off")
    if rule.power is not False and rule.modes is not None and state.mode not in rule.modes:
        return Obstacle("needs_mode", modes=tuple(sorted(rule.modes)))
    for other in rule.not_with:
        if getattr(state, other):
            return Obstacle("not_with", other=other)
    for other in rule.needs:
        if not getattr(state, other):
            return Obstacle("needs_other", other=other)
    return None


def usable_now(field: str, state: AcState) -> bool:
    """Whether the function can be switched on in the state the unit is in."""
    return obstacle(field, state) is None


class Capabilities:
    """The functions one unit lacks and the ones it has shown, kept across restarts."""

    def __init__(self, hass: HomeAssistant, mac: str) -> None:
        self._store: Store[dict[str, Any]] = Store(
            hass, STORE_VERSION, f"{DOMAIN}.{mac.replace(':', '').lower()}.refused"
        )
        self._mac = mac
        # A function the unit lacks and the value it would not take.
        self.refused: dict[str, Any] = {}
        # Functions the unit has reported on, so it has them.
        self.confirmed: set[str] = set()

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.refused = dict(data.get("refused", {}))
        self.confirmed = set(data.get("confirmed", []))

    def has(self, field: str) -> bool:
        """Whether the unit is not known to lack the function."""
        return field not in self.refused

    def offered(self, field: str, state: AcState) -> bool:
        """Whether the control of the function is shown: unless the unit lacks it.

        A function that does not fit the state stays shown, and switching it on says
        why it cannot be; a function that is on is shown in any case.
        """
        return bool(getattr(state, field, False)) or self.has(field)

    def read(self, state: AcState) -> None:
        """Take what a reading shows: a function that is on is one the unit has."""
        changed = False
        for field in RULES:
            if not getattr(state, field):
                continue
            if field not in self.confirmed:
                self.confirmed.add(field)
                changed = True
            if self.refused.pop(field, None) is not None:
                _LOGGER.info(
                    "%s: the unit reports %s on, so it has the function after all",
                    self._mac,
                    field,
                )
                changed = True
        if changed:
            self._save()

    def checked(self, field: str, kept: bool, value: Any = True) -> bool:
        """Take the outcome of switching a function on and reading it back.

        Returns whether the function is newly taken for one the unit lacks.
        """
        newly = False
        if kept:
            self.confirmed.add(field)
            self.refused.pop(field, None)
        elif field not in self.confirmed and field not in self.refused:
            self.refused[field] = value
            newly = True
        self._save()
        return newly

    async def async_forget(self) -> None:
        """Offer every function again.

        Saved at once: the entry is reloaded right after, and reads the file anew.
        """
        self.refused.clear()
        self.confirmed.clear()
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {"refused": dict(self.refused), "confirmed": sorted(self.confirmed)}

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 1)

    async def async_remove(self) -> None:
        await self._store.async_remove()
