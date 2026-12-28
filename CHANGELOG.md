# Changelog

What changed in each release, newest first. The section of a version is also the
description of its GitHub release, which the Marketplace and HACS show next to the update.

## 1.3.0 — 2026-12-28

### Added

- A diagnostic sensor with the fault code the unit reports, 0 while all is well.
- Switches for functions few models have — child lock, comfort airflow, windless
  cooling, fresh air, presence sensing, air quality indicator. A unit without the function
  turns it down, and its switch becomes unavailable, see the next lines.
- A «Check functions» button: it switches each function that fits the current mode on and
  back off and remembers which ones the unit kept, so the functions the unit lacks become
  unavailable at once. Power and mode stay as they are; self-clean is left out. A
  notification says that the check runs and then what it found.
- Adding a newer module whose passcode opens no session — a module of the AUX Home app
  whose passcode from the cloud is turned down — also asks for the passcode with the
  plain request the module may answer on the same port, up to three times. The passcode
  is still tried first, and a unit that is added keeps to its passcode while it is
  polled, so the units that work stay as they are.
- A module that keeps its passcode to itself — bound to the AUX Home app, silent to
  every passcode request over the network — is controlled over Bluetooth. The session
  key of that road is guarded by the firmware, not by a secret, and the passcode
  unlocks the control. The link and the session are held between polls, and the session
  is opened anew whenever the link drops or the module falls silent. A unit is added
  over Bluetooth when its passcode, from the cloud or typed in, opens no session over
  the network and the module is in sight of the Bluetooth of Home Assistant. When it is
  not, the form says which way — Home Assistant has no Bluetooth that connects, or it
  could not reach the module — and what to bring near the unit. The entry keeps the
  Bluetooth address — the module found on the network does not move it, and there is
  no address to reconfigure — and waits at startup until the module is seen over
  Bluetooth; the adapter or proxy that reaches it is looked up anew before every link.
  On a Home Assistant without Bluetooth of its own, an ESP32 acting as a Bluetooth
  proxy does.
- A newer module that stays silent to every session over the network is also tried with
  counted frames while it is added: a counter of the session travels inside the
  encryption, the way the frames of the Bluetooth road are counted, first with the
  passcode and then with the value of the firmware. The way a unit was taken is kept
  with its entry — the value of the firmware, when it opened the session, in place of
  the passcode — so the units that answer without the counter never wait through it.
- A function the unit lacks is found out at once: after a function is switched on, the
  unit is read back twice within seconds, and a function it has dropped becomes
  unavailable, with a notification that names it and the unit. The unit undoes it by
  reporting the function on, and an option of the integration offers all of them again.
  A function the unit has reported on is never taken for missing.

### Changed

- The README opens with a banner in its language. Its screenshots are taken anew with the
  current interface, two more show adding a unit and the result of «Check functions»,
  and all four are folded away until opened.
- The device of a unit is looked up within its own entry, as Home Assistant 2027.8 will
  require: a lookup by identifier alone stops working there.
- **Debug logging** in the options of the integration switches the whole debug log of
  AirCore on and off by itself — every step and the raw frames — at once, with no
  configuration.yaml or restart; switched off, the log is as before. The raw frames are
  written at debug level, so Home Assistant's own «Enable debug logging» shows them too.
- Switching on a function that does not fit the state of the unit is refused with the
  reason — economy mode outside cooling, auxiliary heat outside heating, sleep mode in fan
  and auto modes, self-clean while the unit runs, anything but the lock while the child
  lock is on — instead of being sent and thrown back by the unit.
- The debug log of the sign-in to AUX Home shows what the cloud lists for the unit — its
  model and functions among the rest. The passcode and anything naming the account, the
  network or a place show only by name and length, never by value. With the debug log
  on, it also shows the firmware the cloud has for the Wi-Fi module of the unit.

### Fixed

- The warning of an AUX Home server that an account is locked after a few more failed
  attempts was taken for a lock: the form said the account was locked, and the other
  servers were not asked. It is now taken like a wrong email or password, so the account
  is still looked for on the other servers, and a lock is reported only when a server
  says the account is locked.
