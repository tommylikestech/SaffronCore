# Bluetooth in SaffronCore Home

The alpha19 candidate uses Debian BlueZ through its documented system D-Bus
Adapter1, Device1, Battery1 and Agent1 interfaces. Home is the only added UI;
no root helper, new Bluetooth daemon, driver, authorization exception or default
pairing agent is installed. BlueZ retains bonding keys and security policy.

The panel opens a private system-bus connection. It watches the BlueZ name
owner, object changes and properties instead of polling. State is limited to
128 relevant objects, 16 adapters and the fields needed for the UI. Initial
snapshots over 2 MiB are rejected; unusually large signals are ignored. Device
names are bounded plain text. RSSI/advertisement payloads are not cached by Home.
Callbacks from an old BlueZ owner cannot mutate the replacement service's UI.

Radio power, discovery, pair/connect/disconnect, trust, block and forget actions
are explicit. Discovery runs at most 30 GLib seconds per request. Home stops only
its own discovery session. Closing the panel cancels outstanding pairing,
unregisters its agent and awaits an in-flight discovery start before stopping it.
Start/stop teardown calls each have a five-second deadline. Home holds its
application lifetime during that bounded cleanup, then flushes and closes the
private connection. It does not leave an idle Bluetooth helper. Already established Bluetooth connections remain owned
by BlueZ. Forget requires confirmation; pairing does not silently set Trusted.

The on-demand KeyboardDisplay agent serves only this application's explicit
pairing/connection path. It verifies the sender is the current system BlueZ
owner and rejects other callers or unsolicited devices. Numeric comparison,
PIN/passkey entry, display-only instructions and service authorization have
visible cancel paths. Confirmation requests expire after 45 GLib seconds;
pairing calls expire after 90 seconds and request cancellation on failure.
The UI clears entered codes on response/closure. Codes are not logged or saved.
No fingerprint, face or operating-system PIN authentication is implemented here.

Home is not a default pairing agent for incoming requests outside the panel.
Users explicitly pair/connect here and choose automatic reconnection per saved
device. Legacy PIN/passkey, display-only entry, physical headset profiles and
reconnection outside Home require additional device testing. BlueZ profile errors
on the virtual peer are not evidence of working physical headset audio.

## Verification status

This candidate is not accepted for publication. A disposable QEMU guest with
BlueZ btvirt and the signed hci_vhci kernel module supplies virtual controllers
for real kernel/BlueZ pairing tests. QA auto-approval is confined to one fixed
virtual peer; it is not in any package. Record results, failures and limits in
VERIFICATION-2.2.0-native.md before freezing. These tests do not certify radio
hardware, audio quality, headsets, keyboards, BLE privacy or physical suspend.

## References and source coverage

- https://bluez.readthedocs.io/en/latest/adapter-api/
- https://bluez.readthedocs.io/en/latest/device-api/
- https://bluez.readthedocs.io/en/latest/agent-api/
- https://manpages.debian.org/trixie/bluez-test-tools/btvirt.1.en.html

The adapters and UI are original SaffronCore GPL-3.0-or-later code. Debian BlueZ
and its existing notices remain installed; exact runtime library and source
coverage belongs in the next public image audit. bluez-test-tools, virtual
controllers and peer agents are QA tools, not runtime package dependencies.
