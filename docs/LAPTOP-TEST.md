# First-laptop test

Before installation, boot the USB and check the things a virtual machine cannot validate:

- Wi-Fi connection and reconnect; Ethernet if used; Bluetooth headphones or mouse.
- Speakers, microphone, headphone jack, webcam, brightness and volume keys.
- Trackpad clicks, gestures, scrolling and palm rejection.
- Internal screen, external display, scaling and docking.
- Sleep/resume several times, including closing the lid; shutdown and restart.
- Battery charging and discharge, temperatures, fan noise and supported power modes.
- Video playback. `vainfo` reports the codecs exposed by your GPU; installed drivers do not guarantee every codec.

Press **Super + K** and choose **Hardware & power**, or open **SaffronCore Home → System**, to inspect the detected CPU, graphics driver and power options. `saffroncore-diagnostics` prints a read-only JSON snapshot. On Intel hardware, `intel_gpu_top` can inspect GPU activity; it may need sudo. On either vendor, `fwupdmgr get-devices` shows devices supported by firmware updates.

Back up the laptop before installation. Use the installer's summary to verify the target drive and partition operations. A first release is best tested on a spare laptop or separate drive. If you need disk encryption, verify installation, passphrase entry and cold boot before moving personal data.

After installing, remove the USB and confirm the system boots from its internal disk, your account and password work, SaffronCore's desktop settings survive, Wi-Fi reconnects, and Software can check for Debian updates. Repeat suspend and peripheral tests. Keep the USB for recovery.

Try Compass with the keyboard, use the Spaces switcher, and start/end Focus. Notification banners should return to their previous setting. Test both light and dark scenes and your preferred display scaling.

If the screen stays blank, try the boot menu's fail-safe entry. If necessary, add `nomodeset` to the live kernel line for diagnosis; this disables accelerated graphics and is not a normal performance setting. Disable glass in **Home → Scenes** when evaluating older GPUs or software rendering.