- Signing in to AUX Home with an account of the Americas, Asia or Russia: AirCore asked
  only the European server, which answers «incorrect account or password» to an account
  it does not keep just as to a wrong password. It now asks the server of the chosen
  country first, then the other regional servers, and stays with the one that keeps the
  account; the email or the password is called wrong only when no server takes them. A
  server that cannot be reached no longer ends the sign-in.
- A refusal of AUX Home other than a wrong password — a picture check, an account made with
  a phone number or a social login and no password, an account the server limits — is no
  longer shown as a wrong password: the form shows the message of the server, and the
  other regional servers are still asked.
- AirCore says in the README that it is an independent project, and that AUX may change
  its cloud and so end the sign-in to AUX Home; the local control does not depend on it.
- A command from Home Assistant set the clock of the unit to 0:15: the bytes taken for a
  part of the timer hold the clock. They are now sent back as the unit reported them; the
  timer itself is still left out.
- Defrosting was also read from a bit that tells the indoor fan runs, so on some units the
  defrost sensor came on outside defrosting. Only the defrost bit is read now.
- A module locked in the vendor app was reported as a unit that does not respond. Its
  refusal of the session is now told apart: the form says the module is locked and how to
  switch the lock off, and the discovery and the debug log tell whether a module is locked.
- Setting up a unit over Bluetooth tells the module the AUX Home cloud of the region of the
  country of Home Assistant, in five fields. It was told the defaults of its firmware,
  which lead to the cloud in China.

## 1.2.0 — 2026-12-15

### Added

- The interface and the README in ten more languages: Spanish, German, French, Dutch,
  Italian, Polish, Portuguese (Brazil), Turkish, Czech and Chinese (Simplified). The
  translations of the README, Russian among them, are in `docs/`.
- Units set up in the AUX Home app: when the module keeps its passcode
  back, the form offers to type it in or to take it from the AUX Home cloud with one
  sign-in. The account is not stored; the unit is then reached locally. Network names
  like `AUX_SMT-xx-xx-xx` are found when the unit joins WiFi. Not confirmed on a real unit
  yet: please say in an issue whether it works.
- Setting up a unit over Bluetooth: a newer module in setup mode is heard
  through the Bluetooth of Home Assistant and offered under **Discovered**. The form sends
  it the WiFi network, takes its passcode from the answer and adds the unit once it is on
  the network, without any vendor app. Not confirmed on a real unit yet either.
- Changing the address of a unit by hand: **Reconfigure** in the menu of the unit takes
  the new address and checks that the same unit answers there — for a unit behind a router
  that nothing finds when its address changes.
- Error messages of a refused command or a failed poll are translated.
- Experimental support for more air conditioners of the AC Freedom app: the Broadlink types
  0x62C0, 0xAF7F, 0xAF82, 0x621F, 0x6228, 0x51C5, 0x6245, 0xAC56 and 0x4EA4 (multi-split,
  VRF, units with 0.5° steps or without the auto mode) are found and added like 0x4E2A
  and spoken to under their own type. They are decoded the same way and have not been
  confirmed on a real unit yet; the device page and the diagnostics name the type.
- A Broadlink device of a type AirCore cannot decode yet — a heat pump, a dehumidifier, a
  portable unit — entered by address is asked what it is: the answers to the hello, the
  session and the reads of settings and sensors go raw into one warning in the log, to be
  sent in an issue «Another device». The error of the form says so.
- Air conditioners of the Intelligent AC app (TCL, Hyundai and others, Broadlink types
  0x507A, 0x507B, 0x507C and 0x5108) entered by address are asked for their JSON state in
  research mode, and the line tells whether the module is locked; they are not decoded yet.

### Changed

- The list of units in the form is translated, like the rest of it.
- «Debug mode» writes the raw frames to the log without debug logging turned on.
- The READMEs describe the experimental support and how to report a device AirCore cannot
  decode yet, and list 23 more brands built on AUX boards; `docs/PROTOCOL.md` lists the
  device types.
- The README is rewritten around local control, with examples taken from automations in
  daily use. The protocols are described in `docs/PROTOCOL.md`;
  a contributing guide, a code of conduct and issue forms are added.
- The advice to cut the power when a module keeps its passcode back is given for firmware
  52xxx only: later modules hand the passcode out only when they are set up.
