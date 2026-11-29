# Saffron desktop identity

Saffron 1.1 gives the desktop a consistent starting point and a small set of useful interactions. Debian supplies the operating-system base; GNOME supplies the compositor, session, accessibility, settings and applications. The original Saffron code lives in one Debian package, with no compositor fork.

## Everyday flow

**Compass** brings installed applications and Saffron actions into one searchable shell dialog. Open it with Super + K, the panel brand or the first dock icon. Matching handles accents and multiple words, prioritizes titles, and caps visible results to fit the monitor. It launches applications through GNOME's app system. Searches are local and never evaluated as shell commands. GNOME's overview remains available through Super and Spaces.

**Spaces** shows the active workspace in the panel. Its menu lists real workspaces with open-window counts and offers the overview. Dynamic workspace creation remains GNOME's responsibility.

**Focus** provides a 25-minute countdown. It remembers the existing notification-banner preference, pauses banners and restores the preference at expiration or early finish. Manually enabling banners cancels Focus. Disabling the extension restores the preference. The timer continues through locking; Saffron actions are unavailable while locked. Sound, critical notifications and applications retain their normal behavior.

**Home** is a single-instance native GTK application. Its front page offers Compass and Focus, with a live countdown shared with the panel. Scenes combines original wallpapers, app appearance and dock presets. System reports actual hardware and supported power profiles. Field guide explains the desktop's controls. The live session exposes the installer in the header; installed systems expose Debian software updates.

## Visual language

The Saffron petal becomes a sculptural wallpaper motif. Plum surfaces, soft saffron highlights, rounded corners and Inter type recur in the shell, Compass, Home, boot artwork and installer. Solstice is the default evening palette; Daybreak pairs warm paper tones with light apps; Cinder uses cooler mineral colors. Compass has its own original icon.

Glass belongs to the panel, dock and overview, provided by Debian's packaged Blur my Shell extension. Home and Compass use readable surfaces. Scenes can disable the effects and animations. Original SVGs remain editable; the asset generator derives wallpaper variants and installation/boot images from them.

## Maintenance boundaries

The shell extension targets GNOME 48, and the package dependency excludes untested major versions. Disabling it removes its keybinding, bus object, actors and signals. Home talks to two session-bus methods, OpenCompass and ToggleFocus, with a useful error message when the extension is unavailable. No privileged daemon is added for desktop behavior.

Debian APT and Software handle updates. Manufacturer editions and a signed static-manifest Saffron updater remain future work described in UPDATES-BLUEPRINT.md. This release claims no measured CPU-specific performance gain and has no Saffron telemetry or release endpoint.
