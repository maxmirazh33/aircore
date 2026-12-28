# Security

## Reporting a vulnerability

Please report it privately: open the **Security** tab of this repository and choose
**Report a vulnerability**. Do not open a public issue for it. A fix is released as a new
version.

## What the protocols of the units are worth

The integration can only be as safe as the modules in the units, and their local
protocols authenticate no one in a meaningful way. This is how the modules work and
cannot be fixed on the Home Assistant side. Keep the units on a network you trust.

- **Older module, UDP port 80.** The session key is negotiated starting from a key that
  is the same for every Broadlink device. Anyone who can reach the unit over the network
  can read and change its settings, and can forge its replies.
- **Newer module, TCP port 12416.** Sessions are keyed with the passcode of the module
  and its MAC. The module hands the passcode to the first one who asks at the right
  moment — after a power-up or during setup, depending on the firmware — so it protects
  little against someone on the same network.
- **Newer module in setup mode, Bluetooth.** While a module waits to be set up, it takes
  a WiFi network from anyone in Bluetooth range and answers with its passcode. Setup mode
  ends when the module is set up or after half an hour.
- **Newer module, control over Bluetooth.** The session opens for anyone in Bluetooth
  range, and the passcode of the module unlocks the control.

The details are in [docs/PROTOCOL.md](docs/PROTOCOL.md).

## What the integration does with data

- **Polling and commands stay on the local network or the Bluetooth link to the unit.**
  Nothing is sent to any cloud in daily use.
- **The AUX Home cloud is asked once, and only on request.** When a newer module keeps its
  passcode back, the user may sign in to AUX Home in the form. The email and the password
  are sent to AUX's server over HTTPS for that one sign-in, used to read the passcode of
  the unit, and not stored anywhere. Nothing else is read from or written to the account.
- **Bluetooth setup** sends the WiFi network and its password to the module only; Home
  Assistant does not keep them.
- **Stored**: the address, the MAC and, for a newer module, its passcode, in the
  configuration entry of the unit, like any other Home Assistant configuration.
- **Diagnostics** leave out the address, the MAC and the passcode. The debug log never
  contains the passcode, the AUX Home password or the WiFi password; it contains the MAC.

## Robustness

A reply of any shape — corrupted or hostile — ends in a decoded value inside the declared
range or in an entity marked unavailable, never in an unhandled error. The test suite
feeds the decoders seeded random input to keep it that way.