- A newer module that keeps its passcode back leaves more in the debug log: the request,
  the silence, what the module says about itself, and why the unit was not added. A
  passcode that comes a few seconds late is now taken instead of being lost.
- The integration talks to the units on the event loop of Home Assistant instead of
  holding one of its worker threads for every request, so a unit that is slow to answer
  or switched off no longer ties up threads the rest of Home Assistant needs.

## 1.1.0 — 2026-12-08

### Added

- Experimental support for the newer WiFi modules: firmware 52xxx or 62xxx in AC Freedom,
  network name like `AC_SMT-xx-xx-xx`. They are found on the network and added the same
  way as the older ones; behind a router the form asks for the MAC as well. Confirmed on
  one unit so far (AUX, firmware 52020, set up in AC Freedom).
- Units found on the network are offered under **Discovered**: the remaining ones after
  the first unit is added, and a unit that has just joined WiFi.
- A unit that the router moved to another address is found again by itself.
- Switch **Economy mode** — the ECO button of the remote. The unit accepts it in cooling.
- Switch **Auxiliary heat** — the electric heater some units carry. The unit keeps it on
  in heating mode only.
- Sensors **Outdoor temperature**, **Outdoor coil temperature** and **Compressor
  temperature** — the thermometers of the outdoor unit. A unit without them leaves the
  sensors empty.
- Binary sensor **Defrost** — the outdoor unit is melting its ice and the room is not
  heated meanwhile.
- Switch **Power limit** and number **Power limit level** — the cap on the compressor
  output of an inverter unit, 30 to 100 %. Not every unit has it; one that does not
  turns the switch back off.

### Changed

- The setup form opens in about three seconds instead of six: the search for units no
  longer waits out its whole time once the units have answered.
- A newer module that keeps its passcode back is reported after about four seconds
  instead of eleven: it is no longer asked three times in a row.
- The README tells by the AC Freedom app whether a unit fits, lists the brands and
  explains the two kinds of WiFi module. It also describes what a switch or a sensor
  does on a unit that lacks the function.
- A release is installed from the archive attached to it, `aircore.zip`.

### Fixed

- **Coil temperature** was read on the wrong scale: a unit at rest showed a coil several
  degrees warmer than the room, and a freezing coil never went below zero. The sensor
  now shows whole degrees, and its old history and any thresholds in your automations
  are on the old scale: new = old × 2 − 32. It is now called **Indoor coil
  temperature**, since the outdoor coil has a sensor of its own; the entity of an
  installed unit keeps its id.
- A command from Home Assistant no longer switches off economy mode and auxiliary heat
  that were switched on in the app or with the remote. The same now goes for the
  functions that have no control here, such as child lock and comfortable wind.

## 1.0.10 — 2026-12-07

### Added

- The device page now shows the firmware version of the WiFi module — the number the
  vendor app shows. It is also included in the diagnostics. The module is asked once on
  start; a module that does not answer delays the start by two seconds and changes
  nothing else.

## 1.0.9 — 2026-12-07

### Added

- A unit that the router moved to another address can be brought back by adding it again
  by the new address: it is recognised by MAC, and the stored address is replaced.
  Before, it had to be deleted first.

### Fixed

- Home Assistant 2026.11 and newer no longer logs deprecation warnings about the climate
  entity. The temperature properties were renamed there, and the old names stop working
  in 2027.11. Older versions of Home Assistant keep working as before.
- A network failure on the Home Assistant side (no route, network down) no longer puts a
  traceback into the log on every poll, and a command that fails this way no longer
  leaves the new value on screen.
- On Home Assistant 2026.12 and newer, a unit that is offline is logged once at info
  level instead of as an error.

## 1.0.8 — 2026-12-07

### Fixed

- Adding a unit by address no longer hides why it failed. "Device does not respond"
  covered two different cases: nothing answered, or a Broadlink device answered but was
  not a supported air conditioner. The second case is now reported separately, with the
  device type shown in the form.
- A failed attempt to add a unit now leaves a trace in the debug log: every reply to the
  probe is logged with its address, MAC and device type, and so is the absence of a
  reply. Before, the log stayed empty.
- A mistyped or unroutable address is reported as not responding instead of an unknown
  error.

