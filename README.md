![Local control of Broadlink air conditioners with the AC Freedom or AUX Home app in Home Assistant](docs/images/banner-en.png)

**English** · [Русский](docs/README.ru.md) · [Español](docs/README.es.md) · [Deutsch](docs/README.de.md) · [Français](docs/README.fr.md) · [Nederlands](docs/README.nl.md) · [Italiano](docs/README.it.md) · [Polski](docs/README.pl.md) · [Português (Brasil)](docs/README.pt-BR.md) · [Türkçe](docs/README.tr.md) · [Čeština](docs/README.cs.md) · [简体中文](docs/README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

# AirCore

AirCore talks to the air conditioner directly, over your own network: the factory
Broadlink WiFi module of the unit answers Home Assistant itself. No vendor cloud, no
account, no MQTT broker, no bridge, nothing to flash or solder.

- **Works without the internet.** When the vendor's cloud is down, slow or gone for good,
  or the internet is out, the unit still does what Home Assistant tells it.
- **Fast.** A command goes straight to the unit, not on a round trip through a server
  abroad, and the state comes from the unit itself.
- **Nothing leaves the house.** Your temperatures, your schedule and when you are at home
  are not sent to anyone.
- **The factory hardware stays as it is.** No board to buy, no firmware to replace; the
  vendor app can keep working alongside.
- **In 12 languages.** The interface in Home Assistant is translated into them, and so is
  this README.

It covers AUX units and the many brands built on AUX hardware.

<details>
<summary>Screenshot: a unit heating a bedroom</summary>

![A unit heating a bedroom: real readings of one winter afternoon, with the compressor starting, running at full output and settling.](docs/images/dashboard-en.png)

</details>

- [Will my unit work?](#will-my-unit-work)
- [What it reads beyond the settings](#what-it-reads-beyond-the-settings)
- [Installation](#installation)
- [Adding a unit](#adding-a-unit)
- [If a unit cannot be added](#if-a-unit-cannot-be-added)
- [Options](#options)
- [Entities](#entities)
- [Examples](#examples)
- [Privacy and network](#privacy-and-network)
- [Removal](#removal)
- [Known limitations](#known-limitations)
- [How it works](#how-it-works)
- [Reporting a unit, contributing](#reporting-a-unit-contributing)

## Will my unit work?

**If the unit is controlled through the AC Freedom app, it most likely will.** The name
on the front panel matters little: many brands sell units made by AUX, with the same
electronics and the same WiFi module. The integration needs neither the app nor its
account in daily use. The units it was written on stay added to AC Freedom and work in
both.

**Units set up in the AUX Home app**, the other app of the brand with a cloud of its
own, are supported as well. Signing in to AUX Home and the setup over Bluetooth have
both worked on real units, and an owner controls two units with firmware 62018 over
Bluetooth. If you have such a unit, whether it works or not, please say so in an
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose): an owner's report is
what makes it confirmed.

**Reported working over the local network:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Sold with AC Freedom or AUX Home**, by the makers' manuals or owners' reports: ANDE,
Argo, TECO, York.

**Built on the same electronics** — such a unit fits when it comes with the factory WiFi
module and one of the two apps: Abion, AC Electric, Almacom, Arielli, Baxi, Baymak,
Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux, Erisson,
Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu, Kenwood,
Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima, Neoline,
One Air, Osaka, Pioneer (before 2016), Quadro, Roda, Rovex, Royal Clima, RVX, Sakata,
Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard, Soling,
Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Which WiFi module the unit has

All of them are made by Broadlink, and the integration tells them apart on its own.
Neither the brand nor the model tells which module a unit has — the same model has been
sold with different ones. The firmware number shown in the app does:

| Module | Firmware in the app | Name in the router |
|---|---|---|
| older, classic Broadlink protocol (type `0x4E2A`; other types [experimentally](#experimental-support)) | 10xxx | — |
| newer, AUX firmware, set up in AC Freedom | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| newer, set up in AUX Home | for example 71xxx | `AUX_SMT-xx-xx-xx` |

The newer modules have been met in ANDE, Argo, AUX, Centek, Rcool, Rinnai, Tornado and
York units made since about 2020.

### Experimental support

An older module tells its Broadlink type, and AC Freedom knows more air conditioners than
type `0x4E2A`: multi-split and VRF systems, units with 0.5° steps, units without the auto
mode or with more fan speeds (types `0x62C0`, `0xAF7F`, `0xAF82`, `0x621F`, `0x6228`,
`0x51C5`, `0x6245`, `0xAC56`, `0x4EA4`). AirCore accepts them **experimentally**: they
are found and added like any unit and decoded the same way, but none has been confirmed
on a real unit yet. The device page of such a unit reads «Air conditioner
(type 0x…, experimental)». Whether it works or not, please say so in an
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) with the brand and the
model: an owner's report is what makes a type supported.

**Heat pumps, dehumidifiers and portable units** are not decoded yet. Adding one by its
address still helps: the form says that its type is not supported yet, and the log of
Home Assistant gets one warning, starting with `AirCore: device type`, with what the
device answered. Open an issue
[«Another device»](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
with that line and the model, and support is built together with you.

**Air conditioners of the Intelligent AC app** (TCL, Hyundai and others) speak another
language over the same kind of module and are not decoded yet either; adding one by its
address writes its state to the log the same way. A module bound in the app may be
locked and keep its state back; the line then says so, and an issue helps anyway.

### What does not fit

- **Heat pumps** that heat water: AC Freedom controls them too, but they are a different
  kind of device and are not decoded yet; how to help is in
  [Experimental support](#experimental-support).
- **Kentatsu KSGMA26HFAN1 and Royal Clima RCI-PF40HN**: they speak a different protocol.

Is your brand missing, or did a listed one fail? Please
[open an issue](https://github.com/maxmirazh33/aircore/issues/new/choose) with the brand,
the model and the firmware number: the list is kept from such reports.

## What it reads beyond the settings

Alongside mode, temperature and fan the integration reports the state of the
refrigeration circuit:

- **whether the compressor is actually running** — not «is the unit switched on»;
- **compressor output** as a percentage;
- **temperature of the indoor coil, of the outdoor coil and of the compressor**;
- **temperature outside**, from the thermometer of the outdoor unit;
- **defrosting** — the pause in heating while the outdoor unit melts its ice;
- **fault code** — the code the unit reports when something is wrong, 0 while all is well.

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

## Adding a unit

Settings → Devices & services → Add integration → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

The forms and the names of the entities follow the language of Home Assistant and exist
in 12 languages: English, Russian, Spanish, German, French, Dutch, Italian, Polish,
Portuguese (Brazil), Turkish, Czech and Chinese (Simplified).

### A unit on your network

Units are found on the network automatically: pick yours from the list and give it a
name. If a unit stays silent (different subnet, router filtering broadcasts), enter its
address by hand: a probe aimed at a single address gets through, and the MAC is read from
the device itself.

<details>
<summary>Screenshot: adding a unit</summary>

![The form for adding a unit lists the units found on the network; a unit that is not there is added by its address.](docs/images/add-en.png)

</details>

Once one unit is added, the rest do not need the dialog. Every time it starts, the
integration searches the network and puts the units it finds under **Discovered** on the
Devices & services page, where each only needs a name. A unit that has just joined the
WiFi network shows up there as well, and so does a unit that the router moved to another
address — it is recognised by its MAC and the new address is stored.

### The passcode of a newer module

A newer module keys its connection with a passcode and hands that passcode out only
once: firmware 52xxx after every power-up, later firmware only while the module is being
set up. The integration takes it when the unit is added and keeps it. A unit set up in
AC Freedom is usually added right away: by an owner's report the app reaches the unit
through the cloud and leaves the passcode alone.

A module that keeps its passcode back has already handed it out, most likely to the app
that set it up. The form then offers two ways on:

- **Sign in to AUX Home and take it from there** — the integration signs in once, finds
  the unit by its MAC and takes the passcode that the AUX Home cloud keeps for it. The
  email and the password are used for that one request and are not stored; from then on
  the unit is reached locally. An AUX Home account stays signed in on one device at a
  time, so the app on the phone is signed out and has to be signed in again.
- **Enter the passcode** — ten characters, as the AUX Home cloud lists it, or twenty hex
  digits.

With firmware 52xxx, switching the unit off at the mains for a minute and adding it again
works too.

A module that answers none of the ways above is still reachable over Bluetooth. A module
that is bound to the AUX Home app takes a session there from anyone — the key of the
session is guarded by the firmware, not by a secret — and unlocks the control to the
passcode that AUX Home lists. When the passcode opens no session over the network and
the module is in sight of the Bluetooth of Home Assistant, the unit is added over
Bluetooth: from then on it is polled over a Bluetooth link that is held between polls,
and the entry needs the module seen over Bluetooth when Home Assistant starts. On a Home
Assistant without Bluetooth of its own, an ESP32 acting as a Bluetooth proxy near the
unit does. With firmware 62018 both the state and the commands work this way, by an
owner's report; whether it works for your unit or not, please say so in an
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### A unit that is not on WiFi yet — over Bluetooth

A newer module with Bluetooth (firmware 62xxx and the modules of AUX Home) can be set up
by Home Assistant itself, without any vendor app:

1. Put the unit into WiFi setup mode with its remote, the way the vendor app asks to when
   adding a unit.
2. Home Assistant hears it over its Bluetooth adapter or a Bluetooth proxy and offers it
   under **Discovered** — or pick it in the list of the form, marked «Bluetooth: not on
   WiFi yet».
3. Enter a name, the 2.4 GHz network and its password.

The module answers with its passcode, joins the network, and the integration adds it as
soon as it shows up there — or asks for its address when Home Assistant does not hear it
behind a router. The module stays free of any vendor account and can still be added to
the AUX Home app later. Some firmware gives the module a new passcode when the app sets
it up; AirCore then asks the module for it, and if the app has taken it first, the unit
is added again with **Sign in to AUX Home and take it from there**.

The setup over Bluetooth has worked on a module with firmware 62018: it took the network
and handed out its passcode. Whether it works for your unit or not, please say so in an
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Behind a router

When Home Assistant reaches a unit through a router (another VLAN or subnet), the port
of its module has to pass in both directions: UDP 80 for the older module, TCP 12416 for
the newer one. For a newer module the MAC address is asked for as well: the connection is
keyed with it, and across a router nothing reveals it. The router's client list shows it.

Nothing finds such a unit when its address changes. Open the three dots next to it on the
integration page, choose **Reconfigure** and enter the new address: the form checks that
the same unit answers there.

## If a unit cannot be added

| What the form says | What it means and what to do |
|---|---|
| Device does not respond | Nothing answered the probe. UDP port 80 (older module) or TCP port 12416 (newer one) has to pass between the unit and Home Assistant; a successful ping does not prove that it does. |
| …is not supported yet | A Broadlink device answered, but AirCore cannot decode its type yet. What it answered is in the log, in a warning that starts with `AirCore: device type`: please open an issue [«Another device»](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) with that line and the model. |
| The module refuses local control: it is locked in the vendor app | The app that set the unit up has locked its module, which then lets nothing else in. Add the unit to AC Freedom again and stop the setup as soon as it has joined the network, before the app asks for a room; or switch the lock off in the BroadLink app (open the unit, … at the top right, «Lock device»). |
| …did not let the integration read the unit | A newer module took the connection and then answered nothing. If you typed the MAC, check it; otherwise please open an issue with the debug log. |
| The module did not accept this passcode | The typed passcode is not the module's: check it and try again. |
| The module did not accept the passcode from the AUX Home cloud · The unit did not accept the passcode it handed out over Bluetooth | The module refused a passcode it should know: please open an issue with the debug log. |
| AUX Home refused the email or the password | Check them: they are the ones you sign in to the AUX Home app with. AirCore looks for the account on every regional server; the country only decides which one is asked first. |
| AUX Home refused the sign-in: … | The form shows the reason the server gave. An account made with a phone number, Google or Facebook needs a password set in the AUX Home app first; after failed attempts, sign in once in the app, then try again. |
| This account has no air conditioner with this MAC address | Sign in with the account the unit is added to (a shared unit counts). |
| The unit took the network but kept its passcode | The unit was not in setup mode. Reset its WiFi with the remote and try again. |

**A unit added to AC Freedom stays silent.** With some firmware the module stops answering
on the local network once the unit is added to the app. Owners report that this helps:
delete the unit in the app, reset its WiFi module, and go through the app's pairing only
until the unit joins the WiFi network, without finishing the «add device» step.

To see every step of the connection while a unit is being added, switch debug logging on
without a restart: in Developer tools → Actions switch to YAML mode and run:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Then try again and look at the log. For a unit that is added, **Debug logging (every step
and the raw frames)** in the options of the integration does the same and switches it off
again.

The passcode of the module is never written to the log; the MAC is, mask it if you post
the log.

## Options

The «Configure» button on the integration:

| Option | Default | Why |
|---|---|---|
| Settings poll, seconds | 30 | mode, target and fan change rarely |
| Sensor poll, seconds | 30 | temperature and compressor come in a separate request |
| Sensors, switches and power limit | on | off leaves only the climate entity |
| Response timeout, seconds | 5 | raise it if the unit sits far from the access point |
| Debug logging (every step and the raw frames) | off | writes every step of AirCore and the raw frames of every poll to the log at once, with no configuration.yaml or restart; switched off, the log is as before |
| Offer the functions the unit turned down again | off | shown once the unit has turned a function down, see below |

## Entities

One device per air conditioner:

- **climate** — modes (cool, heat, dry, fan, auto), target temperature in 0.5° steps, fan
  speeds (auto, low, medium, high, mute, turbo), vertical louvres (swing, auto and five
  fixed positions) and horizontal swing (on/off);
- **sensors** — air temperature, indoor coil temperature, compressor output, outdoor
  temperature, outdoor coil temperature, compressor temperature, and mode, target
  temperature, fan speed and both swings for history;
- **binary sensors** — compressor running, defrost;
- **diagnostic sensor** — fault code;
- **switches** — display, sleep mode, economy mode, ionizer, self-clean, dry after
  shutdown, remote thermometer (iFeel), auxiliary heat, power limit;
- **switches of functions few models have** — child lock, comfort airflow, windless
  cooling, fresh air, presence sensing, air quality indicator (the light of a model with a
  fresh air module that shows how clean the air is); a unit without one turns it down, see
  below;
- **button** — check functions;
- **number** — power limit level.

<details>
<summary>Screenshot: the device page</summary>

![The device page of a unit.](docs/images/device-en.png)

</details>

**The thermometers of the outdoor unit** exist on inverter units. A unit that has none
sends nothing in their place, and the sensor stays empty. A few minutes after the unit
is switched off its outdoor part goes quiet, and all three readings stay as they were
until it reports again: once in a few hours, or when the unit is switched on. A
compressor that shows thirty degrees an hour after a stop is such a leftover. In the cold
the outdoor part also wakes up every few hours while the unit is off, and the compressor
temperature climbs on its own; two rooms can differ by ten degrees because each sensor
holds the last reading of its own unit.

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

**Functions without a control of their own** — degrees Fahrenheit on the display, the
clock of the unit and the rest — stay the way the remote or the app set them: a command
from Home Assistant sends the bits it has no name for back unchanged.

The device page also shows the firmware version of the WiFi module, when the module
reports one.

### When a unit lacks a function

Units differ: one has no ionizer, another no electric heater, an on-off unit has no
thermometers in its outdoor part. The protocol does not tell which functions a unit has,
so every unit gets the full set of entities, and AirCore narrows them down by itself:

- **A function that does not fit the state of the unit** cannot be switched on, and Home
  Assistant says why: economy mode only while cooling and not with the power limit,
  auxiliary heat only while heating, sleep mode only in cooling, drying and heating,
  comfort airflow not in heating and auto modes, windless cooling only while cooling,
  self-clean only while the unit is off, the ionizer, iFeel, child lock and presence
  sensing only while it runs, nothing but the lock while the child lock is on. The air
  quality indicator works only with fresh air on. The switch stays as it is. An automation
  switches the mode first, or in the same action.
- **A function the unit lacks** is found out at once: after a function is switched on,
  AirCore reads the unit back twice within seconds, and a function the unit has dropped
  becomes unavailable, with a notification that says which and on which unit. If the
  unit later reports it on, set from the remote, say, it is offered again; **Offer the
  functions the unit turned down again** in the options forgets all of it.
- **Check functions** on the device page finds this out at once: it switches each function
  that fits the current mode on and back off and remembers which ones the unit kept. Power
  and mode stay as they are, so a function of another mode is checked by pressing again in
  that mode; self-clean is left out, as it starts a cycle that freezes the indoor coil.
  The unit beeps at every command. A function the unit has reported on is never taken for
  missing.
- **A sensor with no thermometer behind it** stays empty or shows a value that never
  changes. **Defrost** stays off on a unit that never defrosts.

<details>
<summary>Screenshot: the result of «Check functions»</summary>

![The notification of «Check functions»: which functions the unit has, which it lacks and are now hidden, and which were not checked in this mode.](docs/images/check-en.png)

</details>

An entity your unit has no use for can be disabled on the device page. Left as it is,
it does no harm.

## Examples

Most of these come from automations that run every day in a home with three such
units, trimmed to the essentials. Entity names are placeholders: Home Assistant builds
them from the name you gave the unit, so check the entity list for the exact ones.

### Cool the room while someone is in it

A presence sensor knows better than a schedule when a room needs cooling. Switch on when
presence has held for two minutes and the room is warm, switch off five minutes after
everyone has left:

```yaml
automation:
  - alias: Living room air conditioner by presence
    triggers:
      - trigger: state
        entity_id: binary_sensor.<living_room_presence>
        to: "on"
        for: "00:02:00"
        id: came
      - trigger: state
        entity_id: binary_sensor.<living_room_presence>
        to: "off"
        for: "00:05:00"
        id: left
    actions:
      - choose:
          - conditions:
              - condition: trigger
                id: came
              - condition: numeric_state
                entity_id: sensor.<living_room_temperature>
                above: 25
            sequence:
              - action: climate.set_temperature
                target:
                  entity_id: climate.<your_unit>
                data:
                  hvac_mode: cool
                  temperature: 24
          - conditions:
              - condition: trigger
                id: left
            sequence:
              - action: climate.turn_off
                target:
                  entity_id: climate.<your_unit>
```

Deciding by the temperature of the room itself, not by the weather, keeps a room that is
already cool from being chilled further.

### Do not switch off under load

Stopping at high output is harder on the compressor than stopping at low output. When the
room empties, let the output come down first:

```yaml
automation:
  - alias: Gentle switch-off
    triggers:
      - trigger: state
        entity_id: binary_sensor.<presence_sensor>
        to: "off"
        for: "00:10:00"
    actions:
      - if:
          - condition: numeric_state
            entity_id: sensor.<your_unit>_compressor_output
            above: 60
        then:
          - action: climate.set_temperature
            target:
              entity_id: climate.<your_unit>
            data:
              temperature: 26
          - wait_for_trigger:
              - trigger: numeric_state
                entity_id: sensor.<your_unit>_compressor_output
                below: 30
            timeout: "00:05:00"
      - action: climate.turn_off
        target:
          entity_id: climate.<your_unit>
```

### Self-clean by compressor hours, not by the calendar

The self-clean cycle freezes the indoor coil and thaws it, washing the dust off. It is
loud and chills the room, and it is worth running after real work — in winter a unit that
only heats does not need it monthly. Count the hours the compressor actually ran and
start the cycle on a warm afternoon, when the unit is off and the room is empty:

```yaml
input_number:
  compressor_hours:
    name: Compressor hours since the last self-clean
    min: 0
    max: 10000
    step: 0.01
    unit_of_measurement: h

automation:
  - alias: Count compressor hours
    triggers:
      - trigger: time_pattern
        minutes: /5
    conditions:
      - condition: state
        entity_id: binary_sensor.<your_unit>_compressor
        state: "on"
    actions:
      - action: input_number.set_value
        target:
          entity_id: input_number.compressor_hours
        data:
          value: "{{ states('input_number.compressor_hours') | float(0) + 5 / 60 }}"

  - alias: Self-clean after 100 compressor hours
    triggers:
      - trigger: time_pattern
        minutes: /30
    conditions:
      - condition: numeric_state
        entity_id: input_number.compressor_hours
        above: 100
      - condition: numeric_state
        entity_id: sensor.<your_unit>_outdoor_temperature
        above: 10
      - condition: time
        after: "10:00:00"
        before: "21:00:00"
      - condition: state
        entity_id: climate.<your_unit>
        state: "off"
      - condition: state
        entity_id: binary_sensor.<room_presence>
        state: "off"
    actions:
      - action: switch.turn_on
        target:
          entity_id: switch.<your_unit>_self_clean
      - delay: "01:00:00"
      - action: switch.turn_off
        target:
          entity_id: switch.<your_unit>_self_clean
      - action: input_number.set_value
        target:
          entity_id: input_number.compressor_hours
        data:
          value: 0
```

Counting by «the unit is in cooling mode» would be wrong: a thermostat keeps a unit in
cooling for hours with the compressor standing still. The compressor sensor shows the
real thing.

### A dark display and a quiet fan for the night

The display of the unit lights up a dark bedroom, and every fan change beeps. At night
switch the display off and the fan to mute, in the morning back:

```yaml
automation:
  - alias: Bedroom air conditioner for the night
    triggers:
      - trigger: time
        at: "22:30:00"
        id: night
      - trigger: time
        at: "09:00:00"
        id: day
    conditions:
      - condition: not
        conditions:
          - condition: state
            entity_id: climate.<your_unit>
            state: "off"
    actions:
      - choose:
          - conditions:
              - condition: trigger
                id: night
            sequence:
              - action: switch.turn_off
                target:
                  entity_id: switch.<your_unit>_display
              - action: climate.set_fan_mode
                target:
                  entity_id: climate.<your_unit>
                data:
                  fan_mode: mute
        default:
          - action: switch.turn_on
            target:
              entity_id: switch.<your_unit>_display
          - action: climate.set_fan_mode
            target:
              entity_id: climate.<your_unit>
            data:
              fan_mode: auto
```

A closing curtain or a «sleeping» switch makes a better trigger than the clock, if you
have one.

### Warn about a freezing coil

A coil that stays below zero means a clogged filter or low refrigerant:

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
          title: Air conditioner is freezing up
          message: >-
            {{ trigger.to_state.name }} has stayed below zero for over 15 minutes
            ({{ trigger.to_state.state }} °C). Check the filter and the refrigerant.
```

### Count compressor starts per day

Starts, not running time, wear the compressor down. The unit has no such counter, but it
is easy to assemble:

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

The same helper in `time` mode shows how many hours the compressor worked today.

## Privacy and network

- **Daily use is local.** Polling and commands go between Home Assistant and the unit
  only, over the local network or Bluetooth. Nothing is sent to any cloud.
- **The AUX Home cloud is asked once**, and only if you choose to sign in when a newer
  module keeps its passcode back. The email and the password go to AUX's server for that
  one request and are not stored.
  AirCore is not an AUX product: AUX may change its cloud at any time, and this way may
  then stop working. The local control does not depend on it.
- **Bluetooth is used for two things**: to set a unit up, and to control a unit that was
  added over Bluetooth. During the setup the WiFi network and its password go to the
  module over Bluetooth; Home Assistant keeps neither. The module is also given the AUX
  Home cloud addresses it would use anyway.
- **What is stored**: the address, the MAC and, for a newer module, its passcode, in the
  configuration entry of the unit. Diagnostics leave out the address, the MAC and the
  passcode.

The local protocols of these modules are weak locks: whoever can reach a unit over the
network can control it, with this integration or without. See [SECURITY.md](SECURITY.md).

## Removal

Settings → Devices & services → **AirCore** → three dots next to the unit → «Delete».
Entities and the device disappear along with the entry. The unit itself loses nothing:
the integration stores no settings on it and requires no unpairing.

To remove the integration entirely, delete `custom_components/aircore` (or remove it
in HACS or the Marketplace) and restart Home Assistant.

## Known limitations

**Timers** are not offered. The settings frame does carry the timer of the remote — its
hours and minutes and a bit that arms it — but sending it back would arm it again with
every command, so AirCore leaves it out of what it writes.

**iFeel** can be switched on and off, but feeding the unit your own sensor readings is
impossible — the protocol has no command for writing an external temperature. With iFeel
on, the unit takes temperature from its remote.

**Readings above what the part can reach** (a coil above 80 °C, outdoor air above 70 °C,
a compressor above 95 °C) are discarded: occasionally the unit sends a corrupted packet
where several values jump at once and return a second later. The limits are generous on
purpose: heating pushes a coil past fifty, and nothing is cut off below, because a
freezing coil does go below zero.

**Horizontal louvres** have only two states — swinging or not. Intermediate positions are
not reported, even though the remote can stop them anywhere.

**The firmware version** is not shown for the newer modules: they have no request that
returns it.

**Energy use** that the vendor apps show is cloud statistics; the unit does not report it
over the local network.

**Compressor fields** are read from a byte layout that may differ between brands. A
reading that contradicts the unit's state is dropped rather than shown as a plausible but
wrong number: a compressor reported running while the unit is off is shown as stopped,
and a thermometer reading beyond what the part can reach leaves its sensor empty.

## How it works

The older module speaks the classic Broadlink protocol over UDP port 80. The newer
modules carry the same requests to the unit over TCP port 12416, in sessions keyed with
the passcode of the module and its MAC, and take their WiFi network over Bluetooth while
they are being set up. Frames, keys and the setup message are described in
[docs/PROTOCOL.md](docs/PROTOCOL.md).

## Reporting a unit, contributing

A unit that works, one that does not, an idea — the
[issue forms](https://github.com/maxmirazh33/aircore/issues/new/choose) ask for what helps.
How to set up the tests, the translations and the rest is in
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT

AirCore is an independent project, not made, endorsed or supported by Broadlink, AUX or
the makers of the units. Their names are used only to say which devices and apps it works
with.
