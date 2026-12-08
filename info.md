# AirCore

Broadlink air conditioners with the AC Freedom app in Home Assistant directly — no cloud,
no MQTT, no bridge.

Works with units that are controlled through AC Freedom and carry a Broadlink WiFi
module — the classic one of type `0x4E2A` or the newer one with AUX's own firmware: AUX
and the brands built on its hardware — Akai, Ballu, Centek, Dunham Bush, Electrolux,
Hyundai, Kenwood, Rcool, Rinnai, Roda, Rovex, Royal Clima, Tornado, Zanussi and others.

## Features

- climate: modes, target temperature in 0.5° steps, fan speeds, louvres
- **compressor state** — whether it actually runs and at what output
- air, outdoor and compressor temperature, both coils, defrost
- switches: display, sleep mode, economy mode, ionizer, self-clean, dry after
  shutdown, iFeel, auxiliary heat, power limit

Devices are discovered on the network automatically: just pick yours from the list.
