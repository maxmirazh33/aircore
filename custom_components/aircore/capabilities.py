"""Which functions of a unit can be used now, and which the unit has turned down.

The frames of an AUX board carry every function any model has, and the unit says
nothing about which of them it actually has. Two things narrow that down.

A function works only in some states of the unit: economy mode only while cooling,
auxiliary heat only while heating, self-clean only while the unit is off, nothing but
the lock while the child lock is on. Outside of them the unit drops the function at
once, so its control is not offered — unless the function is on, so that it can always
be switched off.

And a unit drops a function it does not have. When AirCore switches a function in a
state where it works and the unit reports it back unchanged twice in a row, the
function is remembered as one this unit lacks, and its control is no longer offered.
The unit itself undoes that: once it reports the function in the refused state — set
from the remote, say — the mark goes. The options of the integration forget all marks.

A function the unit has reported on is one it has: it is never marked as missing. The
«Check functions» button finds out the rest at once, by switching each function that
fits the state on and back off.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.helpers.storage import Store

from .const import DOMAIN, MODE_COOL, MODE_DRY, MODE_FAN, MODE_HEAT

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .device import AcState

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
# Reads that must show a switched function dropped before the attempt counts as refused:
# a poll that came while the unit was still taking the command proves nothing.
READS_TO_REFUSE = 2
# Refused attempts in a row that mark a function as missing.
ATTEMPTS_TO_MARK = 2


@dataclass(frozen=True)
class Rule:
    """When a function can be used.

    ``power``: True while the unit is on, False while it is off, None either way.
    ``modes``: the modes it works in while the unit is on; None for all of them.
    ``also``: one more condition on the state.
    """

    power: bool | None = True
    modes: frozenset[int] | None = None
    also: Callable[[AcState], bool] | None = None

    def allows(self, state: AcState) -> bool:
        if self.power is not None and state.power != self.power:
            return False
        if self.power is not False and self.modes is not None and state.mode not in self.modes:
            return False
        return self.also is None or self.also(state)


# The functions with a switch of their own, by the field of the state they drive.
RULES: dict[str, Rule] = {
    "display": Rule(power=None),
    "ifeel": Rule(power=None),
    "health": Rule(),
    "sleep": Rule(modes=frozenset({MODE_COOL, MODE_DRY, MODE_HEAT})),
    "eco": Rule(modes=frozenset({MODE_COOL}), also=lambda state: not state.power_limit),
    "aux_heat": Rule(modes=frozenset({MODE_HEAT})),
    "power_limit": Rule(also=lambda state: not state.eco),
    "clean": Rule(power=False),
    # Units keep it while running too: it is the drying that follows the next shutdown.
    "mildew": Rule(power=None),
    "child_lock": Rule(),
    "comfort_wind": Rule(modes=frozenset({MODE_COOL, MODE_DRY, MODE_FAN})),
    "windless": Rule(modes=frozenset({MODE_COOL})),
    "fresh_air": Rule(power=None),
    "presence": Rule(),
    "air_quality_light": Rule(power=None),
}


def usable_now(field: str, state: AcState) -> bool:
    """Whether the function can be switched in the state the unit is in."""
    if state.child_lock and field != "child_lock":
        # A locked unit takes nothing but the lock itself.
        return False
    rule = RULES.get(field)
    return rule is None or rule.allows(state)


@dataclass
class _Attempt:
    value: Any
    power: bool
    mode: int
    reads: int = 0


class Capabilities:
    """The functions one unit has refused, kept across restarts."""

    def __init__(self, hass: HomeAssistant, mac: str) -> None:
        self._store: Store[dict[str, Any]] = Store(
            hass, STORE_VERSION, f"{DOMAIN}.{mac.replace(':', '').lower()}.refused"
        )
        self._mac = mac
        # A refused function and the value the unit would not take.
        self.refused: dict[str, Any] = {}
        # Functions the unit has reported on, so it has them.
        self.confirmed: set[str] = set()
        self._attempts: dict[str, _Attempt] = {}
        self._failures: dict[str, int] = {}

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.refused = dict(data.get("refused", {}))
        self.confirmed = set(data.get("confirmed", []))

    def has(self, field: str) -> bool:
        """Whether the unit is not known to lack the function."""
        return field not in self.refused

    def offered(self, field: str, state: AcState) -> bool:
        """Whether the control of the function is to be offered now.

        A function that is on is offered in any state: a self-clean running while the
        unit reports itself on must still be possible to stop.
        """
        if getattr(state, field, False):
            return True
        return self.has(field) and usable_now(field, state)

    def wrote(self, changes: dict[str, Any], state: AcState) -> None:
        """Watch what a write switched, where the state lets the function work."""
        for field, value in changes.items():
            if field in RULES and usable_now(field, state):
                self._attempts[field] = _Attempt(value, state.power, state.mode)

    def read(self, state: AcState) -> None:
        """Compare a fresh reading with what was switched, and with what was refused."""
        changed = False
        for field in RULES:
            if getattr(state, field) and field not in self.confirmed:
                self.confirmed.add(field)
                changed = True
        for field, value in list(self.refused.items()):
            if getattr(state, field) == value:
                _LOGGER.info(
                    "%s: the unit reports %s as %s, so it has the function after all",
                    self._mac,
                    field,
                    value,
                )
                del self.refused[field]
                changed = True
        for field, attempt in list(self._attempts.items()):
            if getattr(state, field) == attempt.value:
                self._failures.pop(field, None)
                del self._attempts[field]
                continue
            if state.power != attempt.power or state.mode != attempt.mode:
                # Switched off or to another mode meanwhile: the attempt proves nothing.
                del self._attempts[field]
                continue
            attempt.reads += 1
            if attempt.reads < READS_TO_REFUSE:
                continue
            del self._attempts[field]
            if field in self.confirmed:
                # The unit has shown it has the function: a drop is something else.
                continue
            self._failures[field] = self._failures.get(field, 0) + 1
            _LOGGER.debug(
                "%s: the unit dropped %s = %s (%s of %s)",
                self._mac,
                field,
                attempt.value,
                self._failures[field],
                ATTEMPTS_TO_MARK,
            )
            if self._failures[field] >= ATTEMPTS_TO_MARK:
                self._failures.pop(field)
                self.refused[field] = attempt.value
                changed = True
                _LOGGER.warning(
                    "AirCore: the unit %s did not take %s = %s twice in a state where it "
                    "works, so it is taken for a function this unit does not have and its "
                    "control is no longer offered. The options of the integration forget "
                    "this",
                    self._mac,
                    field,
                    attempt.value,
                )
        if changed:
            self._save()

    def checked(self, field: str, kept: bool, value: Any = True) -> None:
        """Take the outcome of switching a function on and reading it back."""
        if kept:
            self.confirmed.add(field)
            self.refused.pop(field, None)
        elif field not in self.confirmed:
            self.refused[field] = value
        self._failures.pop(field, None)
        self._attempts.pop(field, None)
        self._save()

    async def async_forget(self) -> None:
        """Offer every function again.

        Saved at once: the entry is reloaded right after, and reads the file anew.
        """
        self.refused.clear()
        self.confirmed.clear()
        self._failures.clear()
        self._attempts.clear()
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {"refused": dict(self.refused), "confirmed": sorted(self.confirmed)}

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 1)

    async def async_remove(self) -> None:
        await self._store.async_remove()
