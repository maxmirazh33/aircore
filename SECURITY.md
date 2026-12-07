# Security

## Reporting a vulnerability

Please report it privately: open the **Security** tab of this repository and choose
**Report a vulnerability**. Do not open a public issue for it.

A fix is released as a new version.

## What to expect from the protocol

The integration talks to the unit over the local network, UDP port 80, with the protocol
of the Broadlink module. The session key is negotiated starting from a key that is the
same for every Broadlink device, so the encryption does not authenticate either side:
anyone who can reach the unit over the network can read and change its settings, and can
forge its replies. This is how the module works and cannot be fixed on the Home Assistant
side. Keep the units on a network you trust.

What the integration does guarantee: a reply of any shape, corrupted or hostile, ends in a
decoded value inside the declared range or in an entity marked unavailable — never in an
unhandled error. The test suite feeds it seeded random input to keep it that way.

Nothing is sent outside the local network, and no credentials are stored.
