"""Shared test fixtures."""

from unittest.mock import patch

import pytest

from custom_components.aircore.const import (
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_PORT,
    DOMAIN,
)

from .data import HOST, MAC, NAME, PORT
from .fake_udp import FakeUdp

try:
    import pytest_homeassistant_custom_component  # noqa: F401

    pytest_plugins = "pytest_homeassistant_custom_component"
    HA_TEST_ENV = True
except ImportError:
    HA_TEST_ENV = False


if not HA_TEST_ENV:

    @pytest.fixture
    def socket_enabled():
        """Sockets are only locked down by the Home Assistant test plugin."""

    def pytest_collection_modifyitems(items):
        """Without the plugin there is no running Home Assistant to test against.

        The plugin trails the releases of Home Assistant, so the newest release is
        checked with what does not need it: the protocol, the transport and the
        definitions of the entities.
        """
        skip = pytest.mark.skip(reason="needs the Home Assistant test plugin")
        for item in items:
            if "hass" in getattr(item, "fixturenames", ()):
                item.add_marker(skip)


if HA_TEST_ENV:
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    @pytest.fixture(autouse=True)
    def auto_enable_custom_integrations(enable_custom_integrations):
        """Allow loading the custom integration in every test."""
        yield

    @pytest.fixture(autouse=True)
    def no_newer_modules():
        """The network of the tests has no newer modules unless a test puts one there."""
        with (
            patch("custom_components.aircore.config_flow.discover_aplus", return_value=[]),
            patch("custom_components.aircore.config_flow.probe_aplus", return_value=None),
        ):
            yield

    @pytest.fixture(autouse=True)
    def no_search_on_setup():
        """Setting a unit up searches the network for others: the tests have none."""
        with (
            patch("custom_components.aircore.discover", return_value=[]),
            patch("custom_components.aircore.discover_aplus", return_value=[]),
        ):
            yield

    @pytest.fixture
    def mock_config_entry() -> MockConfigEntry:
        """An already configured device."""
        return MockConfigEntry(
            domain=DOMAIN,
            title=NAME,
            unique_id=MAC,
            data={
                CONF_HOST: HOST,
                CONF_MAC: MAC,
                CONF_PORT: PORT,
                CONF_NAME: NAME,
            },
        )


@pytest.fixture
def mock_send():
    """Replaces device I/O while keeping packet decoding real."""
    with patch("custom_components.aircore.device.AcDevice._send") as send:
        yield send


@pytest.fixture
def udp():
    """The UDP network the device and the search talk to, scripted by the test."""
    network = FakeUdp()
    with patch("custom_components.aircore.device._udp_endpoint", network.open):
        yield network
