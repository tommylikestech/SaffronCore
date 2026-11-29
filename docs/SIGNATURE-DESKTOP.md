# SaffronCore Version 1 First Release · signature desktop

This build follows the interaction and visual direction of the supplied HarmonyOS photographs: a unified bottom shelf, a spacious app library, rounded colorful icons, desktop cards, and restrained glass. The artwork, icons and SaffronCore code are original. No Huawei branding, proprietary applications or HarmonyOS binaries are included.

The product version remains **Version 1 First Release**. Debian package versions `1.2.10` and `1.2.10-1` are increasing build identifiers, so existing installations can upgrade correctly.

## Everyday use

- The bottom shelf combines favorites, running apps, workspaces and GNOME's real system controls. Click a focused single-window app to minimize it; repeated clicks cycle a multi-window app. Middle-click opens another window where supported. Scroll the app strip when it overflows.
- Open the app library with its four-tile shelf icon or **Super+A**. Search installed applications, use Tab/arrow navigation, Page Up/Down for pages, Enter to launch, and Escape to close. Favorites appear first.
- **Super+K** opens Ask SaffronCore for local actions and browser searches. Only submitted web searches leave the device; text is not evaluated as a shell command.
- **Super+N** opens SaffronCore Notes. Notes and tasks save locally, with debounced atomic writes and visible save errors. Export or delete a note from the header; clear completed tasks from the Tasks page. Data lives in `~/.local/share/saffroncore/notes.json`, with file mode 0600. It is not cloud-synced or encrypted independently of your disk.
- Desktop clock, calendar and Focus cards sit behind windows. Focus pauses notification banners for 25 minutes and restores the previous setting. Cards hide in the overview, while locked, and on small displays. Disable them in Home → Scenes.
- The Productivity Bar beside the top-right clock supports media controls, Focus and running app activities. See [the developer interface](PRODUCTIVITY-BAR.md).
- The sign-in and unlock prompts show a frosted clock and the selected account's real name (or username). GDM still owns password entry, retries, authentication and errors. A welcome appears only after successful authentication. The user list and “Not listed?” path remain available for shared computers.

## Updates and customization

Use the USB bundle on an existing SaffronCore installation: extract every file, run `bash INSTALL-USB.sh`, then choose **Restart & install** in SaffronCore System Update. No ISO boot is needed. USB remains recommended. OTA is experimental and uses the signed `releases.txt`, with private Testing and Stable channels; it never discovers releases through GitHub's API. Debian package upgrades remain available through the online update button.

On the first session after upgrading, SaffronCore migrates its previous stock wallpaper and icon theme and removes the redundant Dash to Dock extension from the enabled list. Custom wallpapers, custom icon themes, and customized favorites are retained. Previous values are recorded in `~/.local/state/saffroncore/signature-desktop.json`. To opt into the full look later, use **Home → Scenes → Apply SaffronCore signature look**. Dash to Dock remains installed for people who return to the standard GNOME layout; do not enable both docks together.

Native GTK applications keep readable surfaces. Glass and motion have separate controls. SaffronCore adds no web runtime or resident Notes service; the bar reacts to D-Bus events, and the Focus timer only ticks while a focus is running. Clock/calendar cards refresh twice a minute. These are implementation choices, not a measured claim of faster CPU performance. Test measurements and their limits are in the verification record.

## Boot boundaries

The desktop update does not regenerate GRUB's menu, reinstall an EFI loader, change BootOrder, format a partition, or flash firmware. It retains the existing policy that prevents Debian GRUB updates from writing NVRAM or replacing another OS's fallback loader. Fresh ISO installation uses the previously tested Calamares boot policy; choosing an erase-disk installation still erases that selected disk.

Debian package maintenance is broader than the desktop update: a kernel/GRUB upgrade can legitimately regenerate boot files and menus. It is not an atomic filesystem rollback. Back up first. VM verification cannot certify physical Acer firmware or every possible dual-boot installation. Use the release at your own risk; see the included risk notice.
