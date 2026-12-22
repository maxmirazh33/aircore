# How AirCore talks to the unit

The WiFi modules of these air conditioners come in two generations. Both pass the same
frames of the unit's board through; they differ in how a client reaches the module and
how the connection is keyed. Everything here was worked out from the behaviour of real
units and from the module firmware.

- [Frames of the unit](#frames-of-the-unit)
- [Older module: Broadlink protocol, UDP 80](#older-module-broadlink-protocol-udp-80)
- [Newer module: local channel, TCP 12416](#newer-module-local-channel-tcp-12416)
- [Newer module: setup over Bluetooth](#newer-module-setup-over-bluetooth)
- [Passcode from the AUX Home cloud](#passcode-from-the-aux-home-cloud)
- [What these locks are worth](#what-these-locks-are-worth)

## Frames of the unit

A request to the unit's board:

```
bb 00 06 80 00 00 | CODE | 00 | SELECTOR | 01 | data | checksum
```

| code / selector | operation |
|---|---|
| `0x02` / `0x11` | read settings |
| `0x02` / `0x21` | read sensor |
| `0x0f` / `0x01` | write settings, 13 bytes of data |

The selector is closer to a register address than to «what to read»: some of them
(`0x08`–`0x0e`) move the louvres instead of returning data. Replies start with
`bb 00 07` on success and `bb 00 01` on refusal. The checksum is the one's-complement
sum of the frame taken as big-endian 16-bit words. The board serves one request at a
time and refuses concurrent ones, so the integration retries.

**Settings frame** (selected bytes of the reply to `0x11`):

| byte | meaning |
|---|---|
| 10 | target temperature, upper 5 bits + 8 °C; lower 3 bits — position of the vertical louvres |
| 11 | upper 3 bits — horizontal swing; lower 5 bits — hours of the clock of the unit |
| 12 | bit 7 — half degree; lower 6 bits — minutes of the clock |
| 13 | fan speed, upper 3 bits; lower 5 bits — hours of the timer |
| 14 | bit 7 — mute; bit 6 — turbo; lower 6 bits — minutes of the timer |
| 15 | mode, upper 3 bits; bit 4 — fresh air; bit 3 — iFeel; bit 2 — sleep mode; bit 1 — degrees Fahrenheit on the display; bit 0 — presence sensing |
| 16 | upper 2 bits — breeze |
| 18 | bit 5 — power; bit 4 — auxiliary heat; bit 3 — economy mode; bit 2 — self-clean; bit 1 — ionizer; bit 0 — windless cooling; bits 6–7 — the timer is armed |
| 20 | bit 7 — comfort airflow; bit 6 — display dims by itself; bit 5 — child lock; bit 4 — display; bit 3 — dry after shutdown; bit 2 — sleep curve |
| 21 | power limit: bit 7 on, lower bits the percentage (30–100) |
| 22 | bit 4 — air quality indicator, works with fresh air on; lower 4 bits — tenths of the target temperature |

The units at hand drop child lock, comfort airflow, windless cooling, fresh air,
presence sensing, the air quality indicator and the other unnamed functions of bytes 15–22,
switched on or off: they are functions of other models.

**Sensor frame** (reply to `0x21`): every thermometer is «byte − 32» °C — 15 air (tenths
in byte 31), 16–18 indoor coil, 20 outdoor air, 21 outdoor coil, 22 compressor (lower 7
bits); byte 24 — compressor output, 70 meaning full and 0 stopped; byte 12 bit 5 —
defrosting (bit 3 of the same byte is the indoor fan running, bit 4 the oil return);
byte 29 — the fault code, 0 while all is well. Byte 23 is the suction pipe, 25 and 26
the current and the supply voltage of the compressor, 19 and 27 the expansion valves,
30 an energy counter. Heating at −12 °C outside, a unit at hand showed the current
rising from 1 to 11 with the compressor output and the voltage at 150–176 running and
about 160 idle — twice that is the DC bus of the inverter — while the suction byte
stayed at 57 and the energy counter at 0, as if neither had a sensor behind it. Byte 13
was the indoor fan stage (0–6) and byte 14 rose to 88–110 with it. Without a meter the
scales stay unknown, so AirCore does not show these bytes. The outdoor readings freeze a few minutes after the unit is
switched off.

A write sends the whole settings block back. Bits the integration has no name for —
child lock, comfort airflow and the like — are carried over from the last read, so the
remote's settings survive a command from Home Assistant, and so is the clock of the unit.
The timer is the exception: sent back, it would be armed again with every command, so a
write leaves it out.

## Older module: Broadlink protocol, UDP 80

The classic Broadlink device protocol. A discovery packet to UDP port 80 is answered with
the type and the MAC; the session key is then negotiated starting from a key that is the
same for every Broadlink device, and the payload travels encrypted with AES-128-CBC. A
frame of the unit is carried with its length in front. Every packet carries the device
type in its header (bytes `0x24`–`0x25`, little-endian); AirCore sends the type the unit
answered the discovery with.

**A locked module.** The app that set a unit up can lock its module. Byte `0x7F` of the
discovery answer is then not zero, and the module answers the request for a session
(`0x65`) with error `0xFFFF` and nothing else, to anyone but that app. AirCore reads the
byte in every discovery, and takes `0xFFFF` to the session request for the lock: the form
says so instead of «does not respond», and asking again is not tried.

**Device types.** The product IDs of the AC Freedom cloud are the Broadlink types written
backwards: `2a4e0000` is `0x4E2A`. The module is a bridge to the AUX board, so the types
the cloud files as air conditioners are expected to carry the same frames:

| type | what the cloud calls it | in AirCore |
|---|---|---|
| `0x4E2A` | air conditioner | supported |
| `0x62C0`, `0xAF7F`, `0xAF82` | air conditioner | experimental |
| `0x621F` | air conditioner with 0.5° steps | experimental |
| `0x6228`, `0x51C5` | air conditioner without the auto mode, more fan speeds | experimental |
| `0x6245` | multi-split | experimental |
| `0xAC56`, `0x4EA4` | VRF / VRV | experimental |
| `0xAAC3` | heat pump, air to water | not decoded: another board |
| `0x507A`, `0x507B`, `0x507C`, `0x5108` | TCL / Intelligent AC: JSON over the same channel | not decoded; research mode reads the state |

An experimental type is taken the way `0x4E2A` is; none has been confirmed on a real
unit yet. An entry stores the type only when it is not `0x4E2A`.

**Research mode.** A Broadlink device of any other type entered by address is not added,
but asked once, with a short timeout: the discovery packet, the session request, then the
reads `0x02`/`0x11` and `0x02`/`0x21`. The raw answers, or that it did not answer, go
into one warning in the log (`AirCore: device type 0x… at … is not supported yet …`),
which is what support for a new kind of device starts from. Nothing is ever written to
such a device, and devices found by the search or the router are never asked this way.

**Intelligent AC.** The air conditioners of the Intelligent AC app (TCL, Hyundai,
Star-Light and others) carry a Broadlink module whose type the app writes by its region:
`0x507A` Europe, `0x507B` Russia, `0x507C` USA and the rest, `0x5108` China. It answers
the discovery and the session like any Broadlink device, but the payload of a `0x6A`
packet is a JSON frame rather than a frame of an AUX board: a little-endian length that
counts from the next byte, the magic `a5 a5 5a 5a`, a little-endian checksum (`0xBEAF`
plus every byte after the length except the checksum itself), the action (`1` reads,
`2` writes), the constant `0x0B`, the length of the JSON as four little-endian bytes,
then the JSON, zero-padded to the AES block. A read with the body `{}` returns the whole
state as one JSON object, with fields such as `pwr`, `temp` in tenths of a degree,
`tcl_mode` and `envtemp`. A module bound in the app may be locked: byte `0x7F` of its
discovery answer is not zero, and it refuses the session with error `0xFFFF`. Research
mode asks such a unit that one read instead of `0x11` and `0x21` and writes whether it is
locked and the JSON it returned, leaving out any field named like a network, a password
or a key.

## Newer module: local channel, TCP 12416

Modules with AUX firmware (52xxx and 62xxx in AC Freedom, the modules of AUX Home) no
longer answer on UDP 80. They keep a TCP server on port 12416 and a hello responder on
UDP 12414. Every message:

```
a5 a5 | length LE16 (= payload + 10) | type LE16 | serial LE16 | payload | CRC-16 BE
```

The CRC is CRC-16/CCITT-FALSE (polynomial `0x1021`, start `0xFFFF`) over everything
before it. A reply has the type of the request plus `0x1000` and normally repeats its
serial.

| type | request | reply |
|---|---|---|
| 2 | hello (UDP 12414) | `0x1002`: header, MAC, name |
| 5 | passcode | `0x1005`: `[length][passcode]` — once, see below |
| 7 | open a session | none |
| 8 | details of the module | `0x1008` |
| 11 | frame for the unit, encrypted | `0x100b`: frame of the unit, encrypted |

**The hello** is answered from another socket with a random port, so a firewall that only
lets replies back in drops it: across a router the MAC is not learnt this way.

**The passcode** — ten characters, generated by the module once and kept in its flash —
is handed out in reply to type 5 only while a one-shot flag is armed. Firmware 52xxx arms
it at every power-up; firmware 62xxx and the AUX Home modules arm it only in setup mode,
and whoever asks first — usually the vendor app — takes it. Some firmware makes a new
passcode when the module is set up again. The module also sends it to its cloud when it registers
there. The module also answers a plain request outside the framed messages on the same
TCP port, the eight bytes `00 00 00 03 03 00 00 06`: a 4-byte header, a length byte, a
flag byte, the command 7 and the length of the passcode (both big-endian 16-bit), then the
passcode; some modules answer it with the framed reply to type 5 instead. It is not
handed out only once. While a unit is added, AirCore asks this way, up to three times, when type 5 stays
silent.

**A session** (type 7): the client picks a random 16-byte key K and sends
`AES-128-CBC(key1, zero IV, PKCS7(K)) + MD5(K)`, 48 bytes, where
`key1 = MD5(passcode + MAC)`, the MAC in natural byte order (AirCore tries the reversed
order as well and keeps whichever opens a session). A passcode is ten characters; AirCore
tries one that came longer cut to ten as well. A module that stays silent to every
session is also tried, while it is added, with counted frames: a counter of the session
travels inside the encryption, ahead of the frame of the unit, the way the frames of the
Bluetooth road are counted (see below), first with the passcode and then with the fixed
value `31 e6 f7 62 59 c0 8f eb 78 e0` in place of it. A module that takes counted frames
is expected to count its way back: its answers carry a counter of their own ahead of the
frame, and may come under the type of the request, `11`, as they do over Bluetooth;
AirCore takes the frame behind the counter either way. The way that opened the session
is kept with the entry, the value of the firmware in place of the passcode when it was
that one, and polling keeps to it. The module may confirm the session with
type `0x1007` carrying `"ok"` encrypted with K; AirCore logs it, and proves the session
by reading the settings through it all the same. Type 11 then carries
`AES-128-CBC(K, zero IV, PKCS7(frame))`, and the answer comes back the same way. The
module also sends frames of its own accord when the state of the unit changes; an answer
is told from them by the serial number, and from a module that does not repeat it, the
first frame of the unit that comes back is taken. An idle connection is closed by the
module within half a minute, so each poll may open a new session.

## Newer module: setup over Bluetooth

A module with Bluetooth in setup mode advertises as `AC-XXXX` (the last two bytes of the
MAC). Its service data under UUID `0x2B61`:

```
4 bytes of the unit's state | status | MAC (6) | 01
```

Status bit 4 is set when the module is bound to a vendor account; bit 0 is always set.

GATT service `0xFEB3`: characteristic `0xFED7` takes writes without response, `0xFED8`
notifies. Every write carries exactly one whole `a5 a5` frame, every notification one
frame; the link negotiates an MTU of up to 247.

**Setting up the WiFi** is type 1, in clear, accepted while the module is not bound. Its
payload is a row of length-prefixed fields; AirCore sends five:

| # | field | note |
|---|---|---|
| 1 | network name | up to 32 bytes |
| 2 | network password | up to 64 bytes |
| 3 | access code | used by the vendor app; empty |
| 4 | HTTP address of the cloud | written to flash for good |
| 5 | MQTT address of the cloud | written to flash for good |

The cloud addresses are those of the AUX Home region the module belongs to; AirCore takes
the region from the country of Home Assistant:

| region | HTTP | MQTT |
|---|---|---|
| eu | `eu-smthome-api.aux-global.com` | `eu-smthome-m2m.aux-global.com` |
| us | `us-smthome-api.aux-global.com` | `us-smthome-m2m.aux-global.com` |
| sg | `sg-smthome-api.aux-global.com` | `sg-smthome-m2m.aux-global.com` |
| ru | `ru-smthome.aux-global.com` | `ru-smthome.aux-global.com` |

The defaults of the firmware, `smthomeapi.aux-home.com` and `smthomem2m.aux-home.com` with
MQTT port 1885, lead to the cloud in China. The firmware also takes a sixth (unused) and
a seventh field, the MQTT port as `[02][LE16]`; AirCore leaves them out.

The module answers three times, 100 ms apart, with type `0x1001`:
`R E 06 MAC(6) L passcode(L)` — L is 10 in setup mode and 0 otherwise. R and E are taken
for a result and an error code, both zero on the units seen so far; AirCore logs them. It then joins the
network; its passcode is the one TCP 12416 expects. The module stays unbound, so a vendor
app can still add it.

The module also has an encrypted channel over Bluetooth. Setting up may go through it —
agree on a key, set up, bind — while AirCore sends type 1 in clear, which firmware 62031
accepts. A module that is bound answers no passcode request on the network, and this
channel is how AirCore controls it.

**The frames of the Bluetooth channel** differ from the ones of TCP 12416 in two ways:
the length field counts the two checksum bytes in, and the checksum is taken over the
whole frame including itself — read back, it is zero. A frame of the client carries the
plain type (`1`–`11`) where TCP carries it; the frames of types 5, 8 and 11 carry no
serial number. The counter that keeps the frames apart travels inside the encryption, as
the first two bytes of every plaintext, little-endian, strictly increasing and no more
than 63 ahead of the last one the module accepted. The module answers the session and
the passcode with the type `0x1000 + N`, and the frames of the unit come back under the
type of the request itself, `11`; its frames carry a counter of their own the same way.

**A session** is opened with type 7: the client picks a 16-byte session key, sends it
encrypted with AES-128-CBC (zero vector) under MD5 of the ten raw bytes
`31e6f76259c08feb78e0` and the MAC, and the MD5 of the session key goes alongside. The
module answers `OK`, encrypted with the key it has just taken. The fixed value guards
nothing: it sits in the firmware, and the MAC is in the advertisement.

**The right to control** is given by type 5, sub-command 2: `02 0A` followed by the ten
bytes of the passcode, all encrypted with the session key together with the counter. A
correct passcode unlocks types 8 and 11; a wrong one revokes the session, and the client
opens it again — the module keeps no count of attempts. The firmware counts 32 minutes
from the passcode, but modules with firmware 62018 kept answering in one session for up
to 12 hours, and commands hours after the start worked as well. AirCore therefore holds
the link and the session between polls and opens a new session only when the link drops
or a request is left unanswered. Type 11 carries the frames of the unit, the same ones
TCP 12416 carries, and the answer travels back the same way. The module also sends a
frame with the sensors by itself every 10 minutes, selector `0x20` instead of the `0x21`
of an answer; AirCore drops what came between its requests before it sends the next one.
Sub-command 3 with the correct passcode revokes the session and unbinds the module;
AirCore does not send it.

## Passcode from the AUX Home cloud

The AUX Home cloud lists every device of an account with a `passcode` field — the one the
module sent it. AirCore signs in once: the server hands out an RSA key for the password,
the email is scrambled with a fixed key, and the country of the account picks the region. The device is found in the list by its
MAC; the account is not kept.

## What these locks are worth

Neither module authenticates anyone in a meaningful way. The older one starts its key
exchange from a key shared by every Broadlink device. The newer one hands its passcode to
the first one who asks at the right moment, and in setup mode takes a network from anyone
in Bluetooth range. Whoever can reach a unit over the network can control it, with this
integration or without. Keep the units on a network you trust.