## 1.0.7 — 2026-10-19

### Breaking changes

- **Home Assistant 2024.12 or newer is now required** (was 2024.8). Horizontal swing uses
  `ClimateEntityFeature.SWING_HORIZONTAL_MODE`, added in 2024.12, and the options flow
  relies on the config entry that Home Assistant attaches to it since 2024.11, so on
  older versions the integration failed to set up. HACS now refuses to install it there
  instead.

## 1.0.6 — 2026-08-25

### Fixed

- The compressor sensors no longer go empty while the air conditioner is off. The load
  byte keeps a residual value for a while after the unit stops, and a non-zero value on a
  powered-off device was treated as a foreign byte layout, so both compressor entities
  were left unknown several times a day. A device without power cannot run its
  compressor, whatever the byte means, so it is now reported as idle with a zero load.

## 1.0.5 — 2026-08-13

### Fixed

- A reply that answers another request is no longer decoded. The transport is UDP and two
  blocks are polled in turn, settings and sensors. A late sensor reply landing in the
  middle of a settings read passed the length and type checks and was decoded as
  settings, producing a plausible but wrong state: turbo, ionizer, display and a target
  of 36 degrees appearing at once and going away on the next poll. The device echoes the
  selector, so the block is now identified before it is decoded.

## 1.0.4 — 2026-08-11

### Fixed

- The coil temperature is no longer taken from a reply that needed retries. On an
  unstable link the device answers late with a packet whose sensor block still holds
  stale bytes: the coil jumped to forty-odd degrees for two or three polls and returned
  on its own. Both jumps in a day of history fell exactly into the windows where the
  compressor state went unknown, so a reading that did not arrive on the first try now
  leaves the previous value in place.

## 1.0.3 — 2026-08-10

### Fixed

- Louvre position maps were wrong in both directions. Vertically, swing sits at 0 while
  the map placed it at 6 and knew nothing about 0, so a swinging louvre was reported as
  auto and a request to swing came back as auto again. Horizontally the two values were
  inverted: 0 swings, 1 holds the louvre still. Both maps were verified against a device.
- A sent change now shows up in the interface at once. The coordinator only requested a
  refresh after a successful write, and that request is debounced by ten seconds — until
  it fired the card kept the previous value and the command looked ignored.

## 1.0.2 — 2026-08-10

### Fixed

- A mode arriving together with a target temperature is now applied. Home Assistant
  allows a single `set_temperature` call to carry `hvac_mode`, and leaves it to the
  integration to act on — this one dropped it. An automation switching a unit on that way
  only moved the setpoint: the unit beeped, having accepted the packet, and stayed off.
  Both values now travel in one packet, and an off mode in such a call switches the unit
  off instead of merely retargeting it.

## 1.0.1 — 2026-08-10

### Changed

- Fan speeds are ordered by airflow — auto, mute, low, medium, high, turbo — instead of
  listing the ordinary speeds first and the special ones after them.

### Fixed

- A request the device did not answer is now repeated, on reads as well as on commands.
  Communication is UDP over WiFi and single packets go missing — over one night three
  units lost 51 polls between them. Previously only a device answering "busy" was
  retried, so a lost packet took the entities to unavailable until the next poll, and a
  lost command was reported as refused although the unit had never heard it.

## 1.0.0 — 2026-08-09

First release: Broadlink air conditioners in Home Assistant over the device's own UDP
protocol — no cloud, no MQTT broker, no bridge.

### Added

- Climate entity: modes, target temperature in 0.5° steps, six fan speeds including mute
  and turbo, seven louvre positions and horizontal swing.
- The refrigeration circuit: whether the compressor is actually running, its output as a
  percentage and the coil temperature. A reading that contradicts the unit's state is
  dropped rather than shown.
- Switches for display, sleep mode, ionizer, self-clean, dry after shutdown and the
  remote thermometer (iFeel).
- Mode, setpoint, fan speed and both swings as diagnostic sensors, because Home Assistant
  keeps no history for climate attributes beyond temperature.
- Devices are discovered on the network by the config flow; manual entry asks for the
  address only and reads the MAC from the device. Polling rates, response timeout, extra
  sensors and packet logging are options.
