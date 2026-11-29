# SaffronCore desktop identity

The signature build takes its interaction direction from the user's HarmonyOS reference photographs while retaining original SaffronCore artwork, icons, surfaces and application code. Debian supplies the maintained base; GNOME supplies Wayland, accessibility, authentication, window management and core applications.

The original SaffronCore shell extension implements the bottom shelf, searchable app library, Ask SaffronCore, workspace switcher, Focus, desktop cards, personalized greeter presentation and Productivity Bar. Notes is a native GTK application with local storage and no resident background process. The desktop package is the unit of distribution, so these features also install through the USB restart updater.

Orbit's blue sphere and small warm moon introduce the palette. Rounded colored icons, quiet navy glass and pale calendar/time cards carry it across the desktop. The password screen uses a blurred clock surface, the account's real name and GNOME's existing password entry. Authentication logic and credentials remain owned by GDM/PAM.

Focus only ticks while running. The Productivity Bar reacts to session-bus events and does not load app code or fetch artwork. The shell handles graphical surfaces directly; there is no browser runtime or replacement compositor. Native app windows remain readable. Glass, motion, cards and the bar can be adjusted in Home → Scenes.

The extension is restricted to the tested GNOME 48 major version. Disabling it removes its actors, timers, keybindings and D-Bus objects and restores native panel placement. Account management, Debian package maintenance and the signed text-file updater retain their existing responsibilities. Desktop updates no longer regenerate an existing boot menu.

See [the user guide](SIGNATURE-DESKTOP.md), [developer integration](PRODUCTIVITY-BAR.md), [boot policy](BOOT-POLICY.md), and [verification record](VERIFICATION-SIGNATURE.md).
