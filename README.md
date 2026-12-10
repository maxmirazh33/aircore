<img src="custom_components/aircore/brand/logo.png" alt="AirCore" width="420">

**English** · [Русский](README.ru.md) · [Español](README.es.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

# AirCore

**Broadlink air conditioners with the AC Freedom app in Home Assistant**

Direct control of air conditioners that are operated through the **AC Freedom** app: AUX
and the many brands built on its hardware. They carry a built-in Broadlink WiFi module,
and Home Assistant talks to it over the local network — no cloud, no MQTT broker, no
intermediate bridge.

## Will my unit work?

**If the unit is controlled through the AC Freedom app, it most likely will.** The name
on the front panel matters little: many brands sell units made by AUX, with the same
electronics and the same WiFi module. The integration needs neither the app nor its
account. The units it was written on stay added to AC Freedom and work in both; with
some firmware a unit added to the app is reported to stop answering on the local
network — see [If a unit cannot be added](#if-a-unit-cannot-be-added).

**Reported working over the local network:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Sold with AC Freedom**, by the makers' manuals or owners' reports: ANDE, Argo, TECO,
York.

**Built on the same electronics** — such a unit fits when it comes with the factory WiFi
module and AC Freedom: Arielli, Baxi, Baymak, Centek, Costway, Dimstal, Electrolux,
Elgin, Energolux, Family Line, Fujico, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu,
Kenwood, Loriot, Mirage, Osaka, Quadro, Roda, Rovex, Royal Clima, RVX, Samurai,
Scarlett, Sevra, Shivaki, Smart Air, Snow Leopard, Subtropic, Tesla, Toyotomi, Vertex,
Vortex, VOX, Xigma, Zephir, Biryusa.

**Two kinds of WiFi module** are found in these units. Both are made by Broadlink, and
the integration tells them apart on its own:

- **the older one** speaks the classic Broadlink protocol (device type `0x4E2A`). AC
  Freedom shows its firmware as 10xxx;
- **the newer one** runs AUX's own firmware on a Realtek RTL8710B or RTL8720C chip. AC
  Freedom shows its firmware as 52xxx or 62xxx, and the router lists the unit as
  `AC_SMT-xx-xx-xx`. Owners have met it in ANDE, Argo, AUX, Centek, Rcool, Rinnai and
  Tornado units made since about 2020. Support for it is
  [experimental](#newer-aux-modules-experimental).

Neither the brand nor the model tells which module a unit has: the same model has been
sold with both. The firmware number in AC Freedom does.

**What does not fit:**

- **Units set up in AUX Home** — the other app of the brand, with a cloud of its own:
  support is experimental and not confirmed yet. The unit is added with the passcode the
  AUX Home cloud keeps (see below).
- **Heat pumps** that heat water: AC Freedom controls them too, but they are a different
  kind of device.
- **Kentatsu KSGMA26HFAN1 and Royal Clima RCI-PF40HN**: they speak a different protocol.

Is your brand missing, or did a listed one fail? Please
[open an issue](https://github.com/maxmirazh33/aircore/issues) with the brand and the
model: the list is kept from such reports.

## What it reads beyond the settings

Alongside mode, temperature and fan the integration reports the state of the
refrigeration circuit:

- **whether the compressor is actually running** — not «is the unit switched on»;
- **compressor output** as a percentage;
- **temperature of the indoor coil, of the outdoor coil and of the compressor**;
- **temperature outside**, from the thermometer of the outdoor unit;
- **defrosting** — the pause in heating while the outdoor unit melts its ice.

That makes real compressor starts visible. Starts are what wears the unit down and drives
electricity consumption, yet from air temperature alone you can only guess about them.

Mode, setpoint, fan speed and both swings are exposed as sensors on top of the climate
entity as well, because Home Assistant draws no history for climate attributes beyond
temperature.

<!-- ha-marketplace:exclude-start -->
## Installation

**Home Assistant 2026.11 and newer:** open Settings → Marketplace, find **AirCore** and
install it.

**Older versions:** find **AirCore** in HACS, install the integration, restart Home
Assistant.

The button opens the right one of the two:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Manually:** copy `custom_components/aircore` into your configuration's
`custom_components` folder and restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Setup

Settings → Devices & services → Add integration → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Units are discovered on the network automatically — pick yours from the list and give it
a name. If a unit stays silent (different subnet, router filtering broadcasts), enter its
address by hand: the probe aimed at a single address gets through, and the MAC is read
from the device itself.

Once one unit is added, the rest do not need the dialog. Every time it starts, the
integration searches the network and puts the units it finds under **Discovered** on the
Devices & services page, where each only needs a name. A unit that has just joined the
WiFi network shows up there as well.

### Newer AUX modules (experimental)

Units of the last few years — AUX and the brands built on its hardware — carry a newer
Broadlink module with AUX's own firmware. It no longer speaks the classic Broadlink
protocol: firmware 52xxx or 62xxx in the vendor app, a network name like
`AC_SMT-xx-xx-xx`, and no answer on UDP port 80. Such a module keeps a local TCP server
on port 12416, and the integration talks to the unit through it, still without the
cloud. The unit is found on the network or added by its address the same way; nothing
has to be chosen.

The module hands out the passcode its connection is keyed with only once: firmware
52xxx after every power-up, later firmware only when the module is set up. The
integration takes it when the unit is added and keeps it. A unit set up in AC Freedom is
added right away: by an owner's report the app reaches the unit through the cloud and
leaves the passcode alone.

A module that keeps its passcode back has handed it out already, most likely to the app
that set it up. The form then offers two ways on: type the passcode in, or sign in to
AUX Home once and let the integration take the passcode that cloud keeps for the unit.
The email and password are used for that one request and are not stored; from then on
the unit is reached locally. Signing in signs the account out of the app on the phone.
With firmware 52xxx switching the unit off at the mains for a minute and adding it again
works too.

A unit that is not on WiFi yet can be set up by Home Assistant itself, over Bluetooth,
without any vendor app (experimental, for modules with Bluetooth: firmware 62xxx and the
modules of the AUX Home app). Put the unit into setup mode with its remote, the way the
vendor app asks to when adding a unit: Home Assistant hears it over its Bluetooth adapter
or a Bluetooth proxy and offers it under **Discovered**, or in the list of the form. Enter
the 2.4 GHz network; the module answers with its passcode, joins the network and is
added. It stays free to be added to the AUX Home app later.

When Home Assistant reaches such a unit through a router (another VLAN or subnet), TCP
port 12416 has to pass, and the MAC address of the unit is asked for: the connection is
keyed with it, and across a router nothing reveals it.

This road was worked out from the module firmware and has been confirmed on one real
unit so far (AUX, firmware 52020). If yours is not added or behaves oddly, please open
an issue with the debug log (see below) — every step of the connection is written there.

### If a unit cannot be added

- **“Device does not respond”** — nothing answered the probe. The unit and Home Assistant
  may sit in different networks, but UDP port 80 has to pass between them in both
  directions; a successful ping does not prove that it does.
- **The unit is added to AC Freedom and stays silent.** With some firmware the module
  stops answering on the local network once the unit is added to the app. Owners report
  that this helps: delete the unit in the app, reset its WiFi module, and go through
  the app's pairing only until the unit joins the WiFi network, without finishing the
  “add device” step. The unit is then controlled from Home Assistant only.
- **“…is not a supported air conditioner module”** — a Broadlink device answered, but it
  is not an air conditioner of type `0x4E2A`. Please open an issue with the type shown.
- **“…did not let the integration read the unit”** — a newer AUX module took the
  connection and then answered nothing. Please open an issue with the debug log.

A unit that was handed a new address by the router is found again by itself: it is
recognised by MAC, and the new address is stored when Home Assistant starts or when the
unit asks the router for an address. Adding the unit again by its new address does the
same at once.

To see what answered and with which type, enable debug logging and try again:

```yaml
logger:
  logs:
    custom_components.aircore: debug
```

### Options

The «Configure» button on the integration:

| option | default | why |
|---|---|---|
| Settings poll, seconds | 30 | mode, target and fan change rarely |
| Sensor poll, seconds | 30 | temperature and compressor come in a separate request |
| Compressor and coil sensors | on | turn off if you only need climate |
| Response timeout, seconds | 5 | raise it if the unit sits far from the access point |
| Debug mode | off | writes raw packets to the log |

## Entities

One device per air conditioner:

- **climate** — modes (cool, heat, dry, fan, auto), target temperature in 0.5° steps, fan
  speeds (auto, low, medium, high, mute, turbo), vertical louvres (7 positions) and
  horizontal swing (on/off);
- **sensors** — air temperature, indoor coil temperature, compressor output, outdoor
  temperature, outdoor coil temperature, compressor temperature;
- **binary sensors** — compressor running, defrost;
- **switches** — display, sleep mode, economy mode, ionizer, self-clean, dry after
  shutdown, remote thermometer (iFeel), auxiliary heat, power limit;
- **number** — power limit level.

**The thermometers of the outdoor unit** exist on inverter units. A unit that has none
sends nothing in their place, and the sensor stays empty. A few minutes after the unit
is switched off its outdoor part goes quiet, and all three readings stay as they were
until it reports again: once in a few hours, or when the unit is switched on. A
compressor that shows thirty degrees an hour after a stop is such a leftover.

**Economy mode** is the ECO button of the remote. The unit accepts it in cooling; in
heating and fan mode it turns the switch back off by itself.

**Auxiliary heat** is the electric heater some units carry next to the heat pump. The
unit keeps it on in heating mode only: in any other mode, or switched off, it turns the
switch back off by itself.

**Power limit** keeps the compressor of an inverter unit from going above the chosen
share of its full output, from 30 to 100 %. Picking a level switches the limit on; the
unit forgets the level once the limit is switched off. A limited unit may fail to reach
the setpoint in hard frost or heat. Not every inverter unit has it: of the units it was
tried on, an AUX one keeps the limit, and Zanussi ones drop it and turn the switch back
off.

**Functions without a control of their own** — child lock, comfortable wind, degrees
Fahrenheit on the display — stay the way the remote or the app set them: a command from
Home Assistant sends the bits it has no name for back unchanged.

The device page also shows the firmware version of the WiFi module, when the module
reports one.

### When a unit lacks a function

Units differ: one has no ionizer, another no electric heater, an on-off unit has no
thermometers in its outdoor part. The protocol does not tell which functions a unit has,
so every unit gets the full set of entities, and a missing function shows itself like
this:

- **A switch** takes the command and goes back to off within seconds, at the latest
  with the next settings poll: the unit drops what it cannot do, and the integration
  shows what the unit reports. **Power limit level** then reads “unknown”. No error is
  raised, because the unit did answer, and nothing else about it changes.
- **A function that does not fit the current mode** looks the same: economy mode in
  heating, auxiliary heat outside heating, sleep mode in fan or dry mode. Try it in its
  own mode before deciding that the unit lacks it.
- **A sensor with no thermometer behind it** stays empty or shows a value that never
  changes. **Defrost** stays off on a unit that never defrosts.

An entity your unit has no use for can be disabled on the device page. Left as it is,
it does no harm.

## Examples

Entity names below are placeholders: Home Assistant builds them from the name you gave
the unit. Check the entity list for the exact ones.

### Count compressor starts per day

Wear and electricity are driven not by the air conditioner running, but by frequent
compressor starts. The unit has no such counter, but it is easy to assemble:

```yaml
sensor:
  - platform: history_stats
    name: Compressor starts today
    entity_id: binary_sensor.<your_unit>_compressor
    state: "on"
    type: count
    start: "{{ today_at('00:00') }}"
    end: "{{ now() }}"
```

The same helper in `time` mode shows how many hours the compressor actually worked —
a direct proxy for consumption.

### Warn about a freezing coil

A coil staying below zero usually means a clogged filter or low refrigerant:

```yaml
automation:
  - alias: Air conditioner is freezing up
    triggers:
      - trigger: numeric_state
        entity_id: sensor.<your_unit>_indoor_coil_temperature
        below: 0
        for: "00:15:00"
    actions:
      - action: notify.persistent_notification
        data:
          message: >-
            Coil below zero for over 15 minutes.
            Check the filter and refrigerant level.
```

### Quiet night mode

The unit beeps on every fan speed change, so at night those are worth minimising:

```yaml
automation:
  - alias: Air conditioner for the night
    triggers:
      - trigger: time
        at: "23:00:00"
    actions:
      - action: climate.set_fan_mode
        target:
          entity_id: climate.<your_unit>
        data:
          fan_mode: mute
      - action: switch.turn_off
        target:
          entity_id: switch.<your_unit>_display
```

## Removal

Settings → Devices & services → **AirCore** → three dots next to the unit → «Delete».
Entities and the device disappear along with the entry. The unit itself loses nothing:
the integration stores no settings on it and requires no unpairing.

To remove the integration entirely, delete `custom_components/aircore` (or remove it
in HACS) and restart Home Assistant.

## Known limitations

**Timers** are not exposed by the unit: the protocol structure has the fields, but no
data block ever carries a timer value. The app most likely implements timers in the
cloud rather than in the appliance.

**iFeel** can be switched on and off, but feeding the unit your own sensor readings is
impossible — the protocol has no command for writing an external temperature. With iFeel
on, the unit takes temperature from its remote.

**Readings outside physically possible bounds** (coil beyond −40…80 °C) are discarded:
occasionally the unit sends a corrupted packet where several values jump at once and
return a second later. The bounds are generous on purpose — a freezing coil goes below
zero, heating pushes it past fifty, and an idle unit simply mirrors the room.

**Horizontal louvres** have only two states — swinging or not. Intermediate positions are
not reported, even though the remote can stop them anywhere.

**The firmware version** is not shown for the newer AUX modules: they have no request
that returns it.

**Compressor fields** are read from a byte layout that may differ between brands. When a
reading contradicts the unit's state, it is dropped and the sensor stays empty rather
than showing a plausible but wrong number.

## Protocol

Communication runs over UDP port 80; the payload is encrypted with AES-128-CBC using a
key issued during authentication. Request structure:

```
bb 00 06 80 00 00 | CODE | 00 | SELECTOR | 01 | data
```

| code / selector | operation |
|---|---|
| `0x02` / `0x11` | read settings |
| `0x02` / `0x21` | read sensor |
| `0x0f` / `0x01` | write settings, 13 bytes of data |

The selector is closer to a register address than to «what to read»: some of them
(`0x08`–`0x0e`) move the louvres instead of returning data.

Replies start with `bb 00 07` on success and `bb 00 01` on refusal. The unit serves one
request at a time and refuses concurrent ones, so the integration retries.

The key exchange starts from a key that is the same for every Broadlink device, so the
encryption does not authenticate anyone: whoever can reach the unit over the network can
control it, with this integration or without. Keep the units on a network you trust.

The newer AUX modules carry the same requests over TCP port 12416. A message is `a5 a5`,
its length, a type and a serial number, the payload and a CRC-16. A session is opened
with a key made of the passcode of the module and its MAC: the client sends a session key
encrypted with it, and frames for the unit then travel encrypted with the session key
(AES-128-CBC). The module hands its passcode to the first one who asks after it is
powered on or set up, so the same warning applies: this is not much of a lock either.

## License

MIT
