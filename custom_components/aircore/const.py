"""Constants of AirCore."""

DOMAIN = "aircore"

CONF_HOST = "host"
CONF_MAC = "mac"
CONF_PORT = "port"
CONF_NAME = "name"
CONF_PASSCODE = "passcode"
# How a unit is reached; set to "ble" for a module that takes its control over Bluetooth.
CONF_TRANSPORT = "transport"
TRANSPORT_BLE = "ble"
# Set when the frames of a unit carry a counter of the session inside the encryption;
# kept from the time the unit was added, so a module that answers without it never
# waits through it again.
CONF_COUNTED = "counted"
CONF_DEVICE = "device"
# The Broadlink device type of an older module; stored only when it is not DEVICE_TYPE.
CONF_DEVTYPE = "devtype"

CONF_SCAN_INTERVAL_STATE = "scan_interval_state"
CONF_SCAN_INTERVAL_SENSOR = "scan_interval_sensor"
CONF_DEBUG_PACKETS = "debug_packets"
CONF_TIMEOUT = "timeout"
CONF_EXTRA_SENSORS = "extra_sensors"
# Not kept among the options: ticked, it makes the unit's refused functions offered again.
CONF_FORGET_REFUSED = "forget_refused"

DEFAULT_PORT = 80
# Newer AUX modules listen on this TCP port instead; an entry with it uses that transport.
APLUS_PORT = 12416
DEFAULT_SCAN_INTERVAL_STATE = 30
DEFAULT_SCAN_INTERVAL_SENSOR = 30
DEFAULT_DEBUG_PACKETS = False
DEFAULT_TIMEOUT = 5
MANUAL_PROBE_TIMEOUT = 4.0
# How long each question to a device of an unknown type waits for its answer.
RESEARCH_TIMEOUT = 2.0
# How long the setup form keeps listening after the latest unit has answered the search.
SEARCH_QUIET = 1.0
# How long the form waits for the older modules to answer, per attempt. They answer within
# a fraction of a second; the full wait is only spent on a network where nobody answers.
SEARCH_TIMEOUT = 2.0
ATTEMPTS = 3
FIRMWARE_TIMEOUT = 2.0
RETRY_PAUSE = 1.0
MIN_TIMEOUT = 2
MAX_TIMEOUT = 30
DEFAULT_EXTRA_SENSORS = True

MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 600

DEVICE_TYPE = 0x4E2A
# Other air conditioners of the AC Freedom cloud. Its product IDs are the Broadlink device
# types written backwards ("2a4e0000" is 0x4E2A), and these are the ones it files as air
# conditioners: plain units, units with 0.5 degree steps, units without the auto mode or
# with more fan steps, multi-split and VRF systems. The module is a bridge to the same AUX
# board, so they are taken the way 0x4E2A is. None of them has been confirmed on a real
# unit yet: they are experimental until an owner reports one working.
EXPERIMENTAL_DEVICE_TYPES = frozenset(
    {0x62C0, 0xAF7F, 0xAF82, 0x621F, 0x6228, 0x51C5, 0x6245, 0xAC56, 0x4EA4}
)
AC_DEVICE_TYPES = frozenset({DEVICE_TYPE}) | EXPERIMENTAL_DEVICE_TYPES
# Air conditioners of the Intelligent AC app (TCL, Hyundai, Star-Light and others). Their
# module is a Broadlink one with the same channel, but it carries JSON instead of the
# frames of an AUX board, and that is not decoded yet. The app writes the type by its
# region: Europe, Russia, USA and the rest, China. They are not air conditioners for
# AirCore: the search ignores them, and only research mode asks one for its state.
TCL_DEVICE_TYPES = frozenset({0x507A, 0x507B, 0x507C, 0x5108})
# The magic of the JSON frame of such a module.
TCL_MAGIC = bytes([0xA5, 0xA5, 0x5A, 0x5A])

INITIAL_KEY = bytes(
    [0x09, 0x76, 0x28, 0x34, 0x3F, 0xE9, 0x9E, 0x23, 0x76, 0x5C, 0x15, 0x13, 0xAC, 0xCF, 0x8B, 0x02]
)
INITIAL_IV = bytes(
    [0x56, 0x2E, 0x17, 0x99, 0x6D, 0x09, 0x3D, 0x28, 0xDD, 0xB3, 0xBA, 0x69, 0x5A, 0x2E, 0x6F, 0x58]
)

MODE_AUTO = 0
MODE_COOL = 1
MODE_DRY = 2
MODE_HEAT = 4
MODE_FAN = 6

MIN_TEMP = 16
MAX_TEMP = 32

# A thermometer of the unit reads this much above the temperature in degrees Celsius.
THERMOMETER_OFFSET = 32

COIL_TEMP_MAX = 80.0
OUTDOOR_TEMP_MAX = 70.0
COMPRESSOR_TEMP_MAX = 95.0

# Bit of byte 12 of the sensor frame that is raised while the outdoor unit defrosts. Bit 3
# of the same byte tells that the indoor fan runs, which it also does outside defrosting.
DEFROST_BITS = 0b00100000

COMPRESSOR_LOAD_FULL = 70

# The vendor app offers a limit of the compressor output from 30 to 100 percent.
POWER_LIMIT_MIN = 30
POWER_LIMIT_MAX = 100

# Bits of the settings frame that have no name here, by byte. A write sends them back
# the way the unit reported them. Bytes 0x0B and 0x0C carry the clock of the unit, hours
# and minutes, which a write must not move. The timer is left out on purpose: its hours
# and minutes are in bytes 0x0D and 0x0E, and bits 6-7 of byte 0x12 arm it.
UNNAMED_SETTINGS = {
    0x0B: 0b00011111,
    0x0C: 0b01111111,
    0x0F: 0b00000010,
    0x10: 0xFF,
    0x11: 0xFF,
    0x13: 0xFF,
    0x14: 0b01000111,
}

SWING_POSITIONS = {
    0: "swing",
    1: "top",
    2: "middle1",
    3: "middle2",
    4: "middle3",
    5: "bottom",
    6: "swing",
    7: "auto",
}
SWING_POSITIONS_INVERT = {
    "swing": 0,
    "top": 1,
    "middle1": 2,
    "middle2": 3,
    "middle3": 4,
    "bottom": 5,
    "auto": 7,
}

MODE_NAMES = {
    MODE_AUTO: "auto",
    MODE_COOL: "cool",
    MODE_DRY: "dry",
    MODE_HEAT: "heat",
    MODE_FAN: "fan_only",
}

FAN_SPEEDS = {
    5: "auto",
    3: "low",
    2: "medium",
    1: "high",
}
FAN_SPEEDS_INVERT = {v: k for k, v in FAN_SPEEDS.items()}

SWING_H_POSITIONS = {
    0: "swing",
    1: "off",
}
SWING_H_POSITIONS_INVERT = {v: k for k, v in SWING_H_POSITIONS.items()}
